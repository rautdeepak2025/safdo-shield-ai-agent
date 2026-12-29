"""Tamper-Evident Audit & Signed Evidence Engine (Fixes Baseline High Finding S-05).

Enhancements over baseline `audit_ledger.py` (while remaining 100% schema-compatible):
1. Mandatory recursive secret scrubbing via `CredentialGuardian` before every SQLite write.
2. SHA-256 hash chaining + monotonic sequence gap detection (`seq` must increment strictly by +1).
3. Ed25519 cryptographically signed checkpoints (`audit_checkpoints` table) using `cryptography`,
   binding `(checkpoint_id, created_at, head_seq, event_count, head_hash, nonce)` so:
   - In-place tampering is caught (`verify_chain()`).
   - Tail truncation / row deletion is caught against the latest signed checkpoint.
   - Full local DB rewrite is caught when verifying against an exported external checkpoint JSON.
4. Honest security note: an ordinary local SQLite hash chain is tamper-EVIDENT, NOT immutable;
   true tamper resistance requires exporting signed checkpoints to an external append-only store.
"""

from __future__ import annotations

import base64
import datetime
import hashlib
import json
import os
import secrets
import sqlite3
from pathlib import Path
from typing import Any

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey, Ed25519PublicKey

from core.credential_guardian import CredentialGuardian

GENESIS_HASH = "GENESIS_000000000000000000000000"


