# Guardian Plugins

**Safdo Shield AI — Agentic Security & Trust Guardian**

Diagram: `diagrams/06_guardian_plugin_model`

## 1. Why plugins

People and organisations do not keep their digital life in one place. Value sits in email, documents, bank accounts, wallets, cloud accounts, devices and the tools agents use. A guardian that protects only one of these leaves the others open.

Safdo Shield AI uses **one shared control plane** and **one plugin per asset type**. Crypto is one plugin among many, not the centre of the product.

Status: guardian-plugin interface and asset registry PLANNED (v0.3). The Credential Guardian exists today as a module (IMPLEMENTED BUT NOT FULLY VALIDATED).

## 2. Plugin contract

Every guardian implements the same interface and returns the same kind of result:

```
GuardianResult
  asset_type            e.g. payment, credential, mcp_tool, document
  findings[]            what was detected, with rule identifiers
  severity              LOW | MEDIUM | HIGH | CRITICAL
  recommended_decision  ALLOW | REQUIRE_APPROVAL | BLOCK
  reason                plain-English explanation for the owner
  evidence              redacted details for the audit log
```

Rules:
- Guardians are **deterministic**. They use rules, registries and comparisons, not a model's judgement.
- Guardians **never execute** actions. They only report.
- The control plane **merges** results by highest severity, applies the profile policy, and sends the decision to the shared approval and audit engines.
- Adding a new asset type means adding one plugin and its tests. Approvals and audit do not change.

## 3. Asset registry

The asset registry maps each asset type to the guardians that must inspect it. A single action can involve several asset types. For example, "email this invoice to the supplier" involves a document, personal data and an external send.

## 4. The guardians

| Guardian | Protects | Checks (planned unless noted) | Status at baseline |
|---|---|---|---|
| Prompt & Content Guardian | All inputs | Explicit, paraphrased and encoded injection; instructions inside untrusted content | Explicit patterns IMPLEMENTED BUT NOT FULLY VALIDATED; paraphrase robustness PLANNED (v0.2) |
| Credential Guardian | Secrets, keys, tokens, passwords | Redaction of secret formats; outbound disclosure; synthetic credential metadata register, rotate, revoke | IMPLEMENTED BUT NOT FULLY VALIDATED (some formats missed; outbound detector not wired in; metadata registry not wired into the flow) |
| Data & Privacy Guardian | Personal data | Personal identifiers, contact details, national IDs; export checks | PLANNED (v0.3); partial overlap with credential redaction today |
| Document & Email Guardian | Documents and email | Hidden instructions, unauthorised export, suspicious attachments | PLANNED (v0.3) |
| MCP & Tool Guardian | MCP servers and tool calls | Tool identity, requested permissions, token forwarding, input/output inspection, egress destination, allowlist | PLANNED (v0.3) |
| Payments Guardian | Payments and bank transfers (IBAN) | Changed beneficiary or IBAN, invoice manipulation, unusual amount, impersonation signals | PLANNED (v0.3); payments currently pause at HIGH through keyword rules (IMPLEMENTED AND TESTED) |
| Crypto Guardian | Crypto wallets | Chain ID, known contract registry, unlimited allowances, address poisoning, drainer approvals | PLANNED (v0.3) |
| Identity & Device Guardian | Identity, accounts, devices | Login from unknown device, recovery changes, suspicious account changes | PLANNED (v0.3) |
| Cloud Account Guardian | Cloud accounts and keys | Leaked cloud keys, public exposure, risky key creation | PLANNED (v0.3) |
| Identity & Permissions Guardian | Roles and permissions | Privilege escalation, role boundary violations, agent self-approval | PLANNED (v0.3); separation of duties partially implemented |
| Behaviour Monitor and Kill Switch | Agent behaviour | Loops, bursts, repeated blocks; emergency stop of all agents | PLANNED (v0.3) |

## 5. Profiles

Four profiles tune how strict the guardian is:

| Profile | Intended user |
|---|---|
| PERSONAL | Individuals |
| GUARDIAN | Families and people who protect others' accounts |
| BUSINESS | Small businesses and teams |
| SOVEREIGN ENTERPRISE | Organisations needing private deployment and stricter controls |

Status: profile definitions IMPLEMENTED BUT NOT FULLY VALIDATED. Only the maximum automatic risk and approval lifetime change behaviour today; entitlement checks are not enforced at runtime.

## 6. Crypto as one plugin

The Crypto Guardian builds on the founder's own earlier wallet-security concept. In Safdo Shield AI it is one guardian plugin beside payments, credentials, MCP tools, data, documents, identity, devices and cloud. It never holds private keys or recovery phrases.
