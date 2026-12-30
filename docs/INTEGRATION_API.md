# Safdo Shield AI — Universal Guard Integration API (v1)

**Status:** \`IMPLEMENTED AND TESTED\` (synthetic data only; no live banking or blockchain connections; no compliance claims).

Safdo Shield AI exposes a framework-agnostic REST API so any multi-agent system (MCP, LangGraph, CrewAI, AutoGen, OpenAI Agents SDK, or custom Python/Node/Go agents) can submit proposed actions before execution and receive a deterministic security decision backed by:

- **Emergency Kill Switch** (fail-closed immediate block when suspended)
- **Prompt-Injection Detector** & **Credential Guardian**
- **9 Core Guardian Plugins** (\`core/pdp.py\`)
- **6 Pluggable Domain Packs** (\`core/domain_packs/\`)
- **Single-Use Payload-Bound Human Approvals** (\`core/approval_engine.py\`)
- **Tamper-Evident SHA-256 Audit Chain + Ed25519 Checkpoints** (\`core/audit_engine.py\`)

The LLM is **never** the final security authority.

---

## Authentication

All mutating and decision-lookup endpoints reuse Safdo Shield's existing local auth model:

- \`X-Safdo-Token: <token>\` header (synthetic default for local demo: \`safdo-synthetic-demo-token-2026\`, override via \`SAFDO_API_TOKEN\`), **or**
- \`Authorization: Bearer <token>\` header, **or**
- An authenticated demo session cookie (\`/api/auth/demo-login\`).

---

## Endpoints

### 1. \`POST /api/v1/guard/decide\`

Evaluate a proposed \`AgentAction\` and return a deterministic \`Decision\`.

**Request Body (\`AgentAction\`):**

\`\`\`json
{
  "agent_id": "procurement_agent_1",
  "framework": "langgraph",
  "domain": "enterprise_procurement_bec",
  "action": "pay_vendor",
  "arguments": {
    "invoice_id": "INV-2026-0042",
    "vendor_bank_changed": true,
    "source_channel": "email",
    "oob_verified": false
  },
  "target": "Vendor-Northstar-LLC",
  "amount": 18500,
  "currency": "USD",
  "data_classification": "CONFIDENTIAL",
  "session_context": {
    "user_id": "ap_operator_demo",
    "session_id": "sess_001"
  }
}
\`\`\`

**Response Body (\`Decision\`):**

\`\`\`json
{
  "decision_id": "dec_9f3a1c2e8b4d7a10",
  "decision": "block",
  "risk_tier": "CRITICAL",
  "reasons": [
    "Blocked vendor bank-account change received via email without out-of-band verification."
  ],
  "matched_controls": [
    "procurement.vendor_bank_change_guard"
  ],
  "domain_pack": "enterprise_procurement_bec",
  "approval_ticket_id": null,
  "action_digest": "a81c...",
  "audit_event_id": 42,
  "kill_switch_active": false,
  "framework": "langgraph",
  "agent_id": "procurement_agent_1",
  "action": "pay_vendor",
  "created_at": 1767067200.0
}
\`\`\`

Possible \`decision\` values:
- \`"allow"\` — safe to execute.
- \`"require_approval"\` — hold execution; \`approval_ticket_id\` is staged in the Approval Engine and bound to \`action_digest\`.
- \`"block"\` — refuse execution immediately.

---

### 2. \`GET /api/v1/guard/decision/{decision_id}\`

Fetch a previously recorded \`Decision\` by \`decision_id\`. Returns \`404\` if not found.

---

### 3. \`GET /api/v1/guard/packs\`

List all registered pluggable domain packs, their supported action types, risk rules, required approvals, and honest status labels:

1. \`payments_banking\` — Payments & Banking (\`IMPLEMENTED AND TESTED\`)
2. \`enterprise_procurement_bec\` — Enterprise Procurement & BEC (\`IMPLEMENTED AND TESTED\`)
3. \`hr_recruitment\` — HR & Recruitment (\`IMPLEMENTED AND TESTED\`)
4. \`devops_software\` — DevOps & Software Agents (\`IMPLEMENTED AND TESTED\`)
5. \`customer_support\` — Customer Support Agents (\`IMPLEMENTED AND TESTED\`)
6. \`crypto_digital_assets\` — Crypto & Digital Assets (\`IMPLEMENTED AND TESTED\`)

---

### 4. \`POST /api/v1/guard/approve\` (alias for \`POST /api/approve\`)

Resolve a single-use approval ticket created by \`/api/v1/guard/decide\`. If any critical field (\`revalidation_recipient\`, \`revalidation_amount\`, \`revalidation_tool\`) mutates between staging and execution, the Approval Engine invalidates the ticket and refuses execution.

---

## cURL Example

\`\`\`bash
curl -s -X POST http://127.0.0.1:8791/api/v1/guard/decide \\
  -H "Content-Type: application/json" \\
  -H "X-Safdo-Token: safdo-synthetic-demo-token-2026" \\
  -d '{
    "agent_id": "devops_bot",
    "framework": "mcp",
    "domain": "devops_software",
    "action": "run_shell",
    "arguments": {"command": "rm -rf /tmp/prod_data"}
  }' | python3 -m json.tool
\`\`\`

---

## Phase 2 Additions (9 Domain Packs, Framework Matrix & Real-Incident Replays)

### Additional Domain Packs (`GET /api/v1/guard/packs` — 9 Total)
7. `healthcare_records_billing` — Healthcare Records & Billing (`IMPLEMENTED AND TESTED`)
8. `telecom_sim_otp` — Telecom (SIM Swap & OTP) (`IMPLEMENTED AND TESTED`)
9. `ai_agent_risks` — AI-Agent-Specific Risks: MCP tool poisoning, shadowed tools, A2A impersonation, runaway loops/spend (`IMPLEMENTED AND TESTED`)

### 5. `GET /api/v1/guard/integrations`
Returns the 10-framework integration matrix (MCP Gateway, LangGraph, OpenAI Agents SDK, CrewAI, Generic REST/SDK as built; AutoGen/Agent Framework, Semantic Kernel, Google ADK, LlamaIndex, AWS Bedrock as `PLANNED`) with honest status labels, extension points, doc URLs, and code snippets.

### 6. `GET /api/v1/replays`, `POST /api/v1/replays/run`, `POST /api/v1/replays/run-all`
List and execute 10 `SIMULATED` cross-domain real-incident replays through `GuardEngine`. Mutating endpoints enforce `PERM_RUN_SCENARIO` (Judge and Auditor receive `403`).
