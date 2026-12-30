"""@guard decorator for protecting any Python agent tool function."""

from __future__ import annotations

import functools
import inspect
from collections.abc import Callable
from typing import Any, Literal, TypeVar

from core.guard_schema import AgentAction
from safdo_guard.client import SafdoClient
from safdo_guard.exceptions import ActionBlocked, ApprovalRequired

F = TypeVar("F", bound=Callable[..., Any])

_DEFAULT_CLIENT: SafdoClient | None = None


def set_default_client(client: SafdoClient | None) -> None:
    """Configure the module-level default SafdoClient used by @guard when client= is omitted."""
    global _DEFAULT_CLIENT
    _DEFAULT_CLIENT = client


def get_default_client() -> SafdoClient:
    global _DEFAULT_CLIENT
    if _DEFAULT_CLIENT is None:
        _DEFAULT_CLIENT = SafdoClient(in_process=True)
    return _DEFAULT_CLIENT


def guard(
    *,
    domain: str = "auto",
    action: str | None = None,
    client: SafdoClient | None = None,
    agent_id: str = "python_sdk_agent",
    framework: str = "custom",
    data_classification: Literal["PUBLIC", "INTERNAL", "CONFIDENTIAL", "PII", "RESTRICTED"] = "INTERNAL",
    target_arg: str | None = None,
    amount_arg: str | None = None,
    currency_arg: str | None = None,
    session_context: dict[str, Any] | None = None,
) -> Callable[[F], F]:
    """Decorator that enforces Safdo Shield policy before executing a Python tool function.

    - On 'block' -> raises ActionBlocked(decision)
    - On 'require_approval' -> raises ApprovalRequired(decision) with decision.approval_ticket_id
    - On 'allow' -> executes the wrapped function normally
    """

    def _decorator(fn: F) -> F:
        sig = inspect.signature(fn)
        action_name = action or fn.__name__

        @functools.wraps(fn)
        def _wrapper(*args: Any, **kwargs: Any) -> Any:
            bound = sig.bind_partial(*args, **kwargs)
            bound.apply_defaults()
            all_args = dict(bound.arguments)

            # Extract common structured fields without mutating user kwargs
            target_val = all_args.get(target_arg) if target_arg else (
                all_args.get("target")
                or all_args.get("recipient")
                or all_args.get("vendor")
                or all_args.get("to_address")
                or all_args.get("payee")
            )
            amount_val = all_args.get(amount_arg) if amount_arg else all_args.get("amount")
            currency_val = all_args.get(currency_arg) if currency_arg else all_args.get("currency")

            agent_action = AgentAction(
                agent_id=agent_id,
                framework=framework,
                domain=domain,
                action=action_name,
                arguments=all_args,
                target=None if target_val is None else str(target_val),
                amount=amount_val,
                currency=None if currency_val is None else str(currency_val),
                data_classification=data_classification,
                session_context=dict(session_context or {}),
            )

            active_client = client or get_default_client()
            decision = active_client.decide(agent_action)
            if decision.decision == "block":
                raise ActionBlocked(decision)
            if decision.decision == "require_approval":
                raise ApprovalRequired(decision)
            return fn(*args, **kwargs)

        return _wrapper  # type: ignore[return-value]

    return _decorator
