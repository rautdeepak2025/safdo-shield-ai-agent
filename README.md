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

## Documentation & Submission Pack (`v1.1.0`)

- **Pitch Deck (15 Slides):** [pitch_deck.html](pitch_deck.html) (and [docs/deck/Safdo_Shield_AI_Pitch_Deck.pdf](docs/deck/Safdo_Shield_AI_Pitch_Deck.pdf) / `.pptx`)
- **Session 1 Canvas (1-Page PDF):** [docs/Safdo_Shield_AI_Session1_Canvas_Page.pdf](docs/Safdo_Shield_AI_Session1_Canvas_Page.pdf)
- **Technical Dossier & 13-Point Agent Card:** [docs/Safdo_Shield_AI_Technical_Documentation_and_Canvas.pdf](docs/Safdo_Shield_AI_Technical_Documentation_and_Canvas.pdf) & [docs/BUSINESS_CANVAS_AND_AGENT_CARD.md](docs/BUSINESS_CANVAS_AND_AGENT_CARD.md)
- Start with [docs/README_overview.md](docs/README_overview.md). Architecture, security model, guardians, demo scenarios, testing and roadmap are all in [docs/](docs/), and [CHANGELOG.md](CHANGELOG.md) lists each version.

## How it was built

Built by Deepak Raut with help from AI coding tools; all security decisions are deterministic and every change is tested.

## Global Multi-Agent Guardian — Phase 2 (Any Framework, 9 Domain Packs, Real-Incident Replays)

**Positioning:** *The trust layer for every AI agent. One guardian core, many domain packs, any agent framework.*

- **9 Pluggable Domain Packs (`IMPLEMENTED AND TESTED`):** `payments_banking`, `enterprise_procurement_bec`, `hr_recruitment`, `devops_software`, `customer_support`, `crypto_digital_assets` (one pack among 9, now including signer UI payload-hash mismatch detection), `healthcare_records_billing`, `telecom_sim_otp`, and `ai_agent_risks` (MCP tool poisoning, shadowed tool names, A2A impersonation, runaway spend/loops).
- **Framework Adapters (`adapters/`):**
  - `adapters/mcp_gateway/` — `IMPLEMENTED AND TESTED` (`mcp==1.26.0`)
  - `adapters/langgraph/` — `IMPLEMENTED AND TESTED` (`langgraph==1.3.6` with `GuardedToolNode`, `guard_tools()`, and native `interrupt()`)
  - `adapters/generic/` — `IMPLEMENTED AND TESTED` (`guarded_call()` / `guarded_call_async()`)
  - `adapters/openai_agents/` — `IMPLEMENTED BUT NOT FULLY VALIDATED` (documented tool-input guardrail shim)
  - `adapters/crewai/` — `IMPLEMENTED BUT NOT FULLY VALIDATED` (documented `before_tool_call` execution hook shim)
  - Planned extension points documented in the UI Integrations matrix: AutoGen / Microsoft Agent Framework, Semantic Kernel, Google ADK, LlamaIndex Workflows, AWS Bedrock Agents (`PLANNED`).
- **10 Cross-Domain Real-Incident Replays (`SIMULATED`):** Synthetic replays modeled on sourced incidents (Arup deepfake CFO, BEC vendor bank change, Bybit signer UI mismatch, address poisoning, CoinDCX/IT-worker fake job malware, SIM swap, Change Healthcare bulk PHI export, CrowdStrike faulty update resilience [not an attack], untrusted DevOps package install, MCP tool poisoning) — 10/10 passing through `GuardEngine`.
- **14-View Control Centre UI & Static Judge Demo:** Adds **Domain Packs (9)** view, **Integrations** matrix + live `POST /api/v1/guard/decide` playground, and **Real-Incident Replays** section with per-incident source links. Judge and Auditor roles remain strictly read-only.


## Plug into any agent framework (v1.1.0)

Safdo Shield AI is the **trust layer for every AI agent** — *one guardian core, many domain packs, any agent framework.* **Crypto is one of 9 pluggable domain packs** (Payments & Banking, Enterprise Procurement & BEC, HR & Recruitment, DevOps & Software Agents, Customer Support, Crypto & Digital Assets, Healthcare Records & Billing, Telecom SIM/OTP, and AI Agent Risks).

| Capability | Module / Endpoint | Status |
|---|---|---|
| Universal Guard REST API | `POST /api/v1/guard/decide`, `GET /api/v1/guard/packs`, `/integrations` | `IMPLEMENTED AND TESTED` |
| 9 Pluggable Domain Packs | `core/domain_packs/` | `IMPLEMENTED AND TESTED` |
| Python SDK (`safdo_guard/`) | `SafdoClient`, `@guard` decorator | `IMPLEMENTED AND TESTED` |
| MCP Gateway & LangGraph Adapters | `adapters/mcp_gateway/`, `adapters/langgraph/` (`interrupt()`) | `IMPLEMENTED AND TESTED` |
| Generic Adapter | `adapters/generic/` | `IMPLEMENTED AND TESTED` |
| OpenAI Agents SDK & CrewAI Adapters | `adapters/openai_agents/`, `adapters/crewai/` | `IMPLEMENTED BUT NOT FULLY VALIDATED` |
| 10 Cross-Domain Real-Incident Replays | `core/real_incident_replays.py`, `/api/v1/replays/*` | `SIMULATED` |
| **Safdo Guide Assistant** (4 modes: Customer, Staff, SOC, Developer) | `core/safdo_guide.py`, `POST /api/v1/guide/ask`, `GET /api/v1/guide/explain/{id}`, floating UI drawer | `IMPLEMENTED AND TESTED` (optional Ollama rewrite off in demo) |
| **Crypto Token Authenticity Checker & Allowance Scanner** | `core/crypto_checks.py`, `/api/v1/crypto/*`, Domain Packs UI | `SIMULATED` (synthetic data only) |
| Production Hardening (CSP, security headers, 256 KB body limit, rate limiting) | `app.py`, `/api/health` (`v1.1.0`) | `IMPLEMENTED AND TESTED` |
