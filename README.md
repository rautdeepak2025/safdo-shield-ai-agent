# Safdo Shield AI

**Agentic Security & Trust Guardian.** *The intelligence to act. The authority to protect.*

AI agents are starting to act for us: they read email, open documents, call tools through MCP, prepare payments and sign transactions. Safdo Shield AI sits between those agents and everything they can touch, including payments and IBAN transfers, crypto wallets, credentials and secrets, MCP tool calls, personal data, documents, devices, cloud accounts, and identity and permissions.

## How it works

- Every proposed action is checked by a guardian plugin for its asset type.
- Decisions are made by deterministic policy. The language model is never the final security authority.
- High-risk actions need human approval that is bound to the exact action, recipient and amount.
- Critical actions also need owner strong authentication (a PIN in this demo).
- Everything is recorded in a hash-chained audit log with signed checkpoints.
- An emergency kill switch can stop every agent at once.
- It runs local-first with a local Ollama model.

## Live demos

- **Judge demo (static, GitHub Pages):** https://rautdeepak2025.github.io/safdo-shield-ai-agent/
- **Live app (Render free instance):** https://safdo-shield-ai.onrender.com

The live app runs the full control centre with synthetic data only. Click any role card on the login screen to sign in with one click. The free instance may take about a minute to wake on the first visit.

## Run it locally

```bash
python3.11 -m venv .venv && .venv/bin/pip install -r requirements.txt
DEMO_MODE=1 .venv/bin/uvicorn app:app --host 127.0.0.1 --port 8793
```

Then open http://127.0.0.1:8793. Demo mode uses synthetic data only. External systems such as banks, wallets and MCP servers are simulated and labelled as such.

## Plug into any agent framework

Safdo Shield AI works as a framework-agnostic trust layer for any multi-agent system, with **crypto as just one of six pluggable domain packs** (Payments & Banking, Enterprise Procurement & BEC, HR & Recruitment, DevOps & Software Agents, Customer Support Agents, and Crypto & Digital Assets).

- **Universal Guard REST API** (\`POST /api/v1/guard/decide\`, \`GET /api/v1/guard/decision/{id}\`, \`GET /api/v1/guard/packs\`) — \`IMPLEMENTED AND TESTED\` (see [docs/INTEGRATION_API.md](docs/INTEGRATION_API.md))
- **6 Pluggable Domain Packs** (\`core/domain_packs/\`) — \`IMPLEMENTED AND TESTED\`
- **Python SDK (\`safdo_guard/\`)** with \`SafdoClient\` (REST + in-process) and \`@guard\` decorator — \`IMPLEMENTED AND TESTED\` (see [safdo_guard/README.md](safdo_guard/README.md))
- **MCP Gateway Adapter (\`adapters/mcp_gateway/\`)** — decision layer & synthetic upstream \`IMPLEMENTED AND TESTED\`; live third-party MCP client proxy interop \`IMPLEMENTED BUT NOT FULLY VALIDATED\`
- **Framework-specific adapters** (LangGraph, CrewAI, AutoGen, OpenAI Agents SDK) — \`PLANNED\` (Phase 2; use \`safdo_guard\` or the REST API today)

Run the offline multi-agent demo (no external LLM required):

\`\`\`bash
.venv/bin/python -m examples.multi_agent_demo
\`\`\`

## Documentation

Start with [docs/README_overview.md](docs/README_overview.md). Architecture, security model, guardians, demo scenarios, testing and roadmap are all in [docs/](docs/), and [CHANGELOG.md](CHANGELOG.md) lists each version.

## How it was built

Built by Deepak Raut with help from AI coding tools; all security decisions are deterministic and every change is tested.
