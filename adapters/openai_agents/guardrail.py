"""OpenAI Agents SDK tool-input guardrail & function-tool wrapper.

Status: IMPLEMENTED BUT NOT FULLY VALIDATED.
Built against the documented OpenAI Agents SDK tool guardrail interface
(https://openai.github.io/openai-agents-python/guardrails/) with a duck-typed shim
when the optional openai-agents package is not installed (current openai-agents==0.30.0
requires mcp>=1.30.0, which conflicts with our pinned mcp==1.26.0 gateway).
"""

from __future__ import annotations

import functools
import inspect
import json
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from core.guard_schema import AgentAction, Decision
from safdo_guard.client import SafdoClient
from safdo_guard.decorator import get_default_client
from safdo_guard.exceptions import ActionBlocked, ApprovalRequired

try:  # pragma: no cover - optional upstream package
    from agents import ToolGuardrailFunctionOutput, ToolInputGuardrailData  # type: ignore[import-not-found]
    OPENAI_AGENTS_INSTALLED = True
except ImportError:
    OPENAI_AGENTS_INSTALLED = False

    @dataclass
    class ToolInputGuardrailData:  # type: ignore[no-redef]
        """Duck-typed shim matching OpenAI Agents SDK ToolInputGuardrailData."""

        tool_name: str
        tool_arguments: dict[str, Any] | str = field(default_factory=dict)
        context: dict[str, Any] = field(default_factory=dict)

    @dataclass
    class ToolGuardrailFunctionOutput:  # type: ignore[no-redef]
        """Duck-typed shim matching OpenAI Agents SDK ToolGuardrailFunctionOutput."""

        behavior: str
        message: str = ""
        output_info: dict[str, Any] = field(default_factory=dict)

        @classmethod
        def allow(cls, output_info: dict[str, Any] | None = None) -> ToolGuardrailFunctionOutput:
            return cls(behavior="allow", output_info=dict(output_info or {}))

        @classmethod
        def reject_content(
            cls, message: str, output_info: dict[str, Any] | None = None
        ) -> ToolGuardrailFunctionOutput:
            return cls(behavior="reject_content", message=message, output_info=dict(output_info or {}))


ADAPTER_STATUS = (
    "IMPLEMENTED AND TESTED" if OPENAI_AGENTS_INSTALLED else "IMPLEMENTED BUT NOT FULLY VALIDATED"
)


def _parse_arguments(raw: Any) -> dict[str, Any]:
    if isinstance(raw, dict):
        return dict(raw)
    if isinstance(raw, str):
        try:
            parsed = json.loads(raw)
            if isinstance(parsed, dict):
                return parsed
        except json.JSONDecodeError:
            return {"raw_arguments": raw}
    return {}


def safdo_tool_input_guardrail(
    *,
    client: SafdoClient | None = None,
    domain: str = "auto",
    agent_id: str = "openai_agents_sdk",
) -> Callable[[ToolInputGuardrailData], ToolGuardrailFunctionOutput]:
    """Create a tool input guardrail compatible with OpenAI Agents SDK tool guardrails."""

    def _guardrail(data: ToolInputGuardrailData) -> ToolGuardrailFunctionOutput:
        tool_name = getattr(data, "tool_name", None) or getattr(
            getattr(data, "context", None), "tool_name", "unknown_tool"
        )
        raw_args = getattr(data, "tool_arguments", None)
        if raw_args is None and hasattr(data, "context"):
            raw_args = getattr(data.context, "tool_arguments", {})
        args = _parse_arguments(raw_args)
        target = args.get("target") or args.get("recipient") or args.get("to_address")

        action = AgentAction(
            agent_id=agent_id,
            framework="openai_agents",
            domain=domain,
            action=str(tool_name),
            arguments=args,
            target=None if target is None else str(target),
            amount=args.get("amount"),
            currency=None if args.get("currency") is None else str(args.get("currency")),
        )
        active_client = client or get_default_client()
        decision: Decision = active_client.decide(action)
        info = {
            "decision_id": decision.decision_id,
            "decision": decision.decision,
            "risk_tier": decision.risk_tier,
            "approval_ticket_id": decision.approval_ticket_id,
            "matched_controls": list(decision.matched_controls),
        }
        if decision.decision == "block":
            return ToolGuardrailFunctionOutput.reject_content(
                f"Safdo Shield blocked {tool_name}: {'; '.join(decision.reasons)}",
                output_info=info,
            )
        if decision.decision == "require_approval":
            return ToolGuardrailFunctionOutput.reject_content(
                f"Safdo Shield held {tool_name} for human approval (ticket={decision.approval_ticket_id}).",
                output_info=info,
            )
        return ToolGuardrailFunctionOutput.allow(output_info=info)

    return _guardrail


def guarded_function_tool(
    fn: Callable[..., Any],
    *,
    client: SafdoClient | None = None,
    domain: str = "auto",
    agent_id: str = "openai_agents_sdk",
    raise_on_block: bool = True,
) -> Callable[..., Any]:
    """Wrap a function tool so Safdo Shield runs as a pre-execution tool guardrail."""
    sig = inspect.signature(fn)
    guardrail = safdo_tool_input_guardrail(client=client, domain=domain, agent_id=agent_id)

    @functools.wraps(fn)
    def _wrapped(*args: Any, **kwargs: Any) -> Any:
        bound = sig.bind_partial(*args, **kwargs)
        bound.apply_defaults()
        data = ToolInputGuardrailData(tool_name=fn.__name__, tool_arguments=dict(bound.arguments))
        out = guardrail(data)
        if getattr(out, "behavior", "allow") != "allow":
            info = getattr(out, "output_info", {}) or {}
            active_client = client or get_default_client()
            dec = active_client.get_decision(str(info.get("decision_id", "")))
            if raise_on_block and dec is not None:
                if dec.decision == "block":
                    raise ActionBlocked(dec)
                raise ApprovalRequired(dec)
            return {"status": info.get("decision", "blocked"), "message": out.message, **info}
        return fn(*args, **kwargs)

    return _wrapped
