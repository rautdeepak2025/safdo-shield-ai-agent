# Data Privacy and Synthetic Data

**Safdo Shield AI — Agentic Security & Trust Guardian**

## 1. Privacy approach

Safdo Shield AI is designed **local-first**:
- The guardian, its database and the local model (Ollama) run on the owner's machine.
- Content is redacted before it is used for planning or written to logs.
- The prototype does not need a cloud AI service to make decisions.

Status: local Ollama use IMPLEMENTED BUT NOT FULLY VALIDATED (live calls worked, with fallback to the deterministic planner). No independent measurement of network traffic has been recorded, so this pack does not claim "zero bytes leave the device".

## 2. Data the prototype handles

| Data | Source | Handling |
|---|---|---|
| Owner goals | Typed in the demo | Redacted before planning and logging |
| Untrusted context | Synthetic emails, invoices, documents in demo scenarios | Treated as data, redacted, inspected |
| Approval tickets | Created by the guardian | Stored locally in SQLite, with redacted previews |
| Audit events | Created by the guardian | Scrubbed recursively before writing |
| Signing key | Generated locally for checkpoints | Local file, excluded from version control |

## 3. Redaction coverage

The Credential Guardian masks secrets and sensitive identifiers such as API keys, tokens, private keys, recovery phrases, passwords, IBANs, card numbers and some identity document numbers.

Status: IMPLEMENTED BUT NOT FULLY VALIDATED. At the 29 December baseline, probes found missed formats, including a password written with spaces, a card number without separators, Swedish personal identity numbers, email addresses, phone numbers, lowercase IBANs, unlabelled recovery phrases and some token formats. Closing these gaps is planned for v0.2.

## 4. Synthetic data policy

- All demo scenarios, tests and screenshots use **synthetic data only**.
- IBANs, card numbers, API keys, tokens, wallet addresses and personal details in the demo are fictional examples.
- No real bank, wallet, cloud account, email inbox or MCP server is connected.
- Simulated integrations are labelled **SIMULATED** on screen.

## 5. Access control

- Local API token authentication for state-changing endpoints: PLANNED (v0.2). At baseline, the approval endpoint accepted requests without authentication.
- Owner strong-auth PIN for CRITICAL actions: PLANNED (v0.2).

## 6. Retention and deletion

The owner controls the local database files. A documented reset and deletion procedure for demo data is planned for the v1.0 documentation. Retention policies for a future product are PLANNED.

## 7. No compliance claims

Safdo Shield AI is designed with privacy and data protection in mind. **This pack does not claim compliance or certification** under GDPR, UAE PDPL or any other regulation or standard. Any future compliance statement would require an independent assessment.

## 8. Data privacy and human oversight answer for the form (draft)

Safdo Shield AI is designed to run locally, with a local Ollama model, so the owner's emails, documents and account details do not need to be sent to a cloud AI service. Before content is used for planning or written to logs, detected secrets and personal data are masked, and audit records are scrubbed again before export. Sensitive actions such as payments, external sends and document shares pause for human approval, and the approval is tied to the exact action. Critical actions are designed to require the owner's PIN, and an emergency kill switch can stop all agents. Every decision is recorded in a tamper-evident audit log. All demo data is synthetic, and simulated integrations are labelled. The prototype does not claim regulatory certification.
