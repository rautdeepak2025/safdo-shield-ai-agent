## [1.1.0] - 2026-12-30 (Global Agent Guardian — Phases 1–3, Production-Ready)

### Added (Phase 3)
- **Safdo Guide Assistant (`IMPLEMENTED AND TESTED`):** Grounded, read-only advisory assistant (`core/safdo_guide.py`) with deterministic local BM25 retrieval over repo markdown docs, domain packs, and security profiles. Supports 4 modes (`customer`, `staff`, `soc`, `developer`), cites exact doc sections, explains recorded decisions & approval tickets (`POST /api/v1/guide/ask`, `GET /api/v1/guide/explain/{decision_id}`), refuses prompt-injection/bypass attempts via `PromptInjectionDetector`, redacts secrets, caps answer length, and keeps optional local Ollama rewrite OFF by default and disabled in `DEMO_MODE`. Added floating **Ask Safdo Guide** drawer reachable from every view and **Explain this decision** links on Approvals, Domain Packs, and Integrations playground (read-only safe for Judge and Auditor).
- **Crypto Pack Depth (`SIMULATED`):** Added `core/crypto_checks.py` and `/api/v1/crypto/{registry,token-check,allowances,allowances/propose-revoke}` plus interactive **Crypto Safety Tools** in the Domain Packs view:
  - **Token Authenticity Checker:** checks synthetic tokens against a verified-token registry for lookalike symbol/name contract impersonation, unverified source, upgradeable proxy owner risk, honeypot sell restrictions, and low/unlocked liquidity.
  - **Wallet Allowance Scanner:** inspects synthetic ERC-20 approvals, flags unlimited, stale (>90d), or risky-spender allowances, and routes revoke proposals through `GuardEngine` so every revoke requires single-use human approval.