class AuditEngine:
    """Hash-chained SQLite audit engine with Ed25519 signed checkpoints & evidence export."""

    def __init__(
        self,
        db_path: str | Path = "safdo_aegis.db",
        signing_key_path: str | Path | None = None,
        guardian: CredentialGuardian | None = None,
    auto_checkpoint_interval: int = 5,
    ) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.signing_key_path = Path(signing_key_path) if signing_key_path else self.db_path.with_suffix(".ed25519.key")
        self.guardian = guardian or CredentialGuardian()
        self.auto_checkpoint_interval = max(1, int(auto_checkpoint_interval))
        self.pinned_pubkey_path = self.db_path.with_suffix(".pinned.pub.pem")
        self.checkpoint_sidecar_path = self.db_path.with_suffix(".checkpoint.json")
        self._private_key, self._public_key = self._load_or_create_signing_key()
        self._pinned_public_key = self._load_or_pin_public_key()
        self._init_schema()

    def _load_or_create_signing_key(self) -> tuple[Ed25519PrivateKey, Ed25519PublicKey]:
        if self.signing_key_path.is_file():
            raw = self.signing_key_path.read_bytes()
            priv = serialization.load_pem_private_key(raw, password=None)
            if not isinstance(priv, Ed25519PrivateKey):
                raise TypeError("Expected Ed25519PrivateKey")
            return priv, priv.public_key()
        priv = Ed25519PrivateKey.generate()
        pem = priv.private_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PrivateFormat.PKCS8,
            encryption_algorithm=serialization.NoEncryption(),
        )
        self.signing_key_path.write_bytes(pem)
        os.chmod(self.signing_key_path, 0o600)
        return priv, priv.public_key()

    def _load_or_pin_public_key(self) -> Ed25519PublicKey:
        """Pin Ed25519 public key on first creation so key substitution is detected."""
        current_pem = self.public_key_pem().encode("utf-8")
        if self.pinned_pubkey_path.exists():
            pinned_bytes = self.pinned_pubkey_path.read_bytes()
            pinned_key = serialization.load_pem_public_key(pinned_bytes)
            if isinstance(pinned_key, Ed25519PublicKey):
                return pinned_key
        self.pinned_pubkey_path.write_bytes(current_pem)
        return self._public_key

    def public_key_pem(self) -> str:
        return self._public_key.public_bytes(
            encoding=serialization.Encoding.PEM,
            format=serialization.PublicFormat.SubjectPublicKeyInfo,
        ).decode("utf-8")

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(str(self.db_path), timeout=10)
        con.row_factory = sqlite3.Row
        return con

    def _init_schema(self) -> None:
        con = self._connect()
        try:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_events (
                    seq INTEGER PRIMARY KEY AUTOINCREMENT,
                    ts TEXT NOT NULL,
                    event_type TEXT NOT NULL,
                    risk_tier TEXT NOT NULL,
                    actor TEXT NOT NULL,
                    payload_json TEXT NOT NULL,
                    prev_hash TEXT NOT NULL,
                    event_hash TEXT NOT NULL
                )
                """
            )
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS audit_checkpoints (
                    checkpoint_id TEXT PRIMARY KEY,
                    created_at TEXT NOT NULL,
                    head_seq INTEGER NOT NULL,
                    event_count INTEGER NOT NULL,
                    head_hash TEXT NOT NULL,
                    nonce TEXT NOT NULL UNIQUE,
                    signature_b64 TEXT NOT NULL,
                    public_key_pem TEXT NOT NULL
                )
                """
            )
            con.commit()
        finally:
            con.close()

    @staticmethod
    def _compute_hash(ts: str, event_type: str, risk_tier: str, actor: str, payload_json: str, prev_hash: str) -> str:
        raw = f"{ts}|{event_type}|{risk_tier}|{actor}|{payload_json}|{prev_hash}".encode()
        return hashlib.sha256(raw).hexdigest()

    @staticmethod
    def _checkpoint_message(
        checkpoint_id: str, created_at: str, head_seq: int, event_count: int, head_hash: str, nonce: str
    ) -> bytes:
        body = json.dumps(
            {
                "checkpoint_id": checkpoint_id,
                "created_at": created_at,
                "head_seq": head_seq,
                "event_count": event_count,
                "head_hash": head_hash,
                "nonce": nonce,
            },
            sort_keys=True,
            separators=(",", ":"),
        )
        return ("SAFDO_AEGIS_CHECKPOINT_V1|" + body).encode("utf-8")

    def append(self, event_type: str, risk_tier: str, actor: str, payload: dict[str, Any]) -> dict[str, Any]:
        """Scrub all secrets recursively from payload and append a hash-chained event."""
        ts = datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")
        clean_payload, scrub_hits = self.guardian.scrub_payload(payload, path="audit_payload")
        if scrub_hits and isinstance(clean_payload, dict):
            clean_payload["_ledger_scrubbed_categories"] = sorted({h.category for h in scrub_hits})
        payload_json = json.dumps(clean_payload, sort_keys=True, ensure_ascii=False)

        con = self._connect()
        try:
            con.execute("BEGIN IMMEDIATE")
            last = con.execute("SELECT event_hash FROM audit_events ORDER BY seq DESC LIMIT 1").fetchone()
            prev_hash = str(last["event_hash"]) if last else GENESIS_HASH
            ev_hash = self._compute_hash(ts, event_type, risk_tier, actor, payload_json, prev_hash)
            cur = con.execute(
                """
                INSERT INTO audit_events (ts, event_type, risk_tier, actor, payload_json, prev_hash, event_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (ts, event_type, risk_tier, actor, payload_json, prev_hash, ev_hash),
            )
            con.commit()
            result = {
                "seq": cur.lastrowid,
                "ts": ts,
                "event_type": event_type,
                "risk_tier": risk_tier,
                "actor": actor,
                "payload": clean_payload,
                "prev_hash": prev_hash,
                "event_hash": ev_hash,
            }
        finally:
            con.close()
        if (result["seq"] % self.auto_checkpoint_interval == 0 or risk_tier == "CRITICAL" or event_type.startswith("APPROVAL")):
            self.create_signed_checkpoint()
        return result

    def list_recent(self, limit: int = 40, risk_tier: str | None = None, event_type: str | None = None) -> list[dict[str, Any]]:
        con = self._connect()
        try:
            if risk_tier and event_type:
                rows = con.execute(
                    "SELECT * FROM audit_events WHERE risk_tier = ? AND event_type = ? ORDER BY seq DESC LIMIT ?",
                    (risk_tier, event_type, limit),
                ).fetchall()
            elif risk_tier:
                rows = con.execute(
                    "SELECT * FROM audit_events WHERE risk_tier = ? ORDER BY seq DESC LIMIT ?",
                    (risk_tier, limit),
                ).fetchall()
            elif event_type:
                rows = con.execute(
                    "SELECT * FROM audit_events WHERE event_type = ? ORDER BY seq DESC LIMIT ?",
                    (event_type, limit),
                ).fetchall()
            else:
                rows = con.execute(
                    "SELECT * FROM audit_events ORDER BY seq DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["payload"] = json.loads(d.pop("payload_json"))
                out.append(d)
            return out
        finally:
            con.close()

    def create_signed_checkpoint(self) -> dict[str, Any]:
        """Sign current ledger head with Ed25519 so tail truncation & rewrites become detectable."""
        con = self._connect()
        try:
            count_row = con.execute("SELECT COUNT(*) AS cnt, MAX(seq) AS max_seq FROM audit_events").fetchone()
            cnt = int(count_row["cnt"] or 0)
            max_seq = int(count_row["max_seq"] or 0)
            head = con.execute("SELECT event_hash FROM audit_events ORDER BY seq DESC LIMIT 1").fetchone()
            head_hash = str(head["event_hash"]) if head else GENESIS_HASH

            checkpoint_id = f"chk_{secrets.token_hex(8)}"
            created_at = datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds")
            nonce = secrets.token_hex(16)
            msg = self._checkpoint_message(checkpoint_id, created_at, max_seq, cnt, head_hash, nonce)
            sig_b64 = base64.b64encode(self._private_key.sign(msg)).decode("ascii")
            pub_pem = self.public_key_pem()

            con.execute(
                """
                INSERT INTO audit_checkpoints
                (checkpoint_id, created_at, head_seq, event_count, head_hash, nonce, signature_b64, public_key_pem)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (checkpoint_id, created_at, max_seq, cnt, head_hash, nonce, sig_b64, pub_pem),
            )
            con.commit()
            ckpt = {
                "checkpoint_id": checkpoint_id,
                "created_at": created_at,
                "head_seq": max_seq,
                "event_count": cnt,
                "head_hash": head_hash,
                "nonce": nonce,
                "signature_b64": sig_b64,
                "public_key_pem": pub_pem,
            }
            try:
                self.checkpoint_sidecar_path.write_text(json.dumps(ckpt, indent=2), encoding="utf-8")
            except OSError:
                pass
            return ckpt
        finally:
            con.close()

    def verify_checkpoint_signature(self, checkpoint: dict[str, Any]) -> bool:
        try:
            pub = serialization.load_pem_public_key(checkpoint["public_key_pem"].encode())
            if not isinstance(pub, Ed25519PublicKey):
                return False
            msg = self._checkpoint_message(
                checkpoint["checkpoint_id"],
                checkpoint["created_at"],
                int(checkpoint["head_seq"]),
                int(checkpoint["event_count"]),
                checkpoint["head_hash"],
                checkpoint["nonce"],
            )
            if checkpoint["public_key_pem"].strip() != self._pinned_public_key.public_bytes(encoding=serialization.Encoding.PEM, format=serialization.PublicFormat.SubjectPublicKeyInfo).decode().strip():
                return False
            self._pinned_public_key.verify(base64.b64decode(checkpoint["signature_b64"]), msg)
            return True
        except (InvalidSignature, KeyError, ValueError, AssertionError):
            return False

    def verify_chain(self, external_checkpoint: dict[str, Any] | None = None) -> dict[str, Any]:
        """Verify SHA-256 hash links, monotonic sequence integrity, and signed checkpoint consistency."""
        con = self._connect()
        try:
            rows = con.execute("SELECT * FROM audit_events ORDER BY seq ASC").fetchall()
            expected_prev = GENESIS_HASH
            expected_seq = 1
            seq_map: dict[int, str] = {}

            for r in rows:
                seq = int(r["seq"])
                if seq != expected_seq:
                    return {
                        "valid": False,
                        "checked": len(rows),
                        "broken_seq": seq,
                        "reason": f"sequence gap detected (expected {expected_seq}, got {seq})",
                    }
                if r["prev_hash"] != expected_prev:
                    return {
                        "valid": False,
                        "checked": len(rows),
                        "broken_seq": seq,
                        "reason": "prev_hash mismatch",
                    }
                recomputed = self._compute_hash(
                    r["ts"], r["event_type"], r["risk_tier"], r["actor"], r["payload_json"], r["prev_hash"]
                )
                if recomputed != r["event_hash"]:
                    return {
                        "valid": False,
                        "checked": len(rows),
                        "broken_seq": seq,
                        "reason": "event_hash mismatch",
                    }
                seq_map[seq] = recomputed
                expected_prev = recomputed
                expected_seq += 1

            # Verify stored checkpoints + optional external checkpoint (catches tail truncation & full rewrite!)
            stored_ckpts = [
                dict(c) for c in con.execute("SELECT * FROM audit_checkpoints ORDER BY head_seq ASC").fetchall()
            ]
            checkpoints_to_check = list(stored_ckpts)
            if self.checkpoint_sidecar_path.exists():
                try:
                    sidecar_ck = json.loads(self.checkpoint_sidecar_path.read_text(encoding="utf-8"))
                    if isinstance(sidecar_ck, dict) and sidecar_ck.get("checkpoint_id"):
                        checkpoints_to_check.append(sidecar_ck)
                except (OSError, ValueError):
                    return {
                        "valid": False,
                        "checked": len(rows),
                        "broken_seq": 0,
                        "reason": "corrupted external checkpoint sidecar file",
                    }
            if external_checkpoint is not None:
                checkpoints_to_check.append(external_checkpoint)

            for ck in checkpoints_to_check:
                if not self.verify_checkpoint_signature(ck):
                    return {
                        "valid": False,
                        "checked": len(rows),
                        "broken_seq": int(ck.get("head_seq") or 0),
                        "reason": f"invalid Ed25519 signature on checkpoint {ck.get('checkpoint_id')}",
                    }
                ck_seq = int(ck["head_seq"])
                if ck_seq > len(rows):
                    return {
                        "valid": False,
                        "checked": len(rows),
                        "broken_seq": ck_seq,
                        "reason": f"tail truncation detected: checkpoint {ck['checkpoint_id']} requires seq {ck_seq}, but ledger has only {len(rows)} events",
                    }
                if ck_seq > 0 and seq_map.get(ck_seq) != ck["head_hash"]:
                    return {
                        "valid": False,
                        "checked": len(rows),
                        "broken_seq": ck_seq,
                        "reason": f"checkpoint hash mismatch at seq {ck_seq} (possible ledger rewrite)",
                    }

            return {
                "valid": True,
                "checked": len(rows),
                "head_hash": expected_prev,
                "checkpoints_verified": len(checkpoints_to_check),
                "immutability_note": "Local SQLite hash chain is tamper-evident; export signed checkpoints externally for strong non-repudiation.",
            }
        finally:
            con.close()

    def export_evidence_bundle(self, limit: int = 100) -> dict[str, Any]:
        """Export a self-contained verifiable evidence report + fresh Ed25519 signed checkpoint."""
        ckpt = self.create_signed_checkpoint()
        verification = self.verify_chain(external_checkpoint=ckpt)
        events = self.list_recent(limit=limit)
        return {
            "schema_version": "safdo-aegis-evidence-v1",
            "exported_at": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
            "verification": verification,
            "signed_checkpoint": ckpt,
            "events_count": len(events),
            "events": events,
        }
