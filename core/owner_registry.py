"""Synthetic Owner Registry & Strong-Auth PIN Verification for Safdo Shield AI.

Stores authorized human approvers and salted PBKDF2-HMAC-SHA256 PIN hashes in SQLite.
No plaintext PINs are ever persisted or logged. Synthetic demo owners only.
"""

from __future__ import annotations

import hashlib
import hmac
import secrets
import sqlite3
import time
from pathlib import Path
from typing import Any

PBKDF2_ITERATIONS = 120_000

# Default synthetic demo PINs (never real credentials; used for local prototype & tests)
DEFAULT_SYNTHETIC_OWNER_PIN = "202699"
DEFAULT_SYNTHETIC_SEC_PIN = "448822"


def _hash_pin(pin: str, salt_hex: str) -> str:
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        pin.encode("utf-8"),
        bytes.fromhex(salt_hex),
        PBKDF2_ITERATIONS,
    )
    return dk.hex()


class OwnerRegistry:
    """Persistent registry of authorized human approvers and synthetic strong-auth PINs."""

    def __init__(self, db_path: str | Path = "safdo_shield.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()
        self._seed_default_synthetic_owners()

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(str(self.db_path))
        con.row_factory = sqlite3.Row
        return con

    def _init_schema(self) -> None:
        con = self._connect()
        try:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS owner_registry (
                    owner_id TEXT PRIMARY KEY,
                    display_name TEXT NOT NULL,
                    role TEXT NOT NULL,
                    active INTEGER NOT NULL DEFAULT 1,
                    pin_salt TEXT NOT NULL,
                    pin_hash TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    updated_at REAL NOT NULL
                )
                """
            )
            con.commit()
        finally:
            con.close()

    def _seed_default_synthetic_owners(self) -> None:
        defaults = [
            ("owner_deepak", "Deepak Raut (Synthetic Owner)", "OWNER", True, DEFAULT_SYNTHETIC_OWNER_PIN),
            ("owner_primary", "Primary Owner (Synthetic)", "OWNER", True, DEFAULT_SYNTHETIC_OWNER_PIN),
            ("owner_security_lead", "Security Lead (Synthetic)", "SECURITY_APPROVER", True, DEFAULT_SYNTHETIC_SEC_PIN),
            ("owner_revoked", "Revoked Approver (Synthetic)", "OWNER", False, "000000"),
        ]
        now = time.time()
        con = self._connect()
        try:
            for oid, name, role, active, pin in defaults:
                existing = con.execute(
                    "SELECT owner_id FROM owner_registry WHERE owner_id = ?", (oid,)
                ).fetchone()
                if not existing:
                    salt = secrets.token_hex(16)
                    p_hash = _hash_pin(pin, salt)
                    con.execute(
                        """
                        INSERT INTO owner_registry
                            (owner_id, display_name, role, active, pin_salt, pin_hash, created_at, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                        """,
                        (oid, name, role, 1 if active else 0, salt, p_hash, now, now),
                    )
            con.commit()
        finally:
            con.close()

    def register_owner(
        self,
        owner_id: str,
        display_name: str,
        pin: str,
        role: str = "OWNER",
        active: bool = True,
    ) -> dict[str, Any]:
        oid = owner_id.strip()
        if not oid or oid.lower().startswith("agent_"):
            return {"ok": False, "error": "Invalid owner_id (agents cannot be registered as human owners)."}
        if len(pin.strip()) < 4:
            return {"ok": False, "error": "Synthetic PIN must be at least 4 characters."}
        salt = secrets.token_hex(16)
        p_hash = _hash_pin(pin.strip(), salt)
        now = time.time()
        con = self._connect()
        try:
            con.execute(
                """
                INSERT INTO owner_registry
                    (owner_id, display_name, role, active, pin_salt, pin_hash, created_at, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(owner_id) DO UPDATE SET
                    display_name=excluded.display_name,
                    role=excluded.role,
                    active=excluded.active,
                    pin_salt=excluded.pin_salt,
                    pin_hash=excluded.pin_hash,
                    updated_at=excluded.updated_at
                """,
                (oid, display_name.strip(), role.strip(), 1 if active else 0, salt, p_hash, now, now),
            )
            con.commit()
            return {"ok": True, "owner_id": oid, "role": role.strip(), "active": active}
        finally:
            con.close()

    def revoke_owner(self, owner_id: str) -> dict[str, Any]:
        con = self._connect()
        try:
            cur = con.execute(
                "UPDATE owner_registry SET active = 0, updated_at = ? WHERE owner_id = ?",
                (time.time(), owner_id.strip()),
            )
            con.commit()
            if cur.rowcount == 0:
                return {"ok": False, "error": "Owner not found"}
            return {"ok": True, "owner_id": owner_id.strip(), "active": False}
        finally:
            con.close()

    def is_authorized_approver(self, approver_id: str) -> bool:
        if not approver_id or not approver_id.strip():
            return False
        oid = approver_id.strip()
        if oid.lower().startswith("agent_"):
            return False
        con = self._connect()
        try:
            row = con.execute(
                "SELECT active FROM owner_registry WHERE owner_id = ?", (oid,)
            ).fetchone()
            return bool(row and int(row["active"]) == 1)
        finally:
            con.close()

    def verify_owner_pin(self, approver_id: str, pin: str | None) -> bool:
        if not approver_id or not pin:
            return False
        oid = approver_id.strip()
        con = self._connect()
        try:
            row = con.execute(
                "SELECT active, pin_salt, pin_hash FROM owner_registry WHERE owner_id = ?",
                (oid,),
            ).fetchone()
            if not row or int(row["active"]) != 1:
                return False
            computed = _hash_pin(pin.strip(), str(row["pin_salt"]))
            return hmac.compare_digest(computed.encode("utf-8"), str(row["pin_hash"]).encode("utf-8"))
        finally:
            con.close()

    def list_owners(self) -> list[dict[str, Any]]:
        con = self._connect()
        try:
            rows = con.execute(
                "SELECT owner_id, display_name, role, active, created_at, updated_at FROM owner_registry ORDER BY owner_id"
            ).fetchall()
            return [
                {
                    "owner_id": r["owner_id"],
                    "display_name": r["display_name"],
                    "role": r["role"],
                    "active": bool(r["active"]),
                    "strong_auth_configured": True,
                }
                for r in rows
            ]
        finally:
            con.close()
