# Changelog — Safdo Shield AI

All notable changes to **Safdo Shield AI** (*Agentic Security & Trust Guardian*) are documented in this file.
Every capability is labeled honestly as `IMPLEMENTED AND TESTED`, `IMPLEMENTED BUT NOT FULLY VALIDATED`, `SIMULATED`, or `PLANNED`.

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
