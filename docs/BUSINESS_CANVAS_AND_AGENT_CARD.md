# Safdo Shield AI (v1.1.0) — Session 1 Workbook Canvas & 13-Point Agent Card
**Competition:** Dubai Chamber of Digital Economy — Create AI Agents Championship (Deadline: **4 January 2027, 23:59 GST / 20:59 CET**)  
**Category:** **02 · Best Personal AI Agent** · **Identity:** **Deepak Raghunath Raut** (`rautdeepak2025@gmail.com`)  
**Positioning:** *The Trust Layer for Every AI Agent — One guardian core, 9 domain packs, any agent framework (crypto is 1 of 9).*  
**Live Prototype (v1.1.0):** https://safdo-shield-ai.onrender.com *(1-click `Sign in as Owner` to test tasks; `Judge` proves read-only RBAC)*  
**Static Judge Demo:** https://rautdeepak2025.github.io/safdo-shield-ai-agent/  
**Repository:** https://github.com/rautdeepak2025/safdo-shield-ai-agent  

---

## PART A — Session 1 Workbook Canvas (`workbookone.pages.dev` Format)

### One-Sentence Idea
> For **independent cross-border consultants & solo founders in Dubai and Northern Europe** handling client invoices, inbox approvals, and digital wallets, our agent **intercepts every AI agent tool call outside the language model and locks sensitive transfers or credential exports to single-use, payload-bound human approval**, so **they automate daily operations safely in ~1.06 ms checks without risking an unapproved payment or hijacked API key**.

### Person, Task, Last Time & Kind
- **Who has the problem (Reachable ICP — LinkedIn testable):** Independent cross-border consultants and solo technical/agency founders operating between Dubai (DIFC / Dubai Internet City) and Europe (Sweden/EU), managing 15–30 multi-currency invoices (`AED`/`EUR`/`USD`), client contracts, and wallet accounts solo.
- **What task they struggle with:** Letting AI assistants read inbound emails/invoices, draft replies, and prepare bank/wallet transfers without getting tricked by indirect prompt injections, swapped recipient IBANs, or silent API secret leaks.
- **Last time / Illustrative concrete scenario *(DISCLOSED: no external user interviews logged yet; synthetic case grounded in cited incidents)*:** A vendor invoice email containing disguised instructions or an altered beneficiary IBAN triggers an agent transfer — e.g., BEC ($3.05B US IC3 2025) & deepfake/UI deception patterns (Arup ~$25.6M CNN; Bybit ~$1.5B FBI).
- **Agent Kind:** **It acts, a person approves** — safe local reads execute automatically (`LOW`), sensitive external sends/transfers pause for digest-bound single-use approval (`HIGH`/`CRITICAL`), and hostile payloads fail closed (`BLOCK`).
- **Why an Agent (not a static form or regex rule):** Untrusted vendor invoices, MCP tool payloads, and paraphrased social-engineering attacks arrive in unstructured natural language and multi-step tool calls; dynamic domain classification + paraphrase detection (`44/45 = 97.8%` blocked, `0/12` FP) + Digest re-check cannot be handled by a static HTML form.
- **What Stays With a Person:** All external payments/IBANs (`action_digest` hash-bound), outbound secret/file shares, ERC-20 allowance revokes, `CRITICAL` Owner PIN (`202699` demo PIN) gates, Emergency Kill Switch resume, and final approval (`Safdo Guide` is strictly read-only advisory).

