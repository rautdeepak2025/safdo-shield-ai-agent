# SECURITY MODEL — SAFDO AEGIS ONE

**Version:** `0.2.0-session2`  
**Owner:** Deepak Raut  

---

## 1. Security Invariants (Non-Negotiable)
1. **No LLM Self-Policing:** Security evaluation runs deterministically outside the LLM prompt window.
2. **Fail-Closed Defaults:** Unknown tools default to `HIGH` (human approval required); unknown profiles fail closed to `PERSONAL` (never escalate); expired or mutated approvals fail closed.
3. **Zero Secret Persistence in Logs or Prompts:** All 15+ credential/PII classes are redacted across `user_goal`, `untrusted_context`, LLM responses, error messages, approval previews, and recursively inside `audit_events.payload_json`.
4. **Strict Separation of Duties:** An agent (`agent_id` or `agent_*`) is cryptographically and programmatically prevented from approving its own requests.
5. **No Real Secret / Key Collection:** The Credential Guardian stores synthetic credential *metadata* only (ID, scope, status, version, short-lived expiry) — never raw passwords, real bank tokens, or real crypto private keys.

## 2. Four-Tier Risk Model
| Tier | Permitted Action Scope | Execution Rule |
|---|---|---|
| **LOW** | Read-only local triage (`summarize_inbox`, `schedule_reminder`, `extract_action_items`) | Auto-executed locally (`cloud_bytes_sent = 0`) |
| **MEDIUM** | Reversible local preparation (`draft_email_reply`, `prepare_calendar_invite`) | Auto-executed under `PERSONAL`/`GUARDIAN`; **staged for human approval** under `BUSINESS`/`SOVEREIGN_ENTERPRISE` |
| **HIGH** | External actions, transfers, external file shares, or any unregistered tool | Mandatory persistent human approval bound to `SHA-256(ActionSpec)` |
| **CRITICAL** | Policy changes, credential export, or detected attacks | Attacks are **hard-blocked**; privileged ops require human approval + `strong_auth_verified=True` |

## 3. Approval Cryptographic Binding & Replay Defense (Fix S-01)
Every pending ticket computes a domain-separated SHA-256 digest:
```text
action_digest = SHA-256("SAFDO_AEGIS_ONE_ACTION_V1|" + canonical_json(
  tool, args, target_resource, amount, currency, recipient, agent_id, requester_id, target_external
))
```
- **Single-Use Atomic Consumption:** `BEGIN IMMEDIATE` + `UPDATE ... WHERE approval_id = ? AND status = 'PENDING_OWNER_APPROVAL'`. Any second approval attempt returns `ok: False` (`Approval replay blocked`).
- **Pre-Execution Revalidation:** Passing the execution-time `ActionSpec` detects any material change in amount, recipient, tool, or resource and marks the ticket `INVALIDATED_ACTION_MUTATED`.

## 4. Tamper-Evident Audit & Signed Checkpoints (Fix S-05)
- **What is protected:** Every event is linked via `SHA-256(ts|event_type|risk_tier|actor|payload_json|prev_hash)` with strict sequential `seq` gap checks.
- **Ed25519 Signed Checkpoints:** Local Ed25519 key (`chmod 600`, git-ignored `*.key`) signs `(checkpoint_id, created_at, head_seq, event_count, head_hash, nonce)`.
- **Honest Immutability Statement:** An ordinary local SQLite hash chain is **tamper-evident, NOT immutable**. Deleting rows or rewriting the DB is caught whenever verified against stored or **externally exported signed checkpoints** (`export_evidence_bundle()`).

## 5. Known Limitations (Remaining for Sessions 3–5)
- Paraphrased / obfuscated prompt injection defense (`S-03`) is scheduled for **Session 3** (`core/prompt_defender.py`).
- API authentication, agent identity registry, and Agent Kill Switch (`S-04`) are scheduled for **Session 3**.
- Banking beneficiary fraud & Crypto Guardian (`S-06`) are scheduled for **Session 4**.
