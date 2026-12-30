"""CrewAI execution-hook adapter for Safdo Shield AI."""

from adapters.crewai.hooks import (
    ADAPTER_STATUS,
    HookAborted,
    ToolCallHookContext,
    register_safdo_crewai_hook,
    safdo_before_tool_hook,
)

__all__ = [
    "ADAPTER_STATUS",
    "HookAborted",
    "ToolCallHookContext",
    "register_safdo_crewai_hook",
    "safdo_before_tool_hook",
]
