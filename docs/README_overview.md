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

The status labels in this pack were originally drafted at the 29 December 2026 baseline and updated on **31 December 2026** for `v1.1.0` (`549e6c0`). All placeholder tokens (`{{...}}`) have been replaced with verified benchmark metrics and explicit `GUESS` / `ESTIMATE` hypotheses matching Workshop 1 guidelines.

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

## 5. Replaced Placeholders -> Verified Values (`v1.1.0`, 31 Dec 2026)

| Item | Final Value |
|---|---|
| Unit & integration tests / E2E | `118 / 118` unit passing (`0` skipped); `136` Playwright specs (`Chromium` & `WebKit`) |
| Adversarial injection / benign FP | `44 / 45` (`97.8%`) blocked; `0 / 12` benign false positives |
| End-to-end scenarios & replays | `10 / 10` scenarios (`1.73 ms` avg, `chain_valid=True`); `10 / 10` replays |
| Decision time & unit cost | `1.06 ms` median local CPU; `$0.00` token compute + `~5–10s` human confirm on HIGH holds |
| Live Judge URLs | `https://safdo-shield-ai.onrender.com` (`Sign in as Owner`) & `https://rautdeepak2025.github.io/safdo-shield-ai-agent/` |
| Workshop 1 Market & Price Model | `AED 4.4B` TAM / `AED 110M` SAM / `AED 40,000` Yr-1 SOM (`Guess`); `AED 37/mo` Pro / `AED 150/mo` SMB (`ESTIMATE`) |
| Final Pitch / Demo Video | Pending founder real-face / real-voice final capture & manual submission before 4 Jan 2027 |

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
