"""Generic guarded_call helper for any Python agent or tool runtime.

Status: IMPLEMENTED AND TESTED (synthetic data only; no API keys required).
"""

from __future__ import annotations

from collections.abc import Awaitable, Callable
from typing import Any, TypeVar

from core.guard_schema import AgentAction, Decision
from safdo_guard.client import SafdoClient
from safdo_guard.decorator import get_default_client
from safdo_guard.exceptions import ActionBlocked, ApprovalRequired

ADAPTER_STATUS = "IMPLEMENTED AND TESTED"

T = TypeVar("T")


def _coerce_action(action: AgentAction | dict[str, Any], fn: Callable[..., Any]) -> AgentAction:
    if isinstance(action, AgentAction):
        return action
    payload = dict(action)
    payload.setdefault("action", getattr(fn, "__name__", "tool_call"))
    payload.setdefault("agent_id", "generic_python_agent")
    payload.setdefault("framework", "generic")
    return AgentAction(**payload)


def guarded_call(
    fn: Callable[..., T],
    action: AgentAction | dict[str, Any],
    *args: Any,
    client: SafdoClient | None = None,
    raise_on_block: bool = True,
    raise_on_approval: bool = True,
    **kwargs: Any,
) -> tuple[Decision, T | None]:
    """Evaluate action through Safdo Shield before calling fn(*args, **kwargs)."""
    agent_action = _coerce_action(action, fn)
    active_client = client or get_default_client()
    decision = active_client.decide(agent_action)
    if decision.decision == "block":
        if raise_on_block:
            raise ActionBlocked(decision)
        return decision, None
    if decision.decision == "require_approval":
        if raise_on_approval:
            raise ApprovalRequired(decision)
        return decision, None
    return decision, fn(*args, **kwargs)


async def guarded_call_async(
    fn: Callable[..., Awaitable[T]],
    action: AgentAction | dict[str, Any],
    *args: Any,
    client: SafdoClient | None = None,
    raise_on_block: bool = True,
    raise_on_approval: bool = True,
    **kwargs: Any,
) -> tuple[Decision, T | None]:
    """Async variant of guarded_call for async Python tool functions."""
    agent_action = _coerce_action(action, fn)
    active_client = client or get_default_client()
    decision = active_client.decide(agent_action)
    if decision.decision == "block":
        if raise_on_block:
            raise ActionBlocked(decision)
        return decision, None
    if decision.decision == "require_approval":
        if raise_on_approval:
            raise ApprovalRequired(decision)
        return decision, None
    return decision, await fn(*args, **kwargs)
