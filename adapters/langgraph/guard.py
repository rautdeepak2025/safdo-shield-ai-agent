"""LangGraph tool-node wrapper and guard_tools() helper with native interrupt() support.

Status: IMPLEMENTED AND TESTED (tested against langgraph==1.3.6 with StateGraph,
MemorySaver, interrupt(), and Command(resume=...) without any external LLM API keys).
"""

from __future__ import annotations

import functools
import inspect
from collections.abc import Callable, Iterable
from typing import Any

from core.guard_schema import AgentAction, Decision
from safdo_guard.client import SafdoClient
from safdo_guard.decorator import get_default_client
from safdo_guard.exceptions import ActionBlocked, ApprovalRequired

try:
    from langgraph.types import interrupt as _lg_interrupt
    LANGGRAPH_AVAILABLE = True
except ImportError:  # pragma: no cover
    _lg_interrupt = None
    LANGGRAPH_AVAILABLE = False

ADAPTER_STATUS = "IMPLEMENTED AND TESTED"


def _build_action(tool_name: str, arguments: dict[str, Any], *, domain: str, agent_id: str) -> AgentAction:
    target = (
        arguments.get("target")
        or arguments.get("recipient")
        or arguments.get("vendor")
        or arguments.get("to_address")
        or arguments.get("payee")
    )
    return AgentAction(
        agent_id=agent_id,
        framework="langgraph",
        domain=domain,
        action=tool_name,
        arguments=dict(arguments),
        target=None if target is None else str(target),
        amount=arguments.get("amount"),
        currency=None if arguments.get("currency") is None else str(arguments.get("currency")),
    )


def _blocked_payload(decision: Decision) -> dict[str, Any]:
    return {
        "status": "blocked",
        "decision": decision.decision,
        "decision_id": decision.decision_id,
        "risk_tier": decision.risk_tier,
        "reasons": list(decision.reasons),
        "matched_controls": list(decision.matched_controls),
        "domain_pack": decision.domain_pack,
    }


def _handle_approval(decision: Decision, *, use_interrupt: bool) -> dict[str, Any] | None:
    """Return None if approved (proceed), or a rejection dict if denied."""
    if not use_interrupt or _lg_interrupt is None:
        raise ApprovalRequired(decision)
    resume_val = _lg_interrupt(
        {
            "type": "safdo_approval_required",
            "decision_id": decision.decision_id,
            "approval_ticket_id": decision.approval_ticket_id,
            "action_digest": decision.action_digest,
            "risk_tier": decision.risk_tier,
            "action": decision.action,
            "reasons": list(decision.reasons),
        }
    )
    if isinstance(resume_val, dict):
        approved = bool(resume_val.get("approved"))
        ticket = resume_val.get("approval_ticket_id")
        if ticket and decision.approval_ticket_id and ticket != decision.approval_ticket_id:
            approved = False
    else:
        approved = bool(resume_val)
    if approved:
        return None
    return {
        "status": "rejected",
        "decision": "require_approval",
        "decision_id": decision.decision_id,
        "approval_ticket_id": decision.approval_ticket_id,
        "reasons": ["Human reviewer rejected or mismatched approval ticket during LangGraph interrupt."],
    }


def guard_tool(
    tool: Callable[..., Any],
    *,
    client: SafdoClient | None = None,
    domain: str = "auto",
    agent_id: str = "langgraph_agent",
    action_name: str | None = None,
    use_interrupt: bool = True,
    raise_on_block: bool = False,
) -> Callable[..., Any]:
    """Wrap a Python tool callable for use inside a LangGraph graph."""
    resolved_name = action_name or getattr(tool, "name", None) or getattr(tool, "__name__", "tool")
    sig = inspect.signature(tool)

    @functools.wraps(tool)
    def _wrapped(*args: Any, **kwargs: Any) -> Any:
        bound = sig.bind_partial(*args, **kwargs)
        bound.apply_defaults()
        all_args = dict(bound.arguments)
        act = _build_action(resolved_name, all_args, domain=domain, agent_id=agent_id)
        active_client = client or get_default_client()
        decision = active_client.decide(act)
        if decision.decision == "block":
            if raise_on_block:
                raise ActionBlocked(decision)
            return _blocked_payload(decision)
        if decision.decision == "require_approval":
            rejected = _handle_approval(decision, use_interrupt=use_interrupt)
            if rejected is not None:
                return rejected
        return tool(*args, **kwargs)

    _wrapped.safdo_guarded = True  # type: ignore[attr-defined]
    _wrapped.name = resolved_name  # type: ignore[attr-defined]
    return _wrapped


def guard_tools(
    tools: Iterable[Callable[..., Any]],
    *,
    client: SafdoClient | None = None,
    domain: str = "auto",
    agent_id: str = "langgraph_agent",
    use_interrupt: bool = True,
    raise_on_block: bool = False,
) -> list[Callable[..., Any]]:
    """Wrap a sequence of tools so every invocation is gated by Safdo Shield."""
    return [
        guard_tool(
            t,
            client=client,
            domain=domain,
            agent_id=agent_id,
            use_interrupt=use_interrupt,
            raise_on_block=raise_on_block,
        )
        for t in tools
    ]


class GuardedToolNode:
    """Drop-in LangGraph node that evaluates proposed tool_calls with Safdo Shield."""

    def __init__(
        self,
        tools: Iterable[Callable[..., Any]],
        *,
        client: SafdoClient | None = None,
        default_domain: str = "auto",
        agent_id: str = "langgraph_tool_node",
        use_interrupt: bool = True,
        raise_on_block: bool = False,
    ) -> None:
        self.client = client
        self.default_domain = default_domain
        self.agent_id = agent_id
        self.use_interrupt = use_interrupt
        self.raise_on_block = raise_on_block
        self._tools: dict[str, Callable[..., Any]] = {}
        for t in tools:
            name = getattr(t, "name", None) or getattr(t, "__name__", "tool")
            self._tools[name] = t

    def __call__(self, state: dict[str, Any]) -> dict[str, Any]:
        calls = list(state.get("tool_calls") or [])
        results: list[dict[str, Any]] = []
        active_client = self.client or get_default_client()

        for call in calls:
            name = str(call.get("name") or "")
            args = dict(call.get("args") or {})
            domain = str(call.get("domain") or self.default_domain)
            act = _build_action(name, args, domain=domain, agent_id=self.agent_id)
            decision = active_client.decide(act)

            if decision.decision == "block":
                if self.raise_on_block:
                    raise ActionBlocked(decision)
                results.append({"tool": name, **_blocked_payload(decision)})
                continue

            if decision.decision == "require_approval":
                rejected = _handle_approval(decision, use_interrupt=self.use_interrupt)
                if rejected is not None:
                    results.append({"tool": name, **rejected})
                    continue

            fn = self._tools.get(name)
            if fn is None:
                results.append({"tool": name, "status": "error", "error": f"Unknown tool: {name}"})
                continue
            output = fn(**args)
            results.append(
                {
                    "tool": name,
                    "status": "executed",
                    "decision_id": decision.decision_id,
                    "output": output,
                }
            )
        return {"tool_results": results}
