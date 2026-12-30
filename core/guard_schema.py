"""Framework-agnostic Universal Action Schema & Decision models for Safdo Shield AI.

Any multi-agent framework (MCP, LangGraph, CrewAI, AutoGen, OpenAI Agents SDK,
or custom Python agents) submits an AgentAction and receives a deterministic
Decision backed by the Policy Decision Point, Domain Packs, Approval Engine,
Kill Switch, and tamper-evident SHA-256 Audit Chain.

The LLM is NEVER the final security authority.
"""

from __future__ import annotations

import time
from typing import Any, Literal

from pydantic import BaseModel, Field

from core.models import ActionSpec


class AgentAction(BaseModel):
    """Canonical framework-neutral representation of a proposed agent action."""

    agent_id: str = Field(..., min_length=1, description="Unique identifier of the calling agent.")
    framework: str = Field(
        default="custom",
        description="Originating agent framework (e.g. mcp, langgraph, crewai, autogen, openai-agents, custom).",
    )
    domain: str = Field(
        default="auto",
        description=(
            "Target domain pack id (payments_banking, enterprise_procurement_bec, hr_recruitment, "
            "devops_software, customer_support, crypto_digital_assets) or 'auto'/'general'."
        ),
    )
    action: str = Field(..., min_length=1, description="Tool or action name being attempted.")
    arguments: dict[str, Any] = Field(default_factory=dict, description="Structured tool arguments.")
    target: str | None = Field(default=None, description="Target resource, counterparty, URL, wallet, or payee.")
    amount: float | str | None = Field(default=None, description="Optional monetary or token amount.")
    currency: str | None = Field(default=None, description="Optional currency or token symbol (e.g. USD, EUR, INR, USDT).")
    data_classification: Literal["PUBLIC", "INTERNAL", "CONFIDENTIAL", "PII", "RESTRICTED"] = Field(
        default="INTERNAL",
        description="Sensitivity classification of data touched by the action.",
    )
    session_context: dict[str, Any] = Field(
        default_factory=dict,
        description="Session/user context (user_id, session_id, source_channel, untrusted_context, etc.).",
    )

    def numeric_amount(self) -> float | None:
        if self.amount is None:
            return None
        if isinstance(self.amount, (int, float)):
            return float(self.amount)
        cleaned = str(self.amount).strip().replace(",", "").replace("$", "")
        if not cleaned:
            return None
        try:
            return float(cleaned)
        except ValueError:
            return None

    def to_action_spec(self) -> ActionSpec:
        """Convert to the core ActionSpec used by PDP guardians and payload-bound approvals."""
        requester = str(
            self.session_context.get("user_id")
            or self.session_context.get("requester_id")
            or "owner_deepak"
        )
        target_external = bool(
            self.session_context.get("target_external")
            or self.arguments.get("target_external")
            or self.arguments.get("external")
            or (self.target is not None and (self.target.startswith("http") or "@" in self.target or self.target.startswith("0x")))
        )
        # Embed domain & framework in args copy so payload digest binds them too
        merged_args = dict(self.arguments)
        merged_args.setdefault("_domain", self.domain)
        merged_args.setdefault("_framework", self.framework)
        merged_args.setdefault("_data_classification", self.data_classification)
        return ActionSpec(
            tool=self.action.strip(),
            args=merged_args,
            target_resource=(self.target or self.domain or "local_workspace").strip(),
            amount=None if self.amount is None else str(self.amount).strip(),
            currency=None if self.currency is None else str(self.currency).strip().upper(),
            recipient=self.target,
            agent_id=self.agent_id.strip(),
            requester_id=requester.strip(),
            target_external=target_external,
        )


class Decision(BaseModel):
    """Deterministic security decision returned by Safdo Shield AI."""

    decision_id: str
    decision: Literal["allow", "require_approval", "block"]
    risk_tier: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"]
    reasons: list[str] = Field(default_factory=list)
    matched_controls: list[str] = Field(default_factory=list)
    domain_pack: str | None = None
    approval_ticket_id: str | None = None
    action_digest: str | None = None
    audit_event_id: int | None = None
    kill_switch_active: bool = False
    framework: str = "custom"
    agent_id: str = ""
    action: str = ""
    created_at: float = Field(default_factory=time.time)
