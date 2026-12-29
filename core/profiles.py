"""Configurable Product Profiles & Entitlements (Single Engine, Four Profiles).

Enforces fail-closed feature entitlements across:
- PERSONAL
- GUARDIAN
- BUSINESS
- SOVEREIGN_ENTERPRISE
"""

from __future__ import annotations

from dataclasses import dataclass
from types import MappingProxyType
from typing import Any

from core.models import ProfileTier, RiskTier


@dataclass(frozen=True)
class ProfilePolicy:
    tier: ProfileTier
    display_name: str
    description: str
    max_auto_risk: RiskTier
    approval_ttl_seconds: int
    require_strong_auth_for_critical: bool
    max_agents: int
    features: frozenset[str]
    data_residency_locked: bool = False

    def has_feature(self, feature: str) -> bool:
        return feature in self.features

    def to_dict(self) -> dict[str, Any]:
        return {
            "tier": self.tier.value,
            "display_name": self.display_name,
            "description": self.description,
            "max_auto_risk": self.max_auto_risk.value,
            "approval_ttl_seconds": self.approval_ttl_seconds,
            "require_strong_auth_for_critical": self.require_strong_auth_for_critical,
            "max_agents": self.max_agents,
            "data_residency_locked": self.data_residency_locked,
            "features": sorted(self.features),
        }


_PERSONAL_FEATURES = frozenset({
    "private_ai_assistant",
    "personal_pii_protection",
    "email_document_threat_analysis",
    "basic_credential_protection",
    "phishing_protection",
    "security_chatbot",
    "signed_audit_checkpoints",
})

_GUARDIAN_FEATURES = _PERSONAL_FEATURES | frozenset({
    "advanced_credential_protection",
    "crypto_wallet_security",
    "transaction_risk_analysis",
    "banking_guardian",
    "advanced_approvals",
    "multi_device_policies",
})

_BUSINESS_FEATURES = _GUARDIAN_FEATURES | frozenset({
    "multi_agent_fleet",
    "employee_identities",
    "rbac_permissions",
    "shared_policies",
    "data_loss_prevention",
    "mcp_security_scanner",
    "security_reporting",
    "agent_kill_switch",
})

_ENTERPRISE_FEATURES = _BUSINESS_FEATURES | frozenset({
    "private_deployment",
    "tenant_isolation",
    "enterprise_sso_policy",
    "advanced_audit_controls",
    "banking_healthcare_profiles",
    "siem_export",
    "data_residency_config",
    "enterprise_key_management",
})


PROFILES: MappingProxyType[ProfileTier, ProfilePolicy] = MappingProxyType({
    ProfileTier.PERSONAL: ProfilePolicy(
        tier=ProfileTier.PERSONAL,
        display_name="Personal",
        description="Private on-device AI assistant with personal PII, credential, email/document & phishing protection.",
        max_auto_risk=RiskTier.MEDIUM,
        approval_ttl_seconds=900,
        require_strong_auth_for_critical=True,
        max_agents=2,
        features=_PERSONAL_FEATURES,
    ),
    ProfileTier.GUARDIAN: ProfilePolicy(
        tier=ProfileTier.GUARDIAN,
        display_name="Guardian",
        description="Advanced credential vaulting, Safdo Crypto Shield, banking transaction risk & multi-device policy controls.",
        max_auto_risk=RiskTier.MEDIUM,
        approval_ttl_seconds=600,
        require_strong_auth_for_critical=True,
        max_agents=5,
        features=_GUARDIAN_FEATURES,
    ),
    ProfileTier.BUSINESS: ProfilePolicy(
        tier=ProfileTier.BUSINESS,
        display_name="Business",
        description="Multi-agent fleet governance, employee RBAC, shared policies, DLP, MCP security & Agent Kill Switch.",
        max_auto_risk=RiskTier.LOW,
        approval_ttl_seconds=600,
        require_strong_auth_for_critical=True,
        max_agents=50,
        features=_BUSINESS_FEATURES,
    ),
    ProfileTier.SOVEREIGN_ENTERPRISE: ProfilePolicy(
        tier=ProfileTier.SOVEREIGN_ENTERPRISE,
        display_name="Sovereign Enterprise",
        description="Private sovereign deployment with tenant isolation, data residency lock, SIEM exports & enterprise key management.",
        max_auto_risk=RiskTier.LOW,
        approval_ttl_seconds=300,
        require_strong_auth_for_critical=True,
        max_agents=1000,
        features=_ENTERPRISE_FEATURES,
        data_residency_locked=True,
    ),
})


def resolve_profile(profile_name: str | ProfileTier | None) -> ProfilePolicy:
    """Resolve profile strictly (fail-closed to PERSONAL on unknown input — never escalates)."""
    if isinstance(profile_name, ProfileTier):
        return PROFILES[profile_name]
    if not profile_name:
        return PROFILES[ProfileTier.PERSONAL]
    normalized = str(profile_name).strip().upper()
    for tier in ProfileTier:
        if tier.value == normalized:
            return PROFILES[tier]
    return PROFILES[ProfileTier.PERSONAL]


def require_entitlement(profile: ProfilePolicy, feature: str) -> tuple[bool, str]:
    """Check whether a feature is permitted under the active profile policy."""
    if profile.has_feature(feature):
        return True, f"Feature `{feature}` enabled under `{profile.tier.value}` profile."
    return False, (
        f"Feature `{feature}` is NOT entitled under `{profile.tier.value}` profile "
        "(fail-closed entitlement guard)."
    )
