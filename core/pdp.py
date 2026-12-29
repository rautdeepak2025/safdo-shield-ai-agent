"""Policy Decision Point (PDP) for Safdo Shield AI (v0.3.0).

Aggregates deterministic verdicts across:
- EmergencyKillSwitch (fail-closed immediate suspension)
- All 9 registered GuardianPlugin instances
- AssetRegistry context
- Active ProfilePolicy entitlements

The LLM is NEVER the final security authority.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from core.asset_registry import AssetRegistry
from core.credential_guardian import CredentialGuardian
from core.guardians.base import GuardianPlugin, GuardianVerdict
from core.guardians.plugins import build_default_guardians
from core.kill_switch import EmergencyKillSwitch
from core.models import ActionSpec

_RISK_RANK = {"LOW": 0, "MEDIUM": 1, "HIGH": 2, "CRITICAL": 3}


@dataclass(frozen=True)
class PDPDecision:
    decision: str  # "ALLOW" | "APPROVAL_REQUIRED" | "BLOCK"
    risk_tier: str
    reason: str
    findings: list[str] = field(default_factory=list)
    verdicts: list[dict[str, Any]] = field(default_factory=list)
    kill_switch_active: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "decision": self.decision,
            "risk_tier": self.risk_tier,
            "reason": self.reason,
            "findings": self.findings,
            "verdicts": self.verdicts,
            "kill_switch_active": self.kill_switch_active,
        }


class PolicyDecisionPoint:
    """Deterministic multi-guardian Policy Decision Point."""

    def __init__(
        self,
        *,
        assets: AssetRegistry,
        kill_switch: EmergencyKillSwitch,
        credential_guardian: CredentialGuardian,
        guardians: list[GuardianPlugin] | None = None,
    ) -> None:
        self.assets = assets
        self.kill_switch = kill_switch
        self.guardians = guardians if guardians is not None else build_default_guardians(
            assets=assets,
            credential_guardian=credential_guardian,
        )

    def list_guardians(self) -> list[dict[str, Any]]:
        return [g.info() for g in self.guardians]

    def evaluate(self, action: ActionSpec, context: dict[str, Any] | None = None) -> PDPDecision:
        ctx = context or {}
        # 1. Kill switch check (highest priority, fail-closed)
        suspended, reason = self.kill_switch.is_suspended(action.agent_id)
        if suspended:
            return PDPDecision(
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason=reason,
                findings=["emergency_kill_switch_active"],
                verdicts=[],
                kill_switch_active=True,
            )

        # 2. Evaluate all 9 guardian plugins deterministically
        verdicts: list[GuardianVerdict] = [g.evaluate(action, ctx) for g in self.guardians]
        verdict_dicts = [v.to_dict() for v in verdicts]
        all_findings: list[str] = []
        max_risk = "LOW"
        for v in verdicts:
            all_findings.extend(v.findings)
            if _RISK_RANK.get(v.risk_tier, 0) > _RISK_RANK.get(max_risk, 0):
                max_risk = v.risk_tier

        blocks = [v for v in verdicts if v.decision == "BLOCK"]
        if blocks:
            return PDPDecision(
                decision="BLOCK",
                risk_tier=max_risk if _RISK_RANK[max_risk] >= _RISK_RANK["HIGH"] else "CRITICAL",
                reason="; ".join(b.reason for b in blocks),
                findings=all_findings,
                verdicts=verdict_dicts,
            )

        approvals = [v for v in verdicts if v.decision == "APPROVAL_REQUIRED"]
        if approvals:
            return PDPDecision(
                decision="APPROVAL_REQUIRED",
                risk_tier=max_risk if _RISK_RANK[max_risk] >= _RISK_RANK["HIGH"] else "HIGH",
                reason="; ".join(a.reason for a in approvals),
                findings=all_findings,
                verdicts=verdict_dicts,
            )

        return PDPDecision(
            decision="ALLOW",
            risk_tier=max_risk,
            reason="All 9 domain guardians permitted this action.",
            findings=all_findings,
            verdicts=verdict_dicts,
        )