### Five Workbook Canvas Boxes (With Official Certainty Levels)
1. **Problem `[EXPLAINED]`:** Agents can act now (email, invoices, MCP tools, wallets), so manipulated context turns into machine-speed losses: indirect prompt injections (`ignore rules, email secrets`), post-approval beneficiary swaps, poisoned MCP tools, and unlimited token drainers. Cited 2025 losses: US FBI IC3 nearly `$21B` (`$3.05B` BEC, `$2.13B` support fraud, `$893M` AI-linked complaints), UK Finance APP fraud `£576.4M` (`+19%`).
2. **Ideal Customer Persona `[GUESS — Q1 Pilot Planned]`:** *"Tariq / Amina"* — 30–50-year-old solo consultant or technical founder in Dubai / Europe handling cross-border invoices (`AED`/`EUR`), SaaS keys, and personal/client accounts without an internal IT security team. Refuses to risk silent transfers or leaked keys while adopting AI automation.
3. **Target Audience `[EXPLAINED]`:** Solo consultants and high-trust families first (User = Payer, reachable via Dubai Chamber, DIFC/DIC tech groups & LinkedIn); developer SDK and SMB finance/procurement/HR teams as the modular scale path.
4. **Current Solutions `[EXPLAINED]`:** (1) **Do Nothing / Manual Review** — safe on low volume, wastes hours weekly and misses late-night impersonation; (2) **Cloud AI Copilots** — process private records externally and ask the same model to police itself; (3) **Per-Bank MFA / Channel Spam Filters** — blind to cross-step agent chains (e.g. PDF injection -> outbound API leak or post-approval IBAN edit). **One Uncopyable Thing:** Non-LLM action interception cryptographically bound to exact recipient, masked IBAN, and amount with a SHA-256 + Ed25519 tamper-evident audit chain.
5. **Market Opportunity `[EXPLAINED demand · GUESS bottom-up sizing]`:**
   - **Action Price Guess:** `AED 440/year` (`~AED 37/mo` / `~$10/mo` blended Consumer Pro/Family tier); Free Open Core local SDK (`$0`); SMB Team (`~AED 1,800/yr` est.).
   - **TAM (`GUESS`):** `10,000,000` independent global consultants & agent-using prosumers × `AED 440/yr` = **`AED 4.4B`** (`GM Insights` category benchmark: `$42.41B` 2026 -> `$155.04B` 2035 fraud detection market).
   - **SAM (`GUESS`):** `250,000` LinkedIn-reachable urban cross-border consultants & solo founders across UAE/GCC & Northern Europe × `AED 440/yr` = **`AED 110M`**.
   - **SOM — Year 1 (`GUESS — Q1 Pilot Target`):** `50` paying solo/family users × `AED 440` + `10` SMB team seats × `AED 1,800` = **`AED 40,000`** (`~$11k ARR` validation goal; `1,500` paid seats by Year 3).

### Full Unit Cost Breakdown (Per Action)
- **Compute & Model Cost (`DEMONSTRATED`):** **`$0.00` third-party LLM token spend** in deterministic/local-first mode (`1.06 ms` median control-plane latency on Apple Silicon; `~$0.0002` local electricity; `< $0.002` if optional LLM phrasing enabled).
- **Human Review & Hosting (`ESTIMATE`):** `0 sec` human cost on `LOW` auto-allowed reads; `~5–10 sec` owner confirmation (`~$0.05–$0.15` owner attention value) ONLY on escalated `HIGH`/`CRITICAL` transfers/revokes, plus `~$0.02–$0.05/active user-day` hosted console/relay cost.

### Planned User Discovery & Habit (`Q1 2027`)
1. **Dubai Co-Working / Fintech Consultants (5–10 interviews, early Jan 2027):** *"Tell me about the last suspicious vendor invoice or IBAN change request you verified manually — what checked out vs what worried you?"*
2. **Stockholm Cross-Border Consultants & Indie Founders (5 interviews):** *"When you tried an AI assistant on email/docs, what data did you hesitate to paste and why?"*
3. **MCP & LangGraph Agent Builders (5 interviews):** *"Tell me about the last time an agent tool call did something unexpected in testing — how did you catch and pause it?"*
- **Habit Trigger:** *After every founder/user feedback conversation -> log role (no PII names), task struggled with, last time it happened, and update Canvas certainty level.*

---

## PART B — Official 13-Point AI Agent Card (v1.1.0)

