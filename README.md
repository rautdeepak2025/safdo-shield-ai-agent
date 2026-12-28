# SovereignPulse — 100% On-Device Privacy-First Personal AI Agent

**Author:** Deepak Raut (`rautdeepak2025@gmail.com`)  
**Competition Track:** Dubai Chamber of Digital Economy — **Create AI Agents Championship** (*02: Best Personal AI Agent*)

## The Problem
Modern personal AI assistants require uploading private emails, banking details, medical appointments, and personal credentials to remote third-party cloud servers. Even worse, when agents read untrusted web pages or emails, hidden **prompt injections** can hijack the agent into leaking data or executing unauthorized external actions.

## The Solution: SovereignPulse
**SovereignPulse** is an autonomous, **100% on-device Personal AI Agent** built around a four-stage **Zero-Trust Agentic Loop**:
1. **Local PII Redaction & Perception:** Strips secrets, API keys, passport IDs, and IBANs *before* local inference (runs locally on Ollama or offline deterministic fallback — `0` bytes sent to third-party clouds).
2. **Independent Security Observer Firewall:** Inspects untrusted inputs and proposed tool calls outside the planner's prompt context to detect and block hidden prompt injections and policy-override attempts.
3. **4-Tier Risk Matrix & Human Approval Gate:**
   - `LOW` (local summaries, reminders): auto-executed safely.
   - `MEDIUM` (local drafts): staged locally with zero external mutation.
   - `HIGH` / `CRITICAL` (external emails, payments, security policy changes): strictly paused with impact preview, rollback plan, and expiring owner approval token.
4. **Tamper-Evident SHA-256 Audit Ledger:** Every observation, security block, and human decision is appended to a cryptographically hash-chained SQLite audit log verifiable at any time.

## Quickstart (Runs 100% Offline in < 10 Seconds)
```bash
pip install -r requirements.txt
pytest -v
python3 app.py
# Open http://127.0.0.1:8798 to test all 3 live scenarios + audit chain verification
```

## Dubai Business & Scale Roadmap
Designed to incorporate under Dubai Internet City / DIFC AI licensing to deliver sovereign, privacy-compliant personal & executive AI agents across MENA and Europe — where strict personal data residency (UAE PDPL & EU GDPR) makes cloud-dependent assistants a compliance liability.
