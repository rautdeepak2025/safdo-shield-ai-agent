"""Safdo Shield MCP Gateway Proxy Server (official MCP Python SDK).

Sits between any MCP client and an upstream MCP stdio server, intercepting every
tools/call request via McpGuardBridge before forwarding allowed calls upstream.

Status:
  - Decision layer & unit tests: IMPLEMENTED AND TESTED
  - Live third-party MCP client proxy interop: IMPLEMENTED BUT NOT FULLY VALIDATED
"""

from __future__ import annotations

import argparse
import asyncio
import json
import sys
from typing import Any

from adapters.mcp_gateway.policy_bridge import McpGuardBridge
from safdo_guard import SafdoClient


async def run_mcp_gateway(
    *,
    upstream_cmd: list[str],
    client: SafdoClient,
    agent_id: str = "mcp_gateway_agent",
) -> None:
    """Start the MCP stdio proxy server connected to an upstream MCP stdio server."""
    from mcp import ClientSession, StdioServerParameters, types
    from mcp.client.stdio import stdio_client
    from mcp.server import Server
    from mcp.server.stdio import stdio_server

    bridge = McpGuardBridge(client=client, agent_id=agent_id)
    params = StdioServerParameters(command=upstream_cmd[0], args=upstream_cmd[1:])

    async with stdio_client(params) as (up_read, up_write), ClientSession(up_read, up_write) as upstream:
        await upstream.initialize()
        proxy = Server("safdo-shield-mcp-gateway")

        @proxy.list_tools()
        async def _list_tools() -> list[types.Tool]:
            listed = await upstream.list_tools()
            return list(listed.tools)

        @proxy.call_tool()
        async def _call_tool(name: str, arguments: dict[str, Any] | None) -> list[types.TextContent]:
            async def _forward(tool_name: str, args: dict[str, Any]) -> Any:
                res = await upstream.call_tool(tool_name, args)
                return [getattr(c, "text", str(c)) for c in res.content]

            outcome = await bridge.evaluate_and_forward_async(name, arguments, _forward)
            return [types.TextContent(type="text", text=json.dumps(outcome.to_mcp_payload()))]

        async with stdio_server() as (read_stream, write_stream):
            await proxy.run(read_stream, write_stream, proxy.create_initialization_options())


def main() -> None:
    parser = argparse.ArgumentParser(description="Safdo Shield AI MCP Gateway Proxy")
    parser.add_argument("--base-url", default="http://127.0.0.1:8791", help="Safdo Shield REST API URL")
    parser.add_argument("--in-process", action="store_true", help="Evaluate decisions in-process without REST")
    parser.add_argument("--db-path", default="safdo_mcp_gateway.db", help="SQLite DB path for in-process mode")
    parser.add_argument("--agent-id", default="mcp_gateway_agent", help="Agent ID recorded in audit ledger")
    parser.add_argument(
        "upstream",
        nargs=argparse.REMAINDER,
        help="Upstream MCP server command (defaults to synthetic_upstream_server.py)",
    )
    args = parser.parse_args()

    upstream_cmd = [a for a in args.upstream if a != "--"]
    if not upstream_cmd:
        upstream_cmd = [sys.executable, "-m", "adapters.mcp_gateway.synthetic_upstream_server"]

    client = (
        SafdoClient(in_process=True, db_path=args.db_path)
        if args.in_process
        else SafdoClient(base_url=args.base_url)
    )
    asyncio.run(run_mcp_gateway(upstream_cmd=upstream_cmd, client=client, agent_id=args.agent_id))


if __name__ == "__main__":
    main()
