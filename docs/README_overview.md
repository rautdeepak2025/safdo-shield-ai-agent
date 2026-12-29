# Safdo Shield AI — Agentic Security & Trust Guardian

**Tagline:** *The intelligence to act. The authority to protect.*

**Entry for:** Dubai Chamber of Digital Economy — Create AI Agents Championship
**Category:** Best Personal AI Agent
**Submission deadline:** Monday, 4 January 2027 (target: Saturday, 3 January 2027)
**Documentation pack version:** draft prepared 29 December 2026, to be updated as each planned version lands

---

## 1. What Safdo Shield AI is

AI agents are starting to act for us. They read our email, open our documents, call tools through MCP, prepare payments and sign transactions. Every one of those actions touches something valuable.

**Safdo Shield AI is a guardian that sits between AI agents and everything they can touch:**

- payments and bank transfers (IBAN)
- crypto wallets (one guardian plugin among many, not the focus)
- credentials and secrets
- MCP servers and tool calls
- personal data
- documents and email
- devices
- cloud accounts
- identity and permissions

It checks every action an agent proposes, decides with **deterministic policy** (the language model is never the final security authority), asks the owner for **human approval bound to the exact action, recipient and amount** when the risk is high, requires **owner strong authentication (PIN)** for critical actions, records everything in a **hash-chained audit log with signed checkpoints**, and can stop every agent at once with an **emergency kill switch**. It is designed **local-first**, using a local Ollama model, so private content does not need to leave the owner's machine.

## 2. Status labels used in this pack

Every capability in this pack carries one of four labels:

| Label | Meaning |
|---|---|
| **IMPLEMENTED AND TESTED** | Built, and covered by automated tests or verified checks. |
| **IMPLEMENTED BUT NOT FULLY VALIDATED** | Built, but only partly wired in, partly tested, or known to have gaps. |
| **SIMULATED** | Represented in the demo without a real external system behind it (for example, banks, wallets, MCP servers, devices). Always labelled on screen. |
| **PLANNED** | Designed, not built yet. |

### Snapshot date

The status labels in this pack reflect the **Sessions 1–2 baseline audited on 29 December 2026** (12 automated tests passing at that audit). The code is being built further in parallel. **Before submission, every label must be re-checked against the final v1.0 build**, and every `{{PLACEHOLDER}}` must be filled from a real test run. Nothing in this pack should be read as a measured result until those placeholders are replaced.

## 3. Capability summary (baseline, 29 December 2026)

| Capability | Status at baseline | Planned version |
|---|---|---|
| Deterministic policy decisions; LLM only writes summary text | IMPLEMENTED AND TESTED | — |
| Local Ollama summary generation with deterministic fallback | IMPLEMENTED BUT NOT FULLY VALIDATED | v0.2 |
| Credential and personal-data redaction | IMPLEMENTED BUT NOT FULLY VALIDATED (some formats missed) | v0.2 |
| Prompt-injection detection (explicit patterns) | IMPLEMENTED BUT NOT FULLY VALIDATED (paraphrases got through) | — |
| Paraphrase-robust injection detector | PLANNED | v0.2 |
| Human approval tickets: persistent, single-use, time-limited, bound to an action digest | IMPLEMENTED AND TESTED | — |
| Approval bound to recipient and IBAN, with mandatory re-check before execution | PLANNED (re-check exists but is optional; recipient not bound from context) | v0.2 |
| Local token authentication on the API | PLANNED | v0.2 |
| Owner strong-auth (PIN) for CRITICAL actions | PLANNED (a gate refuses CRITICAL approvals, but no PIN mechanism exists yet) | v0.2 |
| SHA-256 hash-chained audit log, in-place tamper detection | IMPLEMENTED AND TESTED | — |
| Ed25519 signed checkpoints | IMPLEMENTED BUT NOT FULLY VALIDATED (created manually; key stored with the data) | — |
| Automatic signed checkpoints with a pinned public key | PLANNED | v0.2 |
| Guardian-plugin interface and asset registry | PLANNED | v0.3 |
| Payments, MCP/tools, data, documents, identity, devices, cloud, crypto guardians | PLANNED (credential guardian exists as a module) | v0.3 |
| Emergency kill switch | PLANNED | v0.3 |
| 12-view control centre with 10 scenarios | PLANNED | v0.4 |
| Static judge demo (no install) and rebrand to Safdo Shield AI | PLANNED | v0.5 |
| Execution of real external actions | SIMULATED (a decision is recorded; no bank, wallet or tool is called) | restricted synthetic executor planned |

