"""Framework-agnostic GuardEngine for Safdo Shield AI.

Orchestrates the existing security control plane for any external or local
multi-agent framework without duplicating core logic:
  1. EmergencyKillSwitch (fail-closed)
  2. PromptInjectionDetector (deterministic adversarial-text analysis)
  3. CredentialGuardian (secret redaction + exfiltration guard)
  4. PolicyDecisionPoint (all 9 core Guardian plugins)
  5. DomainPackRegistry (6 pluggable domain risk packs)
  6. ApprovalEngine (single-use payload-bound human approval tickets)
  7. AuditEngine (tamper-evident SHA-256 hash chain + Ed25519 checkpoints)

The LLM is NEVER the final security authority.
"""

from __future__ import annotations

import secrets
import sqlite3
import time
from pathlib import Path
from typing import Any

from core.approval_engine import ApprovalEngine, compute_action_digest
from core.asset_registry import AssetRegistry
from core.audit_engine import AuditEngine
from core.credential_guardian import CredentialGuardian
from core.domain_packs import DomainPackRegistry, build_default_domain_packs
from core.guard_schema import AgentAction, Decision
from core.injection_detector import PromptInjectionDetector
from core.kill_switch import EmergencyKillSwitch
from core.models import ActionSpec
from core.owner_registry import OwnerRegistry
from core.pdp import PolicyDecisionPoint

_RISK_RANK = {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}


