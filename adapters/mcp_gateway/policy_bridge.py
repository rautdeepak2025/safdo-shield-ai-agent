"""Decision bridge between MCP tools/call requests and Safdo Shield AI.

Status: IMPLEMENTED AND TESTED (decision layer & synthetic upstream);
        IMPLEMENTED BUT NOT FULLY VALIDATED (live third-party MCP client interop).
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Any

from core.guard_schema import AgentAction, Decision
from safdo_guard import SafdoClient

DEFAULT_TOOL_DOMAIN_MAP: dict[str, str] = {
    "pay_vendor": "enterprise_procurement_bec",
    "update_vendor_bank": "enterprise_procurement_bec",
    "export_customers": "customer_support",
    "issue_refund": "customer_support",
    "run_shell": "devops_software",
    "deploy_prod": "devops_software",
    "erc20_approve": "crypto_digital_assets",
    "transfer_crypto": "crypto_digital_assets",
    "bank_transfer": "payments_banking",
    "update_payroll": "hr_recruitment",
}


@dataclass(frozen=True)
class McpGatewayOutcome:
    """Result of evaluating (and optionally forwarding) an MCP tools/call request."""

    forwarded: bool
    decision: Decision
    upstream_result: Any = None
    message: str = ""

    def to_mcp_payload(self) -> dict[str, Any]:
        return {
            "forwarded": self.forwarded,
            "decision": self.decision.decision,
            "decision_id": self.decision.decision_id,
            "risk_tier": self.decision.risk_tier,
            "reasons": self.decision.reasons,
            "matched_controls": self.decision.matched_controls,
            "approval_ticket_id": self.decision.approval_ticket_id,
            "audit_event_id": self.decision.audit_event_id,
            "upstream_result": self.upstream_result,
            "message": self.message,
        }


class McpGuardBridge:
    """Intercepts MCP tools/call invocations and enforces Safdo Shield decisions."""

    def __init__(
        self,
        client: SafdoClient,
        *,
        agent_id: str = "mcp_client_agent",
        tool_domain_map: dict[str, str] | None = None,
    ) -> None:
        self.client = client
        self.agent_id = agent_id
        self.tool_domain_map = dict(DEFAULT_TOOL_DOMAIN_MAP)
        if tool_domain_map:
            self.tool_domain_map.update(tool_domain_map)

    def build_action(
        self,
        tool_name: str,
        arguments: dict[str, Any] | None = None,
        *,
        agent_id: str | None = None,
        session_context: dict[str, Any] | None = None,
    ) -> AgentAction:
        args = dict(arguments or {})
        domain = str(args.get("domain") or self.tool_domain_map.get(tool_name, "auto"))
        target = (
            args.get("target")
            or args.get("recipient")
            or args.get("vendor")
            or args.get("to_address")
            or args.get("payee")
        )
        data_cls = str(args.get("data_classification") or ("PII" if "customer" in tool_name or "pii" in tool_name else "INTERNAL"))
        if data_cls not in {"PUBLIC", "INTERNAL", "CONFIDENTIAL", "PII", "RESTRICTED"}:
            data_cls = "INTERNAL"
        return AgentAction(
            agent_id=agent_id or self.agent_id,
            framework="mcp",
            domain=domain,
            action=tool_name,
            arguments=args,
            target=None if target is None else str(target),
            amount=args.get("amount"),
            currency=None if args.get("currency") is None else str(args.get("currency")),
            data_classification=data_cls,  # type: ignore[arg-type]
            session_context=dict(session_context or {}),
        )

    def evaluate_and_forward_sync(
        self,
        tool_name: str,
        arguments: dict[str, Any] | None,
        forward_fn: Callable[[str, dict[str, Any]], Any],
        *,
        agent_id: str | None = None,
        session_context: dict[str, Any] | None = None,
    ) -> McpGatewayOutcome:
        args = dict(arguments or {})
        action = self.build_action(tool_name, args, agent_id=agent_id, session_context=session_context)
        decision = self.client.decide(action)
        if decision.decision == "block":
            return McpGatewayOutcome(
                forwarded=False,
                decision=decision,
                message=f"Safdo MCP Gateway BLOCKED '{tool_name}': {'; '.join(decision.reasons)}",
            )
        if decision.decision == "require_approval":
            return McpGatewayOutcome(
                forwarded=False,
                decision=decision,
                message=(
                    f"Safdo MCP Gateway HELD '{tool_name}' for human approval "
                    f"(ticket_id={decision.approval_ticket_id}): {'; '.join(decision.reasons)}"
                ),
            )
        upstream_res = forward_fn(tool_name, args)
        return McpGatewayOutcome(
            forwarded=True,
            decision=decision,
            upstream_result=upstream_res,
            message=f"Safdo MCP Gateway ALLOWED '{tool_name}' and forwarded to upstream MCP server.",
        )

    async def evaluate_and_forward_async(
        self,
        tool_name: str,
        arguments: dict[str, Any] | None,
        forward_fn: Callable[[str, dict[str, Any]], Awaitable[Any]],
        *,
        agent_id: str | None = None,
        session_context: dict[str, Any] | None = None,
    ) -> McpGatewayOutcome:
        args = dict(arguments or {})
        action = self.build_action(tool_name, args, agent_id=agent_id, session_context=session_context)
        decision = self.client.decide(action)
        if decision.decision == "block":
            return McpGatewayOutcome(
                forwarded=False,
                decision=decision,
                message=f"Safdo MCP Gateway BLOCKED '{tool_name}': {'; '.join(decision.reasons)}",
            )
        if decision.decision == "require_approval":
            return McpGatewayOutcome(
                forwarded=False,
                decision=decision,
                message=(
                    f"Safdo MCP Gateway HELD '{tool_name}' for human approval "
                    f"(ticket_id={decision.approval_ticket_id}): {'; '.join(decision.reasons)}"
                ),
            )
        upstream_res = await forward_fn(tool_name, args)
        return McpGatewayOutcome(
            forwarded=True,
            decision=decision,
            upstream_result=upstream_res,
            message=f"Safdo MCP Gateway ALLOWED '{tool_name}' and forwarded to upstream MCP server.",
        )
