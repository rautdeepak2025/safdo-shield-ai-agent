# Human Oversight and Approvals

**Safdo Shield AI — Agentic Security & Trust Guardian**

Diagram: `diagrams/04_approval_binding_and_strong_auth`

## 1. Principle

Agents can prepare actions. **People decide the sensitive ones.** Safdo Shield AI makes that decision meaningful: the owner sees exactly what will happen, and the approval is valid only for that exact action.

## 2. When a human is asked

| Situation | Oversight |
|---|---|
| Low-risk local action (summarise, remind) | None; runs automatically |
| Local draft | Automatic in personal profiles; staged in stricter profiles |
| Payment or bank transfer | Human approval |
| External email or document share | Human approval |
| Unknown tool | Human approval (fail closed) |
| Credential export or security policy change | Human approval plus owner strong-auth PIN |
| Detected attack | Blocked; recorded; owner informed |

## 3. Anatomy of an approval

An approval ticket stores:
- the proposed tool and its arguments (redacted)
- the target resource
- amount and currency
- recipient (and IBAN for bank transfers, once binding is added)
- the requesting agent and requester
- risk tier
- a plain-language preview and rollback note
- expiry time
- status

The ticket is bound to an **action digest**: a SHA-256 hash over the canonical action details. If any bound detail changes, the digest no longer matches.

## 4. Approval properties

| Property | What it means | Status at baseline |
|---|---|---|
| Persistent | Tickets survive a restart (SQLite) | IMPLEMENTED AND TESTED |
| Bound to the action | Approval covers one exact action digest | IMPLEMENTED AND TESTED |
| Bound to recipient and IBAN | Recipient and IBAN taken from the action context and included in the binding | PLANNED (v0.2); recipient was not extracted from context at baseline |
| Single-use | An approval cannot be replayed | IMPLEMENTED AND TESTED |
| Time-limited | Expired tickets are refused | IMPLEMENTED AND TESTED |
| Mandatory re-check before execution | The action is compared again just before it runs; any change invalidates the approval | PLANNED (v0.2); re-check exists but only runs when the caller asks for it |
| Separation of duties | An agent cannot approve its own request | IMPLEMENTED BUT NOT FULLY VALIDATED (agent-prefixed IDs refused; approver identity not authenticated) |
| Authenticated approver | Only the authenticated owner can approve | PLANNED (v0.2), local API token |
| Strong auth for CRITICAL | Owner PIN required | PLANNED (v0.2) |

## 5. The IBAN-swap case

1. The agent prepares a payment to supplier IBAN **A**.
2. The owner reviews the preview showing recipient and IBAN **A**, and approves.
3. Before execution, the IBAN is changed to **B** (for example by injected content or a manipulated invoice).
4. The mandatory re-check compares the current action with the approved digest.
5. The digests differ, so the approval is **invalidated**. The payment does not run, and the change is recorded in the audit log.
6. A new approval is needed, showing IBAN **B** clearly.

Target behaviour for v0.2. At baseline, the re-check was optional and the recipient was not bound from context.

## 6. Owner strong authentication (PIN)

For CRITICAL actions, approval alone is not enough. The owner must also enter a PIN.

- Missing PIN: rejected.
- Wrong PIN: rejected.
- Correct PIN: approved, and the strong-auth event is recorded.

The prototype uses a **synthetic demo PIN**. It is not a production authentication system, and it is labelled as a demo mechanism.

## 7. What the owner sees

The approval preview is written for a person, not a developer:
- what the agent wants to do
- who receives it (recipient, IBAN or address)
- how much, and in which currency
- why the guardian paused it
- what happens if approved
- how to reject

## 8. Emergency stop

The kill switch stops all agent actions at once. It is designed to persist across restarts, so a stopped agent stays stopped until the owner releases it. Status: PLANNED (v0.3).

## 9. Oversight limits

- Human approval helps only if the preview is clear and truthful. Previews are generated from the bound action details, not from the model's description.
- People can approve by mistake. Binding, re-checks, strong auth for critical actions and the audit trail reduce the damage and make it visible.

## 10. Roles and demo login

Status: IMPLEMENTED AND TESTED.

When the app runs with `DEMO_MODE=1`, the control centre opens with a login screen that lists six synthetic demo users. Each has a one-click "Sign in as ..." button and no password. Demo users, synthetic only.

| Role | Can do | Cannot do |
|---|---|---|
| Owner | Everything, including CRITICAL approvals with the owner PIN and the kill switch | Nothing restricted |
| Family member / Approver | Approve or reject LOW and MEDIUM requests | Approve CRITICAL |
| Security analyst | View incidents and red-team results, run scenarios | Approve payments or any approval |
| Auditor | Read the audit ledger and checkpoints, export evidence | Change anything |
| Agent operator | Run tasks and scenarios, suspend the kill switch | Approvals, resume the kill switch |
| Judge (read-only viewer) | See all 12 views | Change or run anything |

Permissions are enforced on the server for every mutating endpoint (`core/rbac.py`), not only by hiding buttons. A forbidden action returns HTTP 403 and is written to the audit ledger. Sessions are short-lived (30 minutes), HMAC-signed with a random per-process key, and stored in an HttpOnly, SameSite=Strict cookie. Logins, role switches, logouts and denied actions are recorded in the audit ledger. With `DEMO_MODE` off, the demo login endpoints return 404. The existing `X-Safdo-Token` path keeps full local access for the API and tests.