- **Production Hardening (`IMPLEMENTED AND TESTED`):**
  - Security headers middleware on all responses: `Content-Security-Policy` (with `frame-ancestors 'none'`), `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, `Permissions-Policy`.
  - Request body size limit (`SAFDO_MAX_REQUEST_BYTES`, default 256 KB, returns HTTP 413).
  - Public endpoint rate limiting on `/api/v1/guard/decide`, `/api/v1/guide/*`, and `/api/v1/crypto/*` (`SAFDO_RATE_LIMIT_PER_MIN`, returns HTTP 429).
  - Bumped `PLATFORM_VERSION` to `1.1.0` (reported by `/api/health`).
  - Zero `ruff` errors, zero Medium/High `bandit` findings, zero privacy/secret leaks, and verified clean Python 3.11 venv install of `requirements.txt`.
- **Tests:** Added `tests/test_safdo_guide.py`, `tests/test_crypto_depth.py`, `tests/test_production_hardening.py` (118 unit tests passing) and `tests_e2e/test_phase3_guide_and_crypto_e2e.py` (Chromium & WebKit at 1440 and 390 + scroll stability).

## [Unreleased — feature/global-guardian Phase 2] - 2026-12-30

### Added
- **3 new domain packs (9 total, all `IMPLEMENTED AND TESTED`):** `healthcare_records_billing`, `telecom_sim_otp`, and `ai_agent_risks`, plus Bybit-style signer UI payload-hash mismatch detection in `crypto_digital_assets`.
- **4 new framework adapters (`adapters/`):** `langgraph` (`IMPLEMENTED AND TESTED` against `langgraph==1.3.6` with `interrupt()`), `generic` (`IMPLEMENTED AND TESTED`), `openai_agents` (`IMPLEMENTED BUT NOT FULLY VALIDATED`), and `crewai` (`IMPLEMENTED BUT NOT FULLY VALIDATED`), each with a 15-line README example. Pinned `langgraph==1.3.6` in `requirements-adapters.txt` only.
- **10 cross-domain real-incident replays (`SIMULATED`):** `core/real_incident_replays.py` and `/api/v1/replays`, `/api/v1/replays/run`, `/api/v1/replays/run-all` endpoints (10/10 deterministic pass through `GuardEngine`).
- **Framework integrations catalog API:** `GET /api/v1/guard/integrations` (`core/integrations_catalog.py`).
- **14-view Control Centre UI & Static Judge Demo (`docs/index.html`):** Added **Domain Packs (9)** view, **Integrations** matrix + live Decide playground, **Real-Incident Replays** section with source links, and Overview positioning line. Judge and Auditor roles remain strictly read-only.
- **Tests:** Added Phase 2 unit tests (`tests/test_global_guardian_phase2.py`, 105 total unit tests passing) and Phase 2 Playwright E2E tests (`tests_e2e/test_phase2_views_e2e.py`, Chromium & WebKit at 390/820/1440 widths).

# Changelog — Safdo Shield AI

All notable changes to **Safdo Shield AI** (*Agentic Security & Trust Guardian*) are documented in this file.
Every capability is labeled honestly as `IMPLEMENTED AND TESTED`, `IMPLEMENTED BUT NOT FULLY VALIDATED`, `SIMULATED`, or `PLANNED`.

## [Unreleased] — Phase 1 Global Agent Guardian [AI-assisted]
### Added
- **Universal Action Schema & Guard Decision API** (\`core/guard_schema.py\`, \`core/guard_engine.py\`, \`app.py\`, \`docs/INTEGRATION_API.md\`): Framework-neutral \`AgentAction\` and \`Decision\` models with \`POST /api/v1/guard/decide\`, \`GET /api/v1/guard/decision/{id}\`, \`GET /api/v1/guard/packs\`, and \`POST /api/v1/guard/approve\`, backed by the existing PDP, Approval Engine, Kill Switch, and SHA-256 Audit Chain (\`IMPLEMENTED AND TESTED\`).
- **6 Pluggable Domain Packs** (\`core/domain_packs/\`): Payments & Banking, Enterprise Procurement & BEC, HR & Recruitment, DevOps & Software Agents, Customer Support Agents, and Crypto & Digital Assets — including address-poisoning lookalike detection and unlimited ERC-20 approval blocks (\`IMPLEMENTED AND TESTED\`, synthetic data only).
- **Lightweight Python SDK** (\`safdo_guard/\`): \`SafdoClient\` (REST and in-process), \`@guard\` tool decorator, \`ApprovalRequired\` / \`ActionBlocked\` exceptions, and 10-line quickstarts (\`IMPLEMENTED AND TESTED\`).
- **MCP Gateway Adapter** (\`adapters/mcp_gateway/\`, \`requirements-adapters.txt\`): \`McpGuardBridge\` decision layer, official \`mcp==1.26.0\` stdio proxy server, and synthetic upstream MCP server (\`pay_vendor\`, \`export_customers\`, \`run_shell\`) (decision layer & synthetic upstream \`IMPLEMENTED AND TESTED\`; live third-party MCP client proxy interop \`IMPLEMENTED BUT NOT FULLY VALIDATED\`).
- **Offline Multi-Agent Cross-Domain Demo** (\`examples/multi_agent_demo.py\`): Scripted Procurement, Support, DevOps, and Treasury/Crypto agents demonstrating block, human approval, and mutated-payload invalidation with valid SHA-256 audit chain (\`IMPLEMENTED AND TESTED\`, connectors \`SIMULATED\`).

## [v1.0.0] — 2026-12-29 — Submission Candidate [AI-assisted]
### Integrated
- **Complete Competition Documentation & Pitch Pack** (\`docs/\`, \`docs/diagrams/\`, \`docs/deck/\`): Integrated 16 competition docs, 8 Mermaid/SVG/PNG architecture diagrams, demo script, 10-scenario matrix, submission checklist, and rebuilt 14-slide PowerPoint pitch deck (\`IMPLEMENTED AND TESTED\`).
- **Real Measured Validation Metrics Filled**: Populated test counts (29/29 passing), red-team paraphrase injection block rate (44/45 = 97.8%, 0/12 benign FP), 10/10 synthetic scenarios, latency, and static security scan results directly from live local runs; left market/pricing/video/URL placeholders intentionally untouched for founder completion.
- **Founder Profile & Achievements**: Added verified 15+ years banking/DevOps/security background, 2025 Polkadot & Meta Horizon hackathon projects, and clearly labeled founder-stated Taj Vivanta (IHCL) brand ambassador recognition with evidence-readiness checklist note.

## [v0.5.0] — 2026-12-29 — Judge Demo (Recorded Replay) & Rebrand [AI-assisted]
### Added / Changed
- **Zero-Install Static Judge Demo** (\`docs/index.html\`, \`docs/recorded_demo_replay.json\`): Client-side interactive replay of all 10 scenarios generated directly from real local Safdo Shield AI engine outputs, clearly labeled as a recorded replay (\`IMPLEMENTED AND TESTED\`, connectors \`SIMULATED\`).
- **Centralized Rebrand to Safdo Shield AI** (\`core/branding.py\`, \`docs/pitch_deck.html\`, \`pitch_deck.html\`): Unified public branding to **Safdo Shield AI — Agentic Security & Trust Guardian** (*"The intelligence to act. The authority to protect."*) (\`IMPLEMENTED AND TESTED\`).
- **Honest Deck Claims Fix**: Removed legacy \`20/20\` and missing video promises; replaced with real measured 44/45 (97.8%) red-team benchmark with 0/12 benign false positives (\`IMPLEMENTED AND TESTED\`).

## [v0.4.0] — 2026-12-29 — Control Centre UI, 10 Scenarios & Free Host-Ready Pack [AI-assisted]
### Added
- **12-View Control Centre Web UI** (\`core/ui_template.py\`, \`app.py\`): Overview, Live Agent Activity, Risk Queue, Approvals, Asset Registry, Guardians, Policies, Audit Ledger & Checkpoints, Incidents, Red-Team Results, Kill Switch, and Settings (\`IMPLEMENTED AND TESTED\`).
- **10 Runnable Synthetic Demo Scenarios & Scripted Runner** (\`core/demo_scenarios.py\`, \`scripts/run_demo_scenarios.py\`): End-to-end synthetic scenarios covering injected invoice, credential exfiltration, malicious MCP, post-approval IBAN swap, crypto drainer, cloud key leak, CEO impersonation payment, confidential document leak, unknown device, and privilege escalation (\`IMPLEMENTED AND TESTED\`, connectors \`SIMULATED\`).
- **DEMO_MODE & Free Host-Ready Pack** (\`Dockerfile\`, \`.dockerignore\`, \`Procfile\`, \`docs/DEPLOY.md\`): Per-IP rate limiting, synthetic data seeding, and free-only deployment guide (localhost, GitHub Pages, Hugging Face Spaces free Docker CPU, Render free fallback) (\`IMPLEMENTED AND TESTED\`).

## [v0.3.0] — 2026-12-29 — Guardian Plugin Architecture [AI-assisted]
### Added
- **Guardian Plugin Interface & 9 Domain Guardians** (\`core/guardians/base.py\`, \`core/guardians/plugins.py\`): Deterministic plugins covering Payments/Transactions, Crypto Wallet (one plugin among nine), Credentials/Secrets, MCP/Tool Calls, Data/PII Exfiltration, Identity/Permissions, Devices, Cloud Accounts, and Documents (\`IMPLEMENTED AND TESTED\`).
- **Asset Registry** (\`core/asset_registry.py\`): SQLite-backed synthetic registry across all 9 domains (\`IMPLEMENTED AND TESTED\`, synthetic seeded assets \`SIMULATED\`).
- **Policy Decision Point (PDP)** (\`core/pdp.py\`): Deterministic fail-closed aggregator running Kill Switch + all 9 guardians (\`IMPLEMENTED AND TESTED\`).
- **Emergency Kill Switch** (\`core/kill_switch.py\`): Persistent per-agent and global emergency suspension; resuming requires verified owner + synthetic PIN (\`IMPLEMENTED AND TESTED\`).
- **Simulated-Only Tool Registry** (\`core/tool_registry.py\`): Executes \`SIMULATED\` local connectors only and fails closed on unregistered tools (\`SIMULATED\`, registry enforcement \`IMPLEMENTED AND TESTED\`).

## [v0.2.0] — 2026-12-29 — Security Hardening [AI-assisted]
### Added
- **Local Token Auth** (`core/auth.py`, `app.py`): Constant-time `X-Safdo-Token` / Bearer token enforcement on `/api/run` and `/api/approve` using synthetic local tokens (`IMPLEMENTED AND TESTED`).
- **Synthetic Owner Registry & Strong-Auth PIN** (`core/owner_registry.py`, `core/approval_engine.py`): SQLite-backed authorized approver registry with salted PBKDF2-HMAC-SHA256 PIN verification required for `CRITICAL` actions (`IMPLEMENTED AND TESTED`).
- **Mandatory Pre-Approval Re-Check & IBAN Binding** (`agent_core.py`, `core/approval_engine.py`): Cryptographic action-digest binding (preserving `SAFDO_AEGIS_ONE_ACTION_V1|`) to exact recipient, masked/hashed IBAN, amount, and tool; detects post-approval IBAN swaps (`IMPLEMENTED AND TESTED`).
- **Automatic Signed Audit Checkpoints with Pinned Public Key** (`core/audit_engine.py`): Auto-creates Ed25519 checkpoints to sidecar storage and pins the Ed25519 public key so tail truncation and key substitution are caught automatically (`IMPLEMENTED AND TESTED`).
- **Wired Outbound Secret/PII DLP & Broader PII Formats** (`core/credential_guardian.py`, `agent_core.py`): Added Swedish personnummer, SWIFT/BIC, Azure/GitHub PAT patterns and wired outbound disclosure blocking directly into execution flows (`IMPLEMENTED AND TESTED`).
- **Paraphrase-Robust Prompt-Injection Detector** (`core/injection_detector.py`, `security_observer.py`): Unicode/homoglyph/leetspeak/base64 normalization, 7-category intent rules, optional Ollama `nomic-embed-text` embeddings with deterministic lexical similarity fallback, validated on a 45-case red-team benchmark + 12 benign controls (`IMPLEMENTED AND TESTED`).

## [v0.1.0] — 2026-12-29 — Sessions 1–2 Baseline Control Plane
- Initial local-first control plane, SQLite hash-chained audit ledger, single-use approval engine, credential guardian, and profile entitlements (`IMPLEMENTED AND TESTED`).
