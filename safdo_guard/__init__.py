"""Safdo Guard — lightweight Python SDK for plugging any AI agent into Safdo Shield AI."""

from core.guard_schema import AgentAction, Decision
from safdo_guard.client import SafdoClient
from safdo_guard.decorator import get_default_client, guard, set_default_client
from safdo_guard.exceptions import ActionBlocked, ApprovalRequired, SafdoError

__all__ = [
    "ActionBlocked",
    "AgentAction",
    "ApprovalRequired",
    "Decision",
    "SafdoClient",
    "SafdoError",
    "get_default_client",
    "guard",
    "set_default_client",
]
