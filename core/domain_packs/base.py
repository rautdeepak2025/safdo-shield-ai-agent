"""Base interface for Safdo Shield AI Domain Packs."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any

from core.guard_schema import AgentAction


@dataclass(frozen=True)
class DomainPackVerdict:
    pack_id: str
    decision: str  # "ALLOW" | "APPROVAL_REQUIRED" | "BLOCK"
    risk_tier: str  # "LOW" | "MEDIUM" | "HIGH" | "CRITICAL"
    reason: str
    matched_controls: list[str] = field(default_factory=list)
    findings: list[str] = field(default_factory=list)
    required_approvals: int = 0

    def to_dict(self) -> dict[str, Any]:
        return {
            "pack_id": self.pack_id,
            "decision": self.decision,
            "risk_tier": self.risk_tier,
            "reason": self.reason,
            "matched_controls": self.matched_controls,
            "findings": self.findings,
            "required_approvals": self.required_approvals,
        }


class DomainPack(ABC):
    """Abstract base class for pluggable domain-specific risk packs."""

    pack_id: str
    name: str
    description: str
    action_types: tuple[str, ...]
    risk_rules: tuple[str, ...]
    required_approvals: int = 1
    status: str = "IMPLEMENTED AND TESTED"

    def supports_action(self, action_name: str) -> bool:
        return action_name.strip().lower() in self.action_types

    @abstractmethod
    def evaluate(self, action: AgentAction, context: dict[str, Any]) -> DomainPackVerdict:
        """Deterministically evaluate an AgentAction against this domain's rules."""

    def info(self) -> dict[str, Any]:
        return {
            "pack_id": self.pack_id,
            "name": self.name,
            "description": self.description,
            "action_types": list(self.action_types),
            "risk_rules": list(self.risk_rules),
            "required_approvals": self.required_approvals,
            "status": self.status,
        }
