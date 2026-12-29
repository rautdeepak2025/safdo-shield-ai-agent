# SovereignPulse — Official AI Agent Business Canvas & 13-Point Agent Card
**Competition:** Dubai Chamber of Digital Economy — Create AI Agents Championship (Submission Deadline: **4 January 2027**)  
**Category:** **Best Personal AI Agent** · **Founder:** Deepak Raut (`rautdeepak2025@gmail.com`)  
**Official Award Force Portal:** https://create-ai-agents-championship.awardsplatform.com/auth/login/yAPxvKdo  
**GitHub Repository:** https://github.com/rautdeepak2025/sovereign-pulse-ai-agent

---

## PART A — 12-Section AI Agent Business Canvas (Ready for Award Force Portal Questions)

1. **Problem:** Everyday professionals, founders, and families spend 5–8 hours/week triaging emails, bills, appointments, and documents, yet current cloud AI assistants require uploading passports, IBANs, health notes, and credentials to remote third-party servers—creating UAE PDPL / EU GDPR privacy risk and exposing users to indirect prompt-injection hijacking inside incoming PDFs/invoices.
2. **Market Opportunity (TAM / SAM / SOM):**
   - **TAM:** 1.2B global knowledge workers & independent professionals using daily productivity tools (~$36B personal AI software market).
   - **SAM:** 85M privacy-sensitive professionals, expatriates, executives, and family-office users across UAE, GCC, and Europe (~$4.2B).
   - **SOM (Years 1–3):** 25,000 paying users in UAE/GCC & Nordics ($6M–$9M ARR via $19/mo Pro & $99/mo Executive tiers).
3. **Solution:** `SovereignPulse` executes end-to-end daily personal triage (inbox summarization, reminders, drafts, payment/email verification) 100% on-device with zero cloud data leakage, backed by an independent deterministic Prompt-Injection Firewall, 4-Tier Risk Matrix, mandatory Human Approval Gate, and tamper-evident SHA-256 hash-chained audit ledger.
4. **Current Solutions:** Cloud copilots (ChatGPT, Claude, Copilot) send all private context to cloud servers and lack an independent non-LLM policy gate; manual inbox management wastes hours and misses phishing/urgent notices.
5. **Target Audience:** Users & Payers — independent professionals, busy expatriate executives (e.g., UAE/Europe cross-border residents), small business owners, and family offices requiring strict personal data privacy.
6. **Ideal Customer Persona:** "Amina / Erik" — 35–45-year-old senior professional or founder managing multi-country banking, utility renewals, travel passports, and 100+ daily emails who refuses to paste sensitive documents into cloud chatbots.
7. **Key Differentiators:** (1) True 0-byte cloud transmission (runs on local Ollama + offline fallback even with Wi-Fi OFF); (2) Architectural separation between LLM planner and deterministic Security Observer firewall; (3) Expiring fail-closed human approval tickets with rollback plans; (4) Cryptographic SHA-256 tamper-evident audit chain.
8. **Competitors:** Cloud AI Assistants (OpenAI ChatGPT / Microsoft Copilot — high cloud privacy exposure, recurring token cost), Automation Tools (Zapier / Make — cloud-hosted, no prompt-injection defense), Raw Local LLMs (Ollama CLI — no workflow tools, no security observer, non-technical users cannot use them).
9. **Go-to-Market Plan:** Phase 1 (Jan–Mar 2027): Open-source community launch + 500 beta users across Dubai & Stockholm tech hubs; Phase 2 (Apr–Aug 2027): Dubai Internet City / DIFC AI License incorporation + Pro subscription launch + Arabic/English on-device voice briefings; Phase 3 (Q4 2027): GCC executive & family-office partnerships.
10. **Commercial Model & Cost per Task:** Freemium open-core local agent ($0) + Pro Personal ($19/mo) + Executive/Family Office ($99/mo). **Measured cost per task:** **$0.0002/task** (local electricity on consumer laptop/Apple Silicon — zero third-party LLM API token tax -> >88% gross margin at scale!).
11. **Operational & Agent Model:** Local `Ollama` (`qwen2.5:latest`) + deterministic offline planner + `SecurityObserver` regex/policy engine + SQLite SHA-256 hash chain. Tested via 4/4 automated `pytest` security tests (PII redaction, prompt injection block, high-risk approval gate, live SQLite tamper detection) + browser-executable judge sandbox.
12. **Key Partners & Scale:** Dubai Chamber of Digital Economy accelerator network, local hardware OEMs / Apple Silicon & Windows Copilot+ PC ecosystems, UAE PDPL privacy auditors.

