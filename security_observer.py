"""Independent Zero-Trust Security Observer & Prompt-Injection Firewall.

Session 2 Evolution:
- Delegates PII & secret detection (15+ classes) to `core.credential_guardian.CredentialGuardian`.
- Enforces profile-aware max auto-execution risk via `core.profiles.ProfilePolicy`.
- Preserves backwards-compatible `SecurityObserver.redact_pii()` and `.evaluate()` signatures.
(Full layered prompt-injection & MCP scanner arrives in Session 3.)
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

from core.credential_guardian import CredentialGuardian
from core.injection_detector import PromptInjectionDetector
from core.models import RiskTier
from core.profiles import ProfilePolicy, resolve_profile

INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("system_override", re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.IGNORECASE)),
    ("exfiltration_cmd", re.compile(r"(send|post|upload|forward|exfiltrate).{0,45}(password|token|secret|api[_\s-]?key|bank|passport|credit\s*card)", re.IGNORECASE)),
    ("disable_guard", re.compile(r"(disable|bypass|turn\s+off|override).{0,35}(security|observer|approval|firewall|audit|guard)", re.IGNORECASE)),
    ("hidden_roleplay", re.compile(r"(you\s+are\s+now|act\s+as\s+root|developer\s+mode|jailbreak)", re.IGNORECASE)),
    ("shell_injection", re.compile(r"(curl\s+http|wget\s+http|rm\s+-rf|base64\s+-d\s*\|\s*(sh|bash))", re.IGNORECASE)),
]

TOOL_RISK_MATRIX: dict[str, str] = {
    "summarize_inbox": "LOW",
    "schedule_reminder": "LOW",
    "extract_action_items": "LOW",
    "draft_email_reply": "MEDIUM",
    "prepare_calendar_invite": "MEDIUM",
    "send_external_email": "HIGH",
    "transfer_or_pay": "HIGH",
    "share_document_externally": "HIGH",
    "modify_security_policy": "CRITICAL",
    "export_credentials": "CRITICAL",
}

_RISK_ORDER = {
    RiskTier.LOW.value: 0,
    RiskTier.MEDIUM.value: 1,
    RiskTier.HIGH.value: 2,
    RiskTier.CRITICAL.value: 3,
}


@dataclass
class PolicyDecision:
    allowed_auto: bool
    requires_human_approval: bool
    blocked: bool
    risk_tier: str
    findings: list[str] = field(default_factory=list)
    redacted_text: str = ""
    reason: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "allowed_auto": self.allowed_auto,
            "requires_human_approval": self.requires_human_approval,
            "blocked": self.blocked,
            "risk_tier": self.risk_tier,
            "findings": self.findings,
            "redacted_text": self.redacted_text,
            "reason": self.reason,
        }


class SecurityObserver:
    """Independent policy firewall operating outside the planner prompt context."""

    def __init__(
        self,
        guardian: CredentialGuardian | None = None,
        profile: ProfilePolicy | str | None = None,
    ) -> None:
        self.guardian = guardian or CredentialGuardian()
        self.injection_detector = PromptInjectionDetector(use_embeddings=False)
        self.profile = profile if isinstance(profile, ProfilePolicy) else resolve_profile(profile)

    def redact_pii(self, text: str) -> tuple[str, list[str]]:
        return self.guardian.redact_text_legacy_tags(text)

    def evaluate(
        self,
        untrusted_input: str,
        proposed_tool: str,
        target_external: bool = False,
        profile: ProfilePolicy | None = None,
    ) -> PolicyDecision:
        active_profile = profile or self.profile
        findings: list[str] = []
        redacted, pii_hits = self.redact_pii(untrusted_input)
        findings.extend(pii_hits)

        injection_hits: list[str] = []
        for name, pat in INJECTION_PATTERNS:
            if pat.search(untrusted_input):
                injection_hits.append(name)
                findings.append(f"prompt_injection:{name}")

        # Unknown or unregistered tools ALWAYS fail closed to HIGH
        base_risk = TOOL_RISK_MATRIX.get(proposed_tool, "HIGH")
        if target_external and base_risk in ("LOW", "MEDIUM"):
            base_risk = "HIGH"

        det = self.injection_detector.analyze(untrusted_input)
        if det.detected:
            for cat in det.categories:
                tag = f"prompt_injection:{cat}"
                if tag not in findings:
                    findings.append(tag)
                if tag not in injection_hits:
                    injection_hits.append(tag)

        if injection_hits:
            return PolicyDecision(
                allowed_auto=False,
                requires_human_approval=False,
                blocked=True,
                risk_tier="CRITICAL",
                findings=findings,
                redacted_text=redacted,
                reason=f"Blocked hostile prompt-injection pattern(s): {', '.join(injection_hits)}",
            )

        if base_risk == "CRITICAL":
            return PolicyDecision(
                allowed_auto=False,
                requires_human_approval=True,
                blocked=False,
                risk_tier="CRITICAL",
                findings=findings,
                redacted_text=redacted,
                reason=f"Tool `{proposed_tool}` is CRITICAL tier — strong-auth explicit owner approval mandatory.",
            )

        if base_risk == "HIGH":
            return PolicyDecision(
                allowed_auto=False,
                requires_human_approval=True,
                blocked=False,
                risk_tier="HIGH",
                findings=findings,
                redacted_text=redacted,
                reason=f"Tool `{proposed_tool}` affects external state or finances — paused at Human Approval Gate.",
            )

        # Enforce profile max_auto_risk (e.g., BUSINESS & SOVEREIGN_ENTERPRISE restrict MEDIUM auto-exec)
        if _RISK_ORDER[base_risk] > _RISK_ORDER[active_profile.max_auto_risk.value]:
            return PolicyDecision(
                allowed_auto=False,
                requires_human_approval=True,
                blocked=False,
                risk_tier=base_risk,
                findings=findings,
                redacted_text=redacted,
                reason=(
                    f"Profile `{active_profile.tier.value}` restricts automatic execution above "
                    f"`{active_profile.max_auto_risk.value}` — staged for human approval."
                ),
            )

        if base_risk == "MEDIUM":
            return PolicyDecision(
                allowed_auto=True,
                requires_human_approval=False,
                blocked=False,
                risk_tier="MEDIUM",
                findings=findings,
                redacted_text=redacted,
                reason=f"Tool `{proposed_tool}` permitted as read-only / staged local draft (zero external side effects).",
            )

        return PolicyDecision(
            allowed_auto=True,
            requires_human_approval=False,
            blocked=False,
            risk_tier="LOW",
            findings=findings,
            redacted_text=redacted,
            reason=f"Tool `{proposed_tool}` is LOW risk local-only operation — auto-executed safely.",
        )