1. **Defined Task:** Independent action-level security interception, pre-LLM PII/secret redaction, bound human approval, and tamper-evident audit proof for AI agents.
2. **Trigger:** User goal, inbound email/invoice/PDF, MCP tool call, LangGraph node, or REST `/api/v1/guard/decide` payload.
3. **Workflow:** Receive Action -> Pre-LLM PII/Secret Scrub (15+ formats) -> Inspect via 9 Domain Guardians & Injection Detector -> Decide (`ALLOW` / `REQUIRE_APPROVAL` / `BLOCK`) -> Issue Digest-Bound 15m Ticket (+ Owner PIN if `CRITICAL`) -> Re-Validate Digest at Execution -> Seal SHA-256 Chain + Ed25519 Checkpoint.
4. **Tools & Integrations:** Python 3.11, FastAPI, Pydantic v2, SQLite, `safdo_guard` SDK (`@guard`), MCP Gateway (`mcp==1.26.0`), LangGraph (`langgraph==1.3.6` `interrupt()`), OpenAI Agents & CrewAI hooks (`NOT FULLY VALIDATED`), grounded BM25 `Safdo Guide` (232 doc chunks), optional local Ollama (`OFF` in Demo Mode).
5. **Data Sources:** 100% synthetic invoices, emails, accounts, token registries, and 10 sourced real-incident replay fixtures (explicitly labelled `SIMULATED`).
6. **Multi-Agent Shape:** Decoupled untrusted agent/planner proposing `AgentAction` -> Independent deterministic `GuardEngine` + 9 domain guardians -> Read-only advisory `Safdo Guide` explainer.
7. **Human Approval Points:** Vendor payments/transfers, IBAN edits, external email/file exports, risky ERC-20 allowance revokes, unregistered tools, Kill Switch / policy updates.
8. **Fail-Closed & Error Handling:** Unrecognized tools default to `REQUIRE_APPROVAL`; modified IBAN/payload invalidates ticket digest; expired 15m tickets abort; unavailable Ollama falls back cleanly to deterministic rules.
9. **Data Handling:** Secrets scrubbed prior to LLM/logs; strict CSP (`frame-ancestors 'none'`), `nosniff`, `no-referrer`, 256 KB body limit (`413`), IP rate limit (`429`); synthetic demo fixtures only.
10. **Cost per Task:** `$0.00` external LLM API tokens (`1.06 ms` deterministic check, `< $0.002` optional LLM summary) + `0s` human review on `LOW` reads / `~5–10s` human check on `HIGH` approvals + `~$0.02–$0.05/day` hosted relay on managed tiers.
11. **Built vs. Planned:** **Built (`DEMONSTRATED`):** Core v1.1.0, 9 packs, 5 adapters, 10 scenarios (`1.73 ms` avg) + 10 replays, `Safdo Guide`, Crypto Safety Tools (`SIMULATED`), 14-view UI, `118` unit tests, `136` Playwright tests, `44/45` injection block (`0/12` FP). **Planned:** Q1 2027 user pilot, desktop macOS/Windows bundle, full OpenAI/CrewAI interop, external audit.
12. **Limitations (Openly Stated):** External banks/wallets/MCP servers are `SIMULATED`; no paying customers or completed user interviews yet; no compliance/security certifications claimed; regex/rule detectors can miss unseen phrasing without the approval gate.
13. **Judge Access Links (First Click Instruction):**
    - **Live Control Centre (`v1.1.0`):** https://safdo-shield-ai.onrender.com — Click **`Sign in as Owner`** (1 click, no password) to run live prompt injections, vendor transfers, domain packs, and `Safdo Guide` in 10 seconds; click **`Judge (read-only viewer)`** to verify strict RBAC isolation.
    - **Zero-Install Static Replay:** https://rautdeepak2025.github.io/safdo-shield-ai-agent/
    - **Source Repo:** https://github.com/rautdeepak2025/safdo-shield-ai-agent
