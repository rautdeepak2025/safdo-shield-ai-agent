# Safdo Shield AI — MCP Gateway Adapter

- **Decision layer (\`McpGuardBridge\`) & synthetic upstream:** \`IMPLEMENTED AND TESTED\`
- **Live third-party MCP client proxy interop:** \`IMPLEMENTED BUT NOT FULLY VALIDATED\`

## How It Works

\`MCP Client -> Safdo MCP Gateway (tools/call -> GuardEngine) -> Upstream MCP Server\`

Every \`tools/call\` request is mapped to a universal \`AgentAction(framework="mcp", ...)\` and evaluated by Safdo Shield before reaching the upstream MCP server:
- \`allow\` -> forwarded to upstream MCP server
- \`require_approval\` -> held; returns single-use \`approval_ticket_id\`
- \`block\` -> refused immediately; upstream tool is never called

## Quickstart (with Synthetic Upstream Server)

\`\`\`bash
pip install -r requirements-adapters.txt
python -m adapters.mcp_gateway.gateway --in-process -- python -m adapters.mcp_gateway.synthetic_upstream_server
\`\`\`
