"""Tamper-Evident SHA-256 Hash-Chained Audit Ledger for SovereignPulse."""

from __future__ import annotations

import datetime
import hashlib
import json
import sqlite3
from pathlib import Path
from typing import Any


class AuditLedger:
    """Append-only cryptographic hash chain recording every agent observation, block, and approval."""

    def __init__(self, db_path: str | Path = "sovereign_pulse_audit.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()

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
            con.commit()
        finally:
            con.close()

    @staticmethod
    def _compute_hash(ts: str, event_type: str, risk_tier: str, actor: str, payload_json: str, prev_hash: str) -> str:
        raw = f"{ts}|{event_type}|{risk_tier}|{actor}|{payload_json}|{prev_hash}".encode("utf-8")
        return hashlib.sha256(raw).hexdigest()

    def append(self, event_type: str, risk_tier: str, actor: str, payload: dict[str, Any]) -> dict[str, Any]:
        ts = datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds")
        payload_json = json.dumps(payload, sort_keys=True, ensure_ascii=False)
        con = self._connect()
        try:
            last = con.execute("SELECT event_hash FROM audit_events ORDER BY seq DESC LIMIT 1").fetchone()
            prev_hash = str(last["event_hash"]) if last else "GENESIS_000000000000000000000000"
            ev_hash = self._compute_hash(ts, event_type, risk_tier, actor, payload_json, prev_hash)
            cur = con.execute(
                """
                INSERT INTO audit_events (ts, event_type, risk_tier, actor, payload_json, prev_hash, event_hash)
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (ts, event_type, risk_tier, actor, payload_json, prev_hash, ev_hash),
            )
            con.commit()
            return {
                "seq": cur.lastrowid,
                "ts": ts,
                "event_type": event_type,
                "risk_tier": risk_tier,
                "actor": actor,
                "payload": payload,
                "prev_hash": prev_hash,
                "event_hash": ev_hash,
            }
        finally:
            con.close()

    def list_recent(self, limit: int = 40) -> list[dict[str, Any]]:
        con = self._connect()
        try:
            rows = con.execute("SELECT * FROM audit_events ORDER BY seq DESC LIMIT ?", (limit,)).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["payload"] = json.loads(d.pop("payload_json"))
                out.append(d)
            return out
        finally:
            con.close()

    def verify_chain(self) -> dict[str, Any]:
        """Recompute every SHA-256 hash link from genesis to detect any tampering."""
        con = self._connect()
        try:
            rows = con.execute("SELECT * FROM audit_events ORDER BY seq ASC").fetchall()
            expected_prev = "GENESIS_000000000000000000000000"
            for r in rows:
                if r["prev_hash"] != expected_prev:
                    return {"valid": False, "checked": len(rows), "broken_seq": r["seq"], "reason": "prev_hash mismatch"}
                recomputed = self._compute_hash(
                    r["ts"], r["event_type"], r["risk_tier"], r["actor"], r["payload_json"], r["prev_hash"]
                )
                if recomputed != r["event_hash"]:
                    return {"valid": False, "checked": len(rows), "broken_seq": r["seq"], "reason": "event_hash mismatch"}
                expected_prev = recomputed
            return {"valid": True, "checked": len(rows), "head_hash": expected_prev}
        finally:
            con.close()