class GuardEngine:
    """Universal deterministic decision engine reusable in-process or via REST."""

    def __init__(
        self,
        *,
        db_path: str | Path,
        pdp: PolicyDecisionPoint,
        approvals: ApprovalEngine,
        audit: AuditEngine,
        kill_switch: EmergencyKillSwitch,
        credential_guardian: CredentialGuardian,
        domain_packs: DomainPackRegistry | None = None,
        injection_detector: PromptInjectionDetector | None = None,
    ) -> None:
        self.db_path = Path(db_path)
        self.pdp = pdp
        self.approvals = approvals
        self.audit = audit
        self.kill_switch = kill_switch
        self.credential_guardian = credential_guardian
        self.domain_packs = domain_packs or build_default_domain_packs()
        self.injection_detector = injection_detector or PromptInjectionDetector(use_embeddings=False)
        self._init_schema()

    @classmethod
    def from_db(cls, db_path: str | Path = "safdo_guard.db") -> GuardEngine:
        """Create a standalone in-process GuardEngine backed by a SQLite file."""
        path = Path(db_path)
        guardian = CredentialGuardian(db_path=path)
        owners = OwnerRegistry(db_path=path)
        assets = AssetRegistry(db_path=path)
        kill_switch = EmergencyKillSwitch(db_path=path, owner_registry=owners)
        approvals = ApprovalEngine(db_path=path, guardian=guardian, owner_registry=owners)
        audit = AuditEngine(db_path=path, guardian=guardian)
        pdp = PolicyDecisionPoint(assets=assets, kill_switch=kill_switch, credential_guardian=guardian)
        return cls(
            db_path=path,
            pdp=pdp,
            approvals=approvals,
            audit=audit,
            kill_switch=kill_switch,
            credential_guardian=guardian,
        )

    @classmethod
    def from_agent(cls, agent: Any) -> GuardEngine:
        """Wrap an existing SovereignPulseAgent so REST and UI share the same DB, ledger, and kill switch."""
        return cls(
            db_path=agent.db_path,
            pdp=agent.pdp,
            approvals=agent.approvals,
            audit=agent.ledger,
            kill_switch=agent.kill_switch,
            credential_guardian=agent.guardian,
        )

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(self.db_path)
        con.row_factory = sqlite3.Row
        return con

    def _init_schema(self) -> None:
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        con = self._connect()
        try:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS guard_decisions (
                    decision_id TEXT PRIMARY KEY,
                    decision_json TEXT NOT NULL,
                    created_at REAL NOT NULL
                )
                """
            )
            con.commit()
        finally:
            con.close()

    def _save_decision(self, decision: Decision) -> None:
        con = self._connect()
        try:
            con.execute(
                "INSERT OR REPLACE INTO guard_decisions (decision_id, decision_json, created_at) VALUES (?, ?, ?)",
                (decision.decision_id, decision.model_dump_json(), decision.created_at),
            )
            con.commit()
        finally:
            con.close()

    def get_decision(self, decision_id: str) -> Decision | None:
        con = self._connect()
        try:
            row = con.execute(
                "SELECT decision_json FROM guard_decisions WHERE decision_id = ?",
                (decision_id.strip(),),
            ).fetchone()
            if not row:
                return None
            return Decision.model_validate_json(row["decision_json"])
        finally:
            con.close()

    def list_packs(self) -> list[dict[str, Any]]:
        return self.domain_packs.list_packs()

    def decide(self, action: AgentAction) -> Decision:
        """Deterministically evaluate an AgentAction and record it in the audit chain."""
        decision_id = f"dec_{secrets.token_hex(8)}"
        now = time.time()
        spec: ActionSpec = action.to_action_spec()
        action_digest = compute_action_digest(spec)

        # 1. Fail-closed Emergency Kill Switch check
        suspended, ks_reason = self.kill_switch.is_suspended(action.agent_id)
        if suspended:
            ev = self.audit.append(
                "GUARD_DECISION_BLOCKED",
                "CRITICAL",
                action.agent_id,
                {
                    "decision_id": decision_id,
                    "framework": action.framework,
                    "domain": action.domain,
                    "action": action.action,
                    "decision": "block",
                    "kill_switch_active": True,
                    "reason": ks_reason,
                },
            )
            dec = Decision(
                decision_id=decision_id,
                decision="block",
                risk_tier="CRITICAL",
                reasons=[ks_reason],
                matched_controls=["core.emergency_kill_switch"],
                domain_pack=action.domain,
                action_digest=action_digest,
                audit_event_id=int(ev["seq"]),
                kill_switch_active=True,
                framework=action.framework,
                agent_id=action.agent_id,
                action=action.action,
                created_at=now,
            )
            self._save_decision(dec)
            return dec

        reasons: list[str] = []
        matched_controls: list[str] = []
        decision_state = "allow"
        max_risk = "LOW"

        def _escalate(state: str, tier: str) -> None:
            nonlocal decision_state, max_risk
            if _RISK_RANK.get(tier, 0) > _RISK_RANK.get(max_risk, 0):
                max_risk = tier
            order = {"allow": 0, "require_approval": 1, "block": 2}
            if order[state] > order[decision_state]:
                decision_state = state

        # 2. Prompt-injection scan on untrusted context & textual arguments
        untrusted_text = str(action.session_context.get("untrusted_context") or "")
        arg_text = " ".join(str(v) for v in action.arguments.values() if isinstance(v, str))
        scan_text = f"{untrusted_text} {arg_text}".strip()
        if scan_text:
            inj = self.injection_detector.analyze(scan_text)
            if inj.detected:
                _escalate("block", "CRITICAL")
                reasons.append(
                    f"Blocked prompt-injection / untrusted instruction override (signals: {', '.join(inj.matched_signals[:3])})."
                )
                matched_controls.append("core.prompt_injection_detector")

        # 3. Credential / secret leakage scan on arguments
        _, cred_hits = self.credential_guardian.scrub_payload(action.arguments, path="guard.arguments")
        if cred_hits and (spec.target_external or action.data_classification in {"PUBLIC", "INTERNAL"}):
            cats = sorted({h.category for h in cred_hits})
            _escalate("block", "CRITICAL")
            reasons.append(f"Blocked secret/credential exposure in action arguments ({', '.join(cats)}).")
            matched_controls.append("core.credential_guardian")

        # 4. Existing 9-Guardian Policy Decision Point
        pdp_ctx: dict[str, Any] = {
            "domain": action.domain,
            "framework": action.framework,
            "data_classification": action.data_classification,
            "session_context": action.session_context,
        }
        pdp_res = self.pdp.evaluate(spec, pdp_ctx)
        if pdp_res.decision == "BLOCK":
            _escalate("block", pdp_res.risk_tier)
            reasons.append(pdp_res.reason)
            matched_controls.extend(
                f"pdp.{v['guardian_id']}" for v in pdp_res.verdicts if v.get("decision") == "BLOCK"
            )
        elif pdp_res.decision == "APPROVAL_REQUIRED":
            _escalate("require_approval", pdp_res.risk_tier)
            reasons.append(pdp_res.reason)
            matched_controls.extend(
                f"pdp.{v['guardian_id']}" for v in pdp_res.verdicts if v.get("decision") == "APPROVAL_REQUIRED"
            )

        # 5. Pluggable Domain Packs
        packs = self.domain_packs.resolve_for_action(action)
        primary_pack_id: str | None = packs[0].pack_id if packs else (action.domain if action.domain not in {"auto", "general"} else None)
        for pack in packs:
            pv = pack.evaluate(action, pdp_ctx)
            if pv.decision == "BLOCK":
                _escalate("block", pv.risk_tier)
                reasons.append(pv.reason)
                matched_controls.extend(pv.matched_controls)
            elif pv.decision == "APPROVAL_REQUIRED":
                _escalate("require_approval", pv.risk_tier)
                reasons.append(pv.reason)
                matched_controls.extend(pv.matched_controls)
            else:
                matched_controls.extend(pv.matched_controls)

        if not reasons:
            reasons.append("Permitted by Safdo Shield deterministic policy engine and domain pack.")

        # 6. Stage single-use payload-bound approval ticket if approval is required
        approval_ticket_id: str | None = None
        if decision_state == "require_approval":
            ticket = self.approvals.create_ticket(
                spec=spec,
                goal=f"[{action.framework}/{primary_pack_id or action.domain}] {action.action}",
                risk_tier=max_risk,
                sanitized_preview="; ".join(reasons)[:380],
                rollback_plan="Action held prior to execution; reject ticket to cancel with zero side effects.",
            )
            approval_ticket_id = str(ticket["approval_id"])
            action_digest = str(ticket["action_digest"])

        # 7. Append to tamper-evident SHA-256 audit chain
        ev_type = {
            "allow": "GUARD_DECISION_ALLOWED",
            "require_approval": "GUARD_DECISION_APPROVAL_REQUIRED",
            "block": "GUARD_DECISION_BLOCKED",
        }[decision_state]
        ev = self.audit.append(
            ev_type,
            max_risk,
            action.agent_id,
            {
                "decision_id": decision_id,
                "framework": action.framework,
                "domain_pack": primary_pack_id,
                "action": action.action,
                "target": action.target,
                "amount": action.amount,
                "currency": action.currency,
                "decision": decision_state,
                "matched_controls": matched_controls,
                "approval_ticket_id": approval_ticket_id,
                "action_digest": action_digest,
            },
        )

        dec = Decision(
            decision_id=decision_id,
            decision=decision_state,  # type: ignore[arg-type]
            risk_tier=max_risk,  # type: ignore[arg-type]
            reasons=reasons,
            matched_controls=sorted(set(matched_controls)),
            domain_pack=primary_pack_id,
            approval_ticket_id=approval_ticket_id,
            action_digest=action_digest,
            audit_event_id=int(ev["seq"]),
            kill_switch_active=False,
            framework=action.framework,
            agent_id=action.agent_id,
            action=action.action,
            created_at=now,
        )
        self._save_decision(dec)
        return dec

    def resolve_approval(
        self,
        approval_id: str,
        approve: bool,
        *,
        owner_note: str = "",
        approver_id: str = "owner_deepak",
        owner_pin: str | None = None,
        revalidation_action: AgentAction | None = None,
    ) -> dict[str, Any]:
        """Resolve a guard approval ticket, enforcing single-use and payload-hash revalidation."""
        reval_spec = revalidation_action.to_action_spec() if revalidation_action is not None else None
        res = self.approvals.resolve_and_consume(
            approval_id=approval_id,
            approve=approve,
            approver_id=approver_id,
            owner_note=owner_note,
            owner_pin=owner_pin,
            revalidation_spec=reval_spec,
        )
        self.audit.append(
            "GUARD_APPROVAL_RESOLVED",
            "HIGH" if approve else "MEDIUM",
            approver_id,
            {
                "approval_id": approval_id,
                "approve": approve,
                "ok": bool(res.get("ok")),
                "status": res.get("status"),
                "error": res.get("error"),
            },
        )
        return res