## 4. How to read this pack

| File | Contents |
|---|---|
| `README_overview.md` | This overview |
| `PROBLEM_AND_MARKET.md` | The problem, who has it, and the market framing |
| `SOLUTION_AND_VALUE.md` | What Safdo Shield AI does and the value it creates |
| `ARCHITECTURE.md` | Components, workflow and diagrams |
| `SECURITY_MODEL_AND_THREAT_MODEL.md` | Security principles, risk tiers, threats and mitigations |
| `GUARDIAN_PLUGINS.md` | The plugin model and each guardian |
| `HUMAN_OVERSIGHT_AND_APPROVALS.md` | Approval binding, strong auth and oversight |
| `AUDIT_AND_EVIDENCE.md` | Hash chain, signed checkpoints and evidence export |
| `DATA_PRIVACY_AND_SYNTHETIC_DATA.md` | How data is handled; synthetic data only; no compliance claims |
| `DEMO_GUIDE.md` | How judges and the presenter run the demo |
| `TESTING_AND_VALIDATION.md` | Test strategy; results as placeholders until the real run |
| `BUSINESS_MODEL_AND_GO_TO_MARKET.md` | Customers, pricing hypotheses, go-to-market |
| `ROADMAP_AND_LIMITATIONS.md` | Version plan, known limitations, future work |
| `DEMO_SCENARIOS.md` | Ten attack scenarios with expected decisions and evidence |
| `DEMO_SCRIPT.md` | Spoken script for the pitch video and shot list for the 2-minute demo |
| `SUBMISSION_CHECKLIST.md` | Checklist mapped to the Award Force form and judging criteria |
| `diagrams/` | Eight Mermaid diagrams (`.mmd`) with rendered images |
| `deck/` | Pitch deck (`.pptx`, and `.pdf` if exported) |

## 5. Placeholders used in this pack

| Placeholder | Fill from |
|---|---|
| `29`, `29`, `0` | Final `pytest -v` run on v1.0 |
| `45`, `44 (97.8%)`, `45`, `44 (97.8%)` | Adversarial injection suite run |
| `12`, `0` | Benign-prompt regression run |
| `10`, `10` | End-to-end scenario run |
| `1.27` | Measured decision time per action |
| `Not measured (29/29 automated tests passing)` | Coverage measurement, if run |
| `PASS (0 errors)`, `PASS (0 high/medium issues)`, `PASS (clean)` | Lint, security and secret scans |
| `{{PROTOTYPE_URL}}` | Public no-install judge demo link |
| `{{DEMO_VIDEO_FILE}}`, `{{PITCH_VIDEO_URL}}` | Recorded videos |
| `{{TAM}}`, `{{SAM}}`, `{{SOM}}` and `{{..._SOURCE}}` | Market sizing with cited sources |
| `{{PRICE_PERSONAL}}`, `{{PRICE_FAMILY}}`, `{{PRICE_BUSINESS}}` | Pricing decided by the founder after validation |

## 6. Honesty commitments

- No metric, customer, partner, award, endorsement or compliance certification is claimed in this pack unless it has been measured or documented.
- Simulated integrations (banks, wallets, MCP servers, devices, cloud accounts) are labelled **SIMULATED** in the demo and in these documents.
- The audit log is described as **tamper-evident**, not "immutable".
- The product is described as designed with privacy in mind. **No GDPR, UAE PDPL or other compliance certification is claimed.**

## Founder & Achievements
- **Deepak Raghunath Raut** — 15+ years in banking technology, DevOps and security; Sweden-based founder of Safdo Shield AI.
- **Achievements:**
  - Polkadot "Build Resilient Apps" hackathon: submitted **Safdo Crypto Shield** (2025).
  - Built for Meta Horizon competitions: **AaireelXR** (2025).
  - **Founder-stated recognition:** Recognised as a brand ambassador by the Taj Vivanta (IHCL) team for helping expose the Grand Vivanta impersonation network. *(Supporting letter/email kept ready for judges; public legal context on Grand Vivanta: Delhi High Court CS(COMM) 560/2022 and CCPA order dated 16 September 2026 — cited as background context only, not as proof of the founder's personal role.)*
