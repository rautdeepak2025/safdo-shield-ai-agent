# Architecture

**Safdo Shield AI — Agentic Security & Trust Guardian**

Diagrams are in `diagrams/`:
- `01_system_context` — who and what surrounds the guardian
- `02_component_architecture` — internal components
- `03_request_decision_flow` — how one proposed action is decided
- `08_deployment_local_first` — local-first deployment and the static judge demo

## 1. Architectural rule

**The language model is never the final security authority.** The model (local Ollama, with a deterministic fallback) may summarise content and help explain a decision in plain language. The decision to allow, ask for approval, or block is made by a deterministic control plane that runs outside the model's prompt.

Status at baseline: IMPLEMENTED AND TESTED — the local model only produces summary text; tool choice is deterministic keyword matching, and policy decisions are made by rule-based code.

## 2. Components

| Component | Role | Status at baseline |
|---|---|---|
| Local API and demo UI (FastAPI) | Receives goals and untrusted context, shows decisions, approvals and audit status | IMPLEMENTED AND TESTED (demo UI); API authentication PLANNED (v0.2) |
| Normalizer and redaction | Redacts secrets and personal data from the goal and context before planning and logging | IMPLEMENTED BUT NOT FULLY VALIDATED (some formats missed) |
| Agent core / planner | Chooses the proposed tool; local Ollama writes the summary | IMPLEMENTED AND TESTED (deterministic path); Ollama path IMPLEMENTED BUT NOT FULLY VALIDATED |
| Security observer | Injection patterns and tool risk matrix | IMPLEMENTED BUT NOT FULLY VALIDATED |
| Profiles | Four policy profiles (Personal, Guardian, Business, Sovereign Enterprise) | IMPLEMENTED BUT NOT FULLY VALIDATED (entitlement checks not enforced at runtime) |
| Security control plane | Single policy decision point that calls guardians and merges results | PLANNED (v0.3) |
| Guardian plugins and asset registry | One plugin per asset type, same result format | PLANNED (v0.3) |
| Approval engine | Persistent, single-use, time-limited approvals bound to an action digest | IMPLEMENTED AND TESTED (binding to recipient/IBAN and mandatory re-check PLANNED, v0.2) |
| Strong-auth (owner PIN) | Extra owner verification for CRITICAL actions | PLANNED (v0.2) |
| Audit and evidence engine | SHA-256 hash chain, Ed25519 signed checkpoints, evidence export | Hash chain IMPLEMENTED AND TESTED; checkpoints IMPLEMENTED BUT NOT FULLY VALIDATED; automatic pinned checkpoints PLANNED (v0.2) |
| Kill switch | Stops all agent actions | PLANNED (v0.3) |
| Restricted executor | Carries out permitted actions in a synthetic sandbox and verifies the outcome | SIMULATED today (a decision is recorded, no external action runs) |
| Control centre UI (12 views) | Overview, security operations, agents and kill switch, credentials, injection monitor, MCP scanner, payments, crypto, approvals, audit and evidence, assistant, profiles | PLANNED (v0.4) |
| Static judge demo | No-install browser demo for judges | Current browser sandbox SIMULATED (JavaScript re-implementation); upgraded static demo PLANNED (v0.5) |

## 3. Workflow: from input to evidence

1. **Receive.** An owner request arrives, together with untrusted content such as an email, invoice, document, web page or MCP tool output.
2. **Normalize and redact.** Secrets and personal data are detected and masked before anything is planned or logged.
3. **Propose.** The agent core proposes an action (for example, summarise, draft, pay, share).
4. **Classify.** The asset type and the trust level of the source are identified.
5. **Evaluate.** The control plane sends the proposed action to every guardian that applies to that asset type. Each guardian returns findings, a severity and a recommended decision with a plain-English reason.
6. **Decide.** Results are merged by highest severity and combined with the profile policy:
   - **ALLOW** — low-risk local action.
   - **REQUIRE APPROVAL** — sensitive action; a single-use approval ticket is created.
   - **BLOCK** — detected attack or policy violation.
7. **Approve (when required).** The owner reviews the exact action, recipient and amount. CRITICAL actions also require the owner PIN.
8. **Re-check.** Before execution, the action is compared again with what was approved. Any change fails closed.
9. **Execute (restricted).** Permitted actions run in a restricted synthetic sandbox. In the current prototype, execution is SIMULATED.
10. **Record.** Every step is appended to the hash-chained audit log; signed checkpoints anchor the chain.

## 4. Decision outputs

| Output | Meaning | Example |
|---|---|---|
| ALLOW | Low-risk, local, reversible | Summarise inbox |
| REQUIRE APPROVAL | Sensitive or external | Pay an invoice, send an external email, share a document |
| REQUIRE APPROVAL + PIN | Critical | Export credentials, change security policy |
| BLOCK | Attack detected or forbidden | Injected instruction, credential exfiltration, approval replay |

## 5. Technology stack

| Area | Technology |
|---|---|
| Language | Python 3.11 |
| API and demo UI | FastAPI, Uvicorn, Pydantic |
| Local model | Ollama (local), with deterministic fallback |
| Storage | SQLite (approval tickets, audit events, checkpoints) |
| Cryptography | SHA-256 hash chain; Ed25519 signed checkpoints (`cryptography` library) |
| Testing and quality | pytest, ruff, bandit |
| Judge demo | Static browser page (no install) |

## 6. Planned module layout (v0.3 and later)

```
core/
  models.py              # risk tiers, asset types, guardian results
  asset_registry.py      # which guardians apply to which asset type
  control_plane.py       # single policy decision point, kill switch
  guardians/
    base.py              # common guardian interface
    credential_guardian.py
    prompt_guardian.py
    document_email_guardian.py
    mcp_tool_guardian.py
    payments_guardian.py
    crypto_guardian.py
    data_privacy_guardian.py
    identity_device_guardian.py
    cloud_guardian.py
    permissions_guardian.py
  approval_engine.py     # shared
  audit_engine.py        # shared
  profiles.py
  scenarios.py           # 10 scenarios
```

The internal digest and checkpoint labels used by the approval and audit engines stay unchanged during the rebrand, so existing digests and signatures remain valid.
