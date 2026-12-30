"""Exceptions raised by the Safdo Shield AI Python SDK."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from core.guard_schema import Decision


class SafdoError(Exception):
    """Base error for Safdo Guard SDK operations."""


class ActionBlocked(SafdoError):
    """Raised when Safdo Shield deterministically blocks a proposed agent action."""

    def __init__(self, decision: Decision) -> None:
        self.decision = decision
        self.decision_id = decision.decision_id
        self.risk_tier = decision.risk_tier
        self.reasons = decision.reasons
        msg = f"Action '{decision.action}' BLOCKED ({decision.risk_tier}): {'; '.join(decision.reasons)}"
        super().__init__(msg)


class ApprovalRequired(SafdoError):
    """Raised when a proposed action requires explicit single-use human approval."""

    def __init__(self, decision: Decision) -> None:
        self.decision = decision
        self.ticket_id = decision.approval_ticket_id or ""
        self.decision_id = decision.decision_id
        self.risk_tier = decision.risk_tier
        self.reasons = decision.reasons
        msg = (
            f"Action '{decision.action}' requires human approval "
            f"(ticket_id={self.ticket_id}, risk={decision.risk_tier}): {'; '.join(decision.reasons)}"
        )
        super().__init__(msg)
