"""CrewAI before_tool_call execution-hook shim for Safdo Shield AI.

Status: IMPLEMENTED BUT NOT FULLY VALIDATED.
Matches CrewAI's documented execution-hook interface
(https://docs.crewai.com/en/learn/execution-hooks): returning False or raising
HookAborted cancels tool execution before it runs.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from core.guard_schema import AgentAction, Decision
from safdo_guard.client import SafdoClient
from safdo_guard.decorator import get_default_client

ADAPTER_STATUS = "IMPLEMENTED BUT NOT FULLY VALIDATED"


class HookAborted(RuntimeError):
    """Raised when a CrewAI before_tool_call hook aborts a tool invocation."""

    def __init__(self, decision: Decision) -> None:
        self.decision = decision
        super().__init__(
            f"CrewAI tool call aborted by Safdo Shield ({decision.decision}): {'; '.join(decision.reasons)}"
        )


@dataclass
class ToolCallHookContext:
    """Duck-typed shim matching CrewAI ToolCallHookContext."""

    tool_name: str
    tool_input: dict[str, Any] = field(default_factory=dict)
    agent: Any = None
    task: Any = None
    safdo_decision: Decision | None = None


def safdo_before_tool_hook(
    *,
    client: SafdoClient | None = None,
    domain: str = "auto",
    agent_id: str = "crewai_agent",
    raise_on_block: bool = False,
) -> Callable[[ToolCallHookContext], bool | None]:
    """Return a CrewAI before_tool_call hook backed by Safdo Shield."""

    def _before_tool_call(context: ToolCallHookContext) -> bool | None:
        args = dict(getattr(context, "tool_input", None) or {})
        target = args.get("target") or args.get("recipient") or args.get("vendor")
        role_name = getattr(getattr(context, "agent", None), "role", None) or agent_id
        action = AgentAction(
            agent_id=str(role_name),
            framework="crewai",
            domain=domain,
            action=str(context.tool_name),
            arguments=args,
            target=None if target is None else str(target),
            amount=args.get("amount"),
            currency=None if args.get("currency") is None else str(args.get("currency")),
        )
        active_client = client or get_default_client()
        decision = active_client.decide(action)
        context.safdo_decision = decision
        if decision.decision in {"block", "require_approval"}:
            if raise_on_block:
                raise HookAborted(decision)
            return False
        return None

    return _before_tool_call


def register_safdo_crewai_hook(
    *,
    client: SafdoClient | None = None,
    domain: str = "auto",
    agent_id: str = "crewai_agent",
    raise_on_block: bool = False,
    hook_registry: list[Callable[[ToolCallHookContext], bool | None]] | None = None,
) -> Callable[[ToolCallHookContext], bool | None]:
    """Register the Safdo before_tool_call hook with CrewAI if installed, or with hook_registry."""
    hook = safdo_before_tool_hook(
        client=client,
        domain=domain,
        agent_id=agent_id,
        raise_on_block=raise_on_block,
    )
    if hook_registry is not None:
        hook_registry.append(hook)
        return hook
    try:  # pragma: no cover - optional upstream package
        from crewai.hooks import register_before_tool_call_hook  # type: ignore[import-not-found]
        register_before_tool_call_hook(hook)
    except ImportError:
        pass
    return hook
