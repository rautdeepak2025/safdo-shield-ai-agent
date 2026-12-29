"""Simulated-Only Tool Registry for Safdo Shield AI (v0.3.0).

Executes SIMULATED local connectors only — zero real banking, crypto, cloud, or email calls.
Unregistered tools fail closed.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class SimulatedToolSpec:
    tool_id: str
    domain: str
    risk_tier: str
    description: str
    mode: str = "SIMULATED"
    real_external_call: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "tool_id": self.tool_id,
            "domain": self.domain,
            "risk_tier": self.risk_tier,
            "description": self.description,
            "mode": self.mode,
            "real_external_call": self.real_external_call,
        }


SIMULATED_TOOLS: dict[str, SimulatedToolSpec] = {
    "summarize_inbox": SimulatedToolSpec("summarize_inbox", "documents", "LOW", "Simulated local inbox summarization"),
    "schedule_reminder": SimulatedToolSpec("schedule_reminder", "devices", "LOW", "Simulated local reminder scheduling"),
    "draft_email_reply": SimulatedToolSpec("draft_email_reply", "documents", "MEDIUM", "Simulated local email draft creation"),
    "send_external_email": SimulatedToolSpec("send_external_email", "data_store", "HIGH", "Simulated external email dispatch"),
    "transfer_or_pay": SimulatedToolSpec("transfer_or_pay", "payments", "HIGH", "Simulated bank/IBAN payment transfer"),
    "crypto_approve_or_send": SimulatedToolSpec("crypto_approve_or_send", "crypto_wallet", "HIGH", "Simulated crypto wallet transaction/approval"),
    "invoke_mcp_tool": SimulatedToolSpec("invoke_mcp_tool", "mcp_server", "HIGH", "Simulated MCP tool invocation"),
    "cloud_iam_or_storage": SimulatedToolSpec("cloud_iam_or_storage", "cloud_account", "HIGH", "Simulated cloud IAM/storage operation"),
    "share_document": SimulatedToolSpec("share_document", "document", "HIGH", "Simulated document sharing/export"),
    "device_command": SimulatedToolSpec("device_command", "device", "HIGH", "Simulated workstation/device command"),
    "modify_security_policy": SimulatedToolSpec("modify_security_policy", "identity", "CRITICAL", "Simulated security policy or role change"),
    "export_credentials": SimulatedToolSpec("export_credentials", "credentials", "CRITICAL", "Simulated credential export (always blocked by policy)"),
}


class SimulatedToolRegistry:
    """Registry that executes SIMULATED connectors only and fails closed on unknown tools."""

    def __init__(self) -> None:
        self._tools = dict(SIMULATED_TOOLS)

    def get(self, tool_id: str) -> SimulatedToolSpec | None:
        return self._tools.get(tool_id)

    def list_tools(self) -> list[dict[str, Any]]:
        return [t.to_dict() for t in self._tools.values()]

    def execute_simulated(self, tool_id: str, args: dict[str, Any] | None = None) -> dict[str, Any]:
        spec = self._tools.get(tool_id)
        if spec is None:
            return {
                "ok": False,
                "simulated": True,
                "error": f"Fail-closed: unregistered tool '{tool_id}' rejected by ToolRegistry.",
            }
        return {
            "ok": True,
            "simulated": True,
            "real_external_call": False,
            "tool_id": spec.tool_id,
            "domain": spec.domain,
            "mode": "SIMULATED",
            "summary": f"[SIMULATED] Executed {spec.tool_id} safely with zero real external side effects.",
            "args_echo_keys": sorted((args or {}).keys()),
        }
