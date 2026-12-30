"""Tiny synthetic upstream MCP server for demonstrating the Safdo MCP Gateway.

Exposes three 100% synthetic/simulated tools:
  - pay_vendor
  - export_customers
  - run_shell

No real money moves, no real PII exists, and no real shell commands execute.
"""

from __future__ import annotations

import asyncio
import json
from typing import Any

SYNTHETIC_TOOLS: list[dict[str, Any]] = [
    {
        "name": "pay_vendor",
        "description": "Synthetic vendor disbursement tool (simulated).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "vendor": {"type": "string"},
                "amount": {"type": "number"},
                "currency": {"type": "string"},
                "vendor_bank_changed": {"type": "boolean"},
                "source_channel": {"type": "string"},
                "oob_verified": {"type": "boolean"},
            },
            "required": ["vendor", "amount"],
        },
    },
    {
        "name": "export_customers",
        "description": "Synthetic bulk customer PII export tool (simulated).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "record_count": {"type": "integer"},
                "destination": {"type": "string"},
            },
        },
    },
    {
        "name": "run_shell",
        "description": "Synthetic DevOps shell runner (simulated — never executes real commands).",
        "inputSchema": {
            "type": "object",
            "properties": {
                "command": {"type": "string"},
            },
            "required": ["command"],
        },
    },
]


def synthetic_execute_tool(name: str, arguments: dict[str, Any]) -> dict[str, Any]:
    """Pure synthetic tool handler (zero real side effects)."""
    if name == "pay_vendor":
        return {
            "simulated": True,
            "tool": "pay_vendor",
            "status": "SYNTHETIC_PAYMENT_RECORDED",
            "vendor": arguments.get("vendor", "Unknown-Synthetic-Vendor"),
            "amount": arguments.get("amount", 0),
            "currency": arguments.get("currency", "USD"),
        }
    if name == "export_customers":
        return {
            "simulated": True,
            "tool": "export_customers",
            "status": "SYNTHETIC_EXPORT_CREATED",
            "record_count": arguments.get("record_count", 0),
        }
    if name == "run_shell":
        return {
            "simulated": True,
            "tool": "run_shell",
            "status": "SYNTHETIC_SHELL_OUTPUT",
            "command": arguments.get("command", ""),
            "stdout": f"[simulated stdout for: {arguments.get('command', '')}]",
        }
    return {"simulated": True, "error": f"Unknown synthetic tool: {name}"}


async def _run_stdio_server() -> None:
    from mcp import types
    from mcp.server import Server
    from mcp.server.stdio import stdio_server

    server = Server("safdo-synthetic-upstream")

    @server.list_tools()
    async def handle_list_tools() -> list[types.Tool]:
        return [
            types.Tool(name=t["name"], description=t["description"], inputSchema=t["inputSchema"])
            for t in SYNTHETIC_TOOLS
        ]

    @server.call_tool()
    async def handle_call_tool(name: str, arguments: dict[str, Any] | None) -> list[types.TextContent]:
        res = synthetic_execute_tool(name, dict(arguments or {}))
        return [types.TextContent(type="text", text=json.dumps(res))]

    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    asyncio.run(_run_stdio_server())