---

## PART B — 13-Point Official AI Agent Card

1. **Defined Task:** Autonomous personal inbox/document triage, reminder extraction, and policy-gated action execution (payments, external replies) with strict zero-cloud privacy.
2. **Trigger:** User goal submission, incoming personal email/document, or scheduled local inbox poll.
3. **Workflow:** Receive Goal + Untrusted Input → Local PII Redactor strips secrets/passports/IBANs → On-Device Planner selects tool → Independent Security Observer checks for prompt injection & classifies Risk Tier (`LOW`/`MEDIUM`/`HIGH`/`CRITICAL`) → Auto-execute `LOW`/`MEDIUM` OR Pause `HIGH`/`CRITICAL` at Owner Approval Gate → Append SHA-256 hash-chained receipt.
4. **Tools & Integrations:** FastAPI local web server, Ollama local LLM (`127.0.0.1:11434`), SQLite cryptographic ledger, Telegram encrypted owner approval bridge, zero-install browser judge sandbox.
5. **Data Sources:** User-provided emails, invoices, bills, appointment notes, and local reminders (strictly on-device).
6. **Shape (Multi-Agent Separation):** 2 specialized decoupled agents — (a) **Planner Agent** (plans tasks on redacted text), and (b) **Independent Security Observer Agent** (read-only deterministic policy firewall operating outside the planner's prompt window so it cannot be jailbroken by untrusted documents).
7. **Human Approval Points:**
   - Any external email dispatch (`send_external_email`)
   - Any financial transfer or bill payment (`transfer_or_pay`)
   - Any external file/document sharing (`share_document_externally`)
   - Any security policy change or credential export (`CRITICAL` tier)
8. **When Unsure or It Fails:** Fail-closed design — unrecognized tools default to `HIGH` risk (requiring human approval); expired approval tokens (>15 min) auto-abort with zero external side effects; if local Ollama is offline, falls back cleanly to deterministic rule planner.
9. **Data Handling:** 100% on-device processing (`0` bytes sent to external clouds), automatic PII redaction before inference, local-only SQLite storage with full owner deletion control.
10. **Cost per Task:**
    - Local LLM inference (Apple Silicon / laptop): ~$0.0002 electricity
    - Cloud LLM API fees: **$0.00**
    - Security Observer & SHA-256 Ledger: **$0.00** (sub-2ms local CPU)
11. **Built & Planned:**
    - **Built Today:** Working Python MVP (`agent_core.py`, `security_observer.py`, `audit_ledger.py`, `app.py`), 4/4 automated security tests, browser-executable zero-install judge sandbox (`docs/index.html`), 14-slide pitch deck.
    - **Planned Next (Mar–May 2027):** Native macOS/Windows installer, encrypted Telegram/WhatsApp 1-tap owner approval companion, Arabic + English voice briefings, IMAP/Calendar connectors.
12. **Limitations (Transparently Disclosed):**
    - Deterministic prompt-injection rules catch known injection & exfiltration patterns; novel obfuscated social engineering still relies on the mandatory Human Approval Gate on all external actions.
    - Judge sandbox uses simulated inbox/payment triggers so judges can verify end-to-end logic safely without connecting live bank credentials.
13. **Links:**
    - GitHub Repo: https://github.com/rautdeepak2025/sovereign-pulse-ai-agent
    - Live Zero-Install Judge Sandbox (scheduled after 19:00 Stockholm): https://rautdeepak2025.github.io/sovereign-pulse-ai-agent/
