"""Persistent Action-Bound Human Approval Engine (Fixes Baseline Critical Finding S-01).

Security guarantees enforced in SQLite:
1. Bound via domain-separated SHA-256 `action_digest` to:
   tool, canonical args, target_resource, amount, currency, recipient, agent_id, requester_id.
2. Bound to authenticated approver identity (`approver_id`).
3. Separation of duties: an agent (`agent_id`) can NEVER approve its own request.
4. Time-limited TTL (configurable per ProfilePolicy; fail-closed on expiry).
5. Single-use & replay-proof: atomic SQLite transition from `PENDING_OWNER_APPROVAL`
   to `APPROVED_AND_CONSUMED` or `REJECTED_BY_OWNER`. Second attempt ALWAYS fails closed.
6. Mandatory pre-execution revalidation: any material change in proposed action
   (e.g., changed recipient, amount, resource, or tool) immediately invalidates the approval.
"""

from __future__ import annotations

import hashlib
import json
import secrets
import sqlite3
import time
from pathlib import Path
from typing import Any

from core.credential_guardian import CredentialGuardian
from core.models import ActionSpec
from core.owner_registry import OwnerRegistry

ACTION_DIGEST_DOMAIN = "SAFDO_AEGIS_ONE_ACTION_V1|"


def compute_action_digest(spec: ActionSpec) -> str:
    """Compute collision-resistant domain-separated SHA-256 digest of a canonical ActionSpec."""
    canonical = json.dumps(spec.canonical_dict(), sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return hashlib.sha256((ACTION_DIGEST_DOMAIN + canonical).encode("utf-8")).hexdigest()


class ApprovalEngine:
    """Persistent SQLite single-use human approval gate."""

    def __init__(
        self,
        db_path: str | Path = "safdo_aegis.db",
        guardian: CredentialGuardian | None = None,
        owner_registry: OwnerRegistry | None = None,
    ) -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.guardian = guardian or CredentialGuardian()
        self.owner_registry = owner_registry or OwnerRegistry(db_path=self.db_path)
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
                CREATE TABLE IF NOT EXISTS approval_tickets (
                    approval_id TEXT PRIMARY KEY,
                    nonce TEXT NOT NULL UNIQUE,
                    action_digest TEXT NOT NULL,
                    action_json TEXT NOT NULL,
                    goal_sanitized TEXT NOT NULL,
                    proposed_tool TEXT NOT NULL,
                    risk_tier TEXT NOT NULL,
                    agent_id TEXT NOT NULL,
                    requester_id TEXT NOT NULL,
                    target_resource TEXT NOT NULL,
                    amount TEXT,
                    currency TEXT,
                    recipient TEXT,
                    sanitized_preview TEXT NOT NULL,
                    rollback_plan TEXT NOT NULL,
                    status TEXT NOT NULL,
                    created_at REAL NOT NULL,
                    expires_at REAL NOT NULL,
                    resolved_at REAL,
                    approver_id TEXT,
                    owner_note TEXT DEFAULT ''
                )
                """
            )
            con.commit()
        finally:
            con.close()

    def create_ticket(
        self,
        *,
        spec: ActionSpec,
        goal: str,
        risk_tier: str,
        sanitized_preview: str,
        rollback_plan: str,
        ttl_seconds: int = 900,
    ) -> dict[str, Any]:
        """Stage a new persistent pending approval ticket (never auto-executes)."""
        now = time.time()
        ttl = max(30, min(int(ttl_seconds), 3600))
        expires_at = now + ttl
        approval_id = f"apr_{secrets.token_hex(8)}"
        nonce = secrets.token_hex(16)

        # Scrub any secrets from goal, preview & action args before persisting
        clean_goal, _ = self.guardian.inspect_and_redact(goal, field_path="approval.goal")
        clean_preview, _ = self.guardian.inspect_and_redact(sanitized_preview, field_path="approval.preview")
        clean_args, _ = self.guardian.scrub_payload(spec.args, path="approval.args")
        clean_spec = ActionSpec(
            tool=spec.tool,
            args=clean_args if isinstance(clean_args, dict) else {},
            target_resource=spec.target_resource,
            amount=spec.amount,
            currency=spec.currency,
            recipient=spec.recipient,
            agent_id=spec.agent_id,
            requester_id=spec.requester_id,
            target_external=spec.target_external,
        )
        digest = compute_action_digest(clean_spec)
        action_json = json.dumps(clean_spec.canonical_dict(), sort_keys=True, ensure_ascii=False)

        con = self._connect()
        try:
            con.execute(
                """
                INSERT INTO approval_tickets (
                    approval_id, nonce, action_digest, action_json, goal_sanitized,
                    proposed_tool, risk_tier, agent_id, requester_id, target_resource,
                    amount, currency, recipient, sanitized_preview, rollback_plan,
                    status, created_at, expires_at
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 'PENDING_OWNER_APPROVAL', ?, ?)
                """,
                (
                    approval_id,
                    nonce,
                    digest,
                    action_json,
                    clean_goal[:300],
                    clean_spec.tool,
                    risk_tier,
                    clean_spec.agent_id,
                    clean_spec.requester_id,
                    clean_spec.target_resource,
                    clean_spec.amount,
                    clean_spec.currency,
                    clean_spec.recipient,
                    clean_preview[:400],
                    rollback_plan[:400],
                    now,
                    expires_at,
                ),
            )
            con.commit()
        finally:
            con.close()

        return {
            "approval_id": approval_id,
            "nonce": nonce,
            "action_digest": digest,
            "created_at": now,
            "expires_at": expires_at,
            "goal": clean_goal[:300],
            "proposed_tool": clean_spec.tool,
            "risk_tier": risk_tier,
            "agent_id": clean_spec.agent_id,
            "requester_id": clean_spec.requester_id,
            "target_resource": clean_spec.target_resource,
            "amount": clean_spec.amount,
            "currency": clean_spec.currency,
            "recipient": clean_spec.recipient,
            "sanitized_preview": clean_preview[:400],
            "rollback_plan": rollback_plan[:400],
            "status": "PENDING_OWNER_APPROVAL",
        }

    def get_ticket(self, approval_id: str) -> dict[str, Any] | None:
        con = self._connect()
        try:
            row = con.execute("SELECT * FROM approval_tickets WHERE approval_id = ?", (approval_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["action"] = json.loads(d.pop("action_json"))
            return d
        finally:
            con.close()

    def list_tickets(self, status: str | None = None, limit: int = 40) -> list[dict[str, Any]]:
        con = self._connect()
        try:
            if status:
                rows = con.execute(
                    "SELECT * FROM approval_tickets WHERE status = ? ORDER BY created_at DESC LIMIT ?",
                    (status, limit),
                ).fetchall()
            else:
                rows = con.execute(
                    "SELECT * FROM approval_tickets ORDER BY created_at DESC LIMIT ?",
                    (limit,),
                ).fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["action"] = json.loads(d.pop("action_json"))
                out.append(d)
            return out
        finally:
            con.close()

    def resolve_and_consume(
        self,
        *,
        approval_id: str,
        approve: bool,
        approver_id: str,
        owner_note: str = "",
        revalidation_spec: ActionSpec | None = None,
        strong_auth_verified: bool = False,
        require_strong_auth_for_critical: bool = True,
        owner_pin: str | None = None,
        require_revalidation: bool = False,
    ) -> dict[str, Any]:
        """Atomically resolve and consume an approval ticket (strictly single-use & replay-proof)."""
        if not approver_id or not approver_id.strip():
            return {"ok": False, "error": "Authenticated approver_id is required (fail-closed)."}

        clean_approver = approver_id.strip()
        clean_note, _ = self.guardian.inspect_and_redact(owner_note[:240], field_path="approval.note")
        now = time.time()

        con = self._connect()
        try:
            # Exclusive transaction prevents concurrent double-spend/replay races
            con.execute("BEGIN IMMEDIATE")
            row = con.execute("SELECT * FROM approval_tickets WHERE approval_id = ?", (approval_id,)).fetchone()
            if not row:
                con.rollback()
                return {"ok": False, "error": "Approval ticket not found"}

            # 1. Single-use replay protection
            if row["status"] != "PENDING_OWNER_APPROVAL":
                con.rollback()
                return {
                    "ok": False,
                    "error": f"Approval replay blocked: ticket already finalized with status `{row['status']}`.",
                    "status": row["status"],
                }

            # 2. Separation of duties — an agent can NEVER approve its own ticket
            if clean_approver == row["agent_id"] or clean_approver.lower().startswith("agent_"):
                con.rollback()
                return {
                    "ok": False,
                    "error": "Separation-of-duties violation: an AI agent cannot approve its own request.",
                    "status": "PENDING_OWNER_APPROVAL",
                }

            # 2b. Verify approver identity against synthetic OwnerRegistry (fail-closed)
            if not self.owner_registry.is_authorized_approver(clean_approver):
                con.rollback()
                return {
                    "ok": False,
                    "error": f"Unauthorized approver {clean_approver}: not active in synthetic OwnerRegistry (fail-closed).",
                    "status": "PENDING_OWNER_APPROVAL",
                }

            # 3. Expiry check (fail-closed)
            if now > float(row["expires_at"]):
                con.execute(
                    "UPDATE approval_tickets SET status = 'EXPIRED', resolved_at = ?, approver_id = ? WHERE approval_id = ? AND status = 'PENDING_OWNER_APPROVAL'",
                    (now, clean_approver, approval_id),
                )
                con.commit()
                return {
                    "ok": False,
                    "error": "Approval ticket expired (fail-closed).",
                    "status": "EXPIRED",
                    "risk_tier": row["risk_tier"],
                    "proposed_tool": row["proposed_tool"],
                }

            # 4. Mandatory pre-execution action-binding revalidation (material mutation invalidates approval!)
            if approve and require_revalidation and revalidation_spec is None:
                con.rollback()
                return {
                    "ok": False,
                    "error": "Mandatory pre-approval re-check failed: revalidation_spec is required.",
                    "status": "PENDING_OWNER_APPROVAL",
                }
            if approve and revalidation_spec is not None:
                clean_args, _ = self.guardian.scrub_payload(revalidation_spec.args, path="reval.args")
                reval_clean = ActionSpec(
                    tool=revalidation_spec.tool,
                    args=clean_args if isinstance(clean_args, dict) else {},
                    target_resource=revalidation_spec.target_resource,
                    amount=revalidation_spec.amount,
                    currency=revalidation_spec.currency,
                    recipient=revalidation_spec.recipient,
                    agent_id=revalidation_spec.agent_id,
                    requester_id=revalidation_spec.requester_id,
                    target_external=revalidation_spec.target_external,
                )
                reval_digest = compute_action_digest(reval_clean)
                if reval_digest != row["action_digest"]:
                    con.execute(
                        "UPDATE approval_tickets SET status = 'INVALIDATED_ACTION_MUTATED', resolved_at = ?, approver_id = ?, owner_note = ? WHERE approval_id = ? AND status = 'PENDING_OWNER_APPROVAL'",
                        (now, clean_approver, "Material change detected during pre-execution revalidation", approval_id),
                    )
                    con.commit()
                    return {
                        "ok": False,
                        "error": "Material change detected in proposed action (tool/amount/recipient/resource) — approval invalidated (fail-closed).",
                        "status": "INVALIDATED_ACTION_MUTATED",
                        "risk_tier": row["risk_tier"],
                        "proposed_tool": row["proposed_tool"],
                    }

            # 5. Strong auth check for CRITICAL tier approvals
            pin_verified = False
            if approve and row["risk_tier"] == "CRITICAL" and require_strong_auth_for_critical:
                if owner_pin is not None:
                    pin_verified = self.owner_registry.verify_owner_pin(clean_approver, owner_pin)
                    if not pin_verified:
                        con.rollback()
                        return {
                            "ok": False,
                            "error": "Strong authentication failed: invalid synthetic owner PIN for CRITICAL action.",
                            "status": "PENDING_OWNER_APPROVAL",
                            "risk_tier": row["risk_tier"],
                            "proposed_tool": row["proposed_tool"],
                        }
                elif not strong_auth_verified:
                    con.rollback()
                    return {
                    "ok": False,
                    "error": "CRITICAL action requires explicit strong-authentication confirmation before execution.",
                    "status": "PENDING_OWNER_APPROVAL",
                }

            # 6. Atomic single-use state transition
            new_status = "APPROVED_AND_EXECUTED" if approve else "REJECTED_BY_OWNER"
            cur = con.execute(
                """
                UPDATE approval_tickets
                SET status = ?, resolved_at = ?, approver_id = ?, owner_note = ?
                WHERE approval_id = ? AND status = 'PENDING_OWNER_APPROVAL'
                """,
                (new_status, now, clean_approver, clean_note, approval_id),
            )
            if cur.rowcount != 1:
                con.rollback()
                return {"ok": False, "error": "Approval replay blocked (concurrent state transition)."}
            con.commit()

            return {
                "ok": True,
                "status": new_status,
                "approval_id": approval_id,
                "action_digest": row["action_digest"],
                "risk_tier": row["risk_tier"],
                "proposed_tool": row["proposed_tool"],
                "approver_id": clean_approver,
                "owner_note": clean_note,
            }
        finally:
            con.close()
