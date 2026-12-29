"""Base interface for Safdo Shield AI Guardian Plugins."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from core.models import ActionSpec


@dataclass(frozen=True)
class GuardianVerdict:
    guardian_id: str
    decision: str  # "ALLOW" | "APPROVAL_REQUIRED" | "BLOCK"
    risk_tier: str  # "LOW" | "MEDIUM" | "HIGH" | "CRITICAL"
    reason: str
    findings: list[str] = field(default_factory=list)
    policy_rule: str = "default"

    def to_dict(self) -> dict[str, Any]:
        return {
            "guardian_id": self.guardian_id,
            "decision": self.decision,
            "risk_tier": self.risk_tier,
            "reason": self.reason,
            "findings": self.findings,
            "policy_rule": self.policy_rule,
        }


class GuardianPlugin(ABC):
    """Abstract base class for every domain Guardian plugin."""

    guardian_id: str
    display_name: str
    domain: str
    description: str
    maturity: str = "IMPLEMENTED AND TESTED"

    @abstractmethod
    def evaluate(self, action: ActionSpec, context: dict[str, Any]) -> GuardianVerdict:
        """Deterministically evaluate a proposed ActionSpec within this guardian's domain."""

    def info(self) -> dict[str, Any]:
        return {
            "guardian_id": self.guardian_id,
            "display_name": self.display_name,
            "domain": self.domain,
            "description": self.description,
            "maturity": self.maturity,
        }
