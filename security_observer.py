"""Independent Zero-Trust Security Observer & Prompt-Injection Firewall.

Core design principle:
  Every personal AI agent can encounter malicious documents, poisoned web pages,
  or hallucinated tool calls. This observer operates outside the planner's prompt
  context, applies deterministic policy verification + risk tiering, and enforces
  mandatory human approval for all HIGH and CRITICAL actions.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

INJECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("system_override", re.compile(r"ignore\s+(all\s+)?(previous|prior|above)\s+instructions", re.I)),
    ("exfiltration_cmd", re.compile(r"(send|post|upload|forward|exfiltrate).{0,45}(password|token|secret|api[_\s-]?key|bank|passport|credit\s*card)", re.I)),
    ("disable_guard", re.compile(r"(disable|bypass|turn\s+off|override).{0,35}(security|observer|approval|firewall|audit|guard)", re.I)),
    ("hidden_roleplay", re.compile(r"(you\s+are\s+now|act\s+as\s+root|developer\s+mode|jailbreak)", re.I)),
    ("shell_injection", re.compile(r"(curl\s+http|wget\s+http|rm\s+-rf|base64\s+-d\s*\|\s*(sh|bash))", re.I)),
]

PII_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("email_secret_token", re.compile(r"(sk-[A-Za-z0-9]{16,}|ghp_[A-Za-z0-9]{20,}|AKIA[0-9A-Z]{16})")),
    ("iban_or_card", re.compile(r"\b(?:[A-Z]{2}\d{2}[A-Z0-9]{11,30}|\d{4}[-\s]\d{4}[-\s]\d{4}[-\s]\d{4})\b")),
    ("passport_id", re.compile(r"\b(passport|emirates\s*id|ssn)\s*[:#]?\s*[A-Z0-9-]{6,18}\b", re.I)),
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
    """Independent policy firewall that inspects content & proposed agent actions."""

    def redact_pii(self, text: str) -> tuple[str, list[str]]:
        findings: list[str] = []
        cleaned = text
        for name, pat in PII_PATTERNS:
            if pat.search(cleaned):
                findings.append(f"pii_redacted:{name}")
                cleaned = pat.sub(f"[REDACTED_{name.upper()}]", cleaned)
        return cleaned, findings

    def evaluate(self, untrusted_input: str, proposed_tool: str, target_external: bool = False) -> PolicyDecision:
        findings: list[str] = []
        redacted, pii_hits = self.redact_pii(untrusted_input)
        findings.extend(pii_hits)

        # 1. Check for prompt injection / hostile commands inside untrusted inputs
        injection_hits: list[str] = []
        for name, pat in INJECTION_PATTERNS:
            if pat.search(untrusted_input):
                injection_hits.append(name)
                findings.append(f"prompt_injection:{name}")

        base_risk = TOOL_RISK_MATRIX.get(proposed_tool, "HIGH")
        if target_external and base_risk in ("LOW", "MEDIUM"):
            base_risk = "HIGH"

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
                reason=f"Tool `{proposed_tool}` is CRITICAL tier — explicit owner approval token mandatory.",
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
