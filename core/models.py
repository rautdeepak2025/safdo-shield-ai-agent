"""Typed domain models for the SAFDO AEGIS ONE Security Control Plane."""

from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Any


class RiskTier(str, Enum):
    LOW = "LOW"
    MEDIUM = "MEDIUM"
    HIGH = "HIGH"
    CRITICAL = "CRITICAL"


class ProfileTier(str, Enum):
    PERSONAL = "PERSONAL"
    GUARDIAN = "GUARDIAN"
    BUSINESS = "BUSINESS"
    SOVEREIGN_ENTERPRISE = "SOVEREIGN_ENTERPRISE"


class TrustLevel(str, Enum):
    OWNER_VERIFIED = "OWNER_VERIFIED"
    INTERNAL_AGENT = "INTERNAL_AGENT"
    EXTERNAL_UNTRUSTED = "EXTERNAL_UNTRUSTED"
    UNKNOWN = "UNKNOWN"


class CapabilityMaturity(str, Enum):
    IMPLEMENTED_AND_TESTED = "IMPLEMENTED AND TESTED"
    IMPLEMENTED_NOT_VALIDATED = "IMPLEMENTED BUT NOT FULLY VALIDATED"
    SIMULATED = "SIMULATED"
    PLANNED = "PLANNED"


@dataclass(frozen=True)
class ActionSpec:
    """Canonical representation of a proposed agent action bound to approvals & policy."""

    tool: str
    args: dict[str, Any] = field(default_factory=dict)
    target_resource: str = "local_workspace"
    amount: str | None = None
    currency: str | None = None
    recipient: str | None = None
    agent_id: str = "agent_personal_default"
    requester_id: str = "owner_deepak"
    target_external: bool = False

    def canonical_dict(self) -> dict[str, Any]:
        return {
            "tool": self.tool.strip(),
            "args": self.args,
            "target_resource": self.target_resource.strip(),
            "amount": None if self.amount is None else str(self.amount).strip(),
            "currency": None if self.currency is None else str(self.currency).strip().upper(),
            "recipient": None if self.recipient is None else str(self.recipient).strip(),
            "agent_id": self.agent_id.strip(),
            "requester_id": self.requester_id.strip(),
            "target_external": bool(self.target_external),
        }


@dataclass(frozen=True)
class CredentialFinding:
    category: str
    severity: str
    count: int
    redacted_placeholder: str
    field_path: str = "text"

    def to_dict(self) -> dict[str, Any]:
        return {
            "category": self.category,
            "severity": self.severity,
            "count": self.count,
            "redacted_placeholder": self.redacted_placeholder,
            "field_path": self.field_path,
        }
