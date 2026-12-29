"""Emergency Kill Switch for Safdo Shield AI (v0.3.0).

Immediately suspends a specific AI agent (or ALL_AGENTS globally) in persistent SQLite state.
Resuming a suspended agent requires an authorized human owner and valid synthetic owner PIN.
"""

from __future__ import annotations

import sqlite3
import time
from pathlib import Path
from typing import Any

from core.owner_registry import OwnerRegistry

GLOBAL_KILL_ID = "ALL_AGENTS"


class EmergencyKillSwitch:
    """Persistent fail-closed emergency suspension control for AI agents."""

    def __init__(
        self,
        db_path: str | Path = "safdo_shield.db",
        owner_registry: OwnerRegistry | None = None,
    ) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.owner_registry = owner_registry or OwnerRegistry(db_path=self.db_path)
        self._init_schema()

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(str(self.db_path))
        con.row_factory = sqlite3.Row
        return con

    def _init_schema(self) -> None:
        con = self._connect()
        try:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS kill_switch_state (
                    agent_id TEXT PRIMARY KEY,
                    suspended INTEGER NOT NULL DEFAULT 0,
                    reason TEXT NOT NULL DEFAULT '',
                    updated_by TEXT NOT NULL DEFAULT '',
                    updated_at REAL NOT NULL
                )
                """
            )
            con.commit()
        finally:
            con.close()

    def suspend(self, agent_id: str, reason: str, actor: str = "owner_deepak") -> dict[str, Any]:
        aid = agent_id.strip() or GLOBAL_KILL_ID
        now = time.time()
        con = self._connect()
        try:
            con.execute(
                """
                INSERT INTO kill_switch_state (agent_id, suspended, reason, updated_by, updated_at)
                VALUES (?, 1, ?, ?, ?)
                ON CONFLICT(agent_id) DO UPDATE SET
                    suspended=1,
                    reason=excluded.reason,
                    updated_by=excluded.updated_by,
                    updated_at=excluded.updated_at
                """,
                (aid, reason[:240], actor.strip(), now),
            )
            con.commit()
            return {"ok": True, "agent_id": aid, "suspended": True, "reason": reason[:240], "updated_by": actor}
        finally:
            con.close()

    def resume(self, agent_id: str, actor: str, owner_pin: str) -> dict[str, Any]:
        if not self.owner_registry.is_authorized_approver(actor):
            return {"ok": False, "error": f"Unauthorized actor {actor} cannot resume kill switch."}
        if not self.owner_registry.verify_owner_pin(actor, owner_pin):
            return {"ok": False, "error": "Invalid synthetic owner PIN; agent remains suspended (fail-closed)."}
        aid = agent_id.strip() or GLOBAL_KILL_ID
        now = time.time()
        con = self._connect()
        try:
            con.execute(
                """
                INSERT INTO kill_switch_state (agent_id, suspended, reason, updated_by, updated_at)
                VALUES (?, 0, 'Resumed by verified owner', ?, ?)
                ON CONFLICT(agent_id) DO UPDATE SET
                    suspended=0,
                    reason='Resumed by verified owner',
                    updated_by=excluded.updated_by,
                    updated_at=excluded.updated_at
                """,
                (aid, actor.strip(), now),
            )
            con.commit()
            return {"ok": True, "agent_id": aid, "suspended": False, "updated_by": actor}
        finally:
            con.close()

    def is_suspended(self, agent_id: str) -> tuple[bool, str]:
        con = self._connect()
        try:
            rows = con.execute(
                "SELECT agent_id, suspended, reason FROM kill_switch_state WHERE agent_id IN (?, ?) AND suspended = 1",
                (agent_id, GLOBAL_KILL_ID),
            ).fetchall()
            if not rows:
                return False, ""
            r = rows[0]
            return True, f"Agent suspended by Emergency Kill Switch ({r['agent_id']}): {r['reason']}"
        finally:
            con.close()

    def list_states(self) -> list[dict[str, Any]]:
        con = self._connect()
        try:
            rows = con.execute("SELECT * FROM kill_switch_state ORDER BY updated_at DESC").fetchall()
            return [
                {
                    "agent_id": r["agent_id"],
                    "suspended": bool(r["suspended"]),
                    "reason": r["reason"],
                    "updated_by": r["updated_by"],
                    "updated_at": r["updated_at"],
                }
                for r in rows
            ]
        finally:
            con.close()
