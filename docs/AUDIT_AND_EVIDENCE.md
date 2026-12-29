# Audit and Evidence

**Safdo Shield AI — Agentic Security & Trust Guardian**

Diagram: `diagrams/05_audit_hash_chain_and_checkpoints`

## 1. Why evidence matters

When an agent acts, the owner needs to answer later: *What did it try to do? What did the guardian decide? Who approved it? Was anything changed afterwards?* Safdo Shield AI records each step in a log designed so that changes can be detected.

## 2. What is recorded

| Event | Examples |
|---|---|
| Request received | Owner goal, redacted context summary |
| Redaction | Types of secrets or personal data masked (never the values) |
| Guardian findings | Which guardian, which rule, severity |
| Decision | ALLOW, REQUIRE APPROVAL, BLOCK, with reason |
| Approval lifecycle | Ticket created, approved, rejected, expired, replay blocked, invalidated by change |
| Strong auth | PIN required, failed, verified (planned) |
| Kill switch | Activated, released (planned) |
| Execution | Simulated execution result and outcome check |

## 3. Hash chain

Each audit event stores:
- sequence number
- timestamp
- event type, risk tier, actor
- payload (scrubbed of secrets)
- hash of the previous event
- its own hash: `SHA-256(timestamp | event type | risk tier | actor | payload | previous hash)`

Verification walks the chain, recomputes each hash and checks sequence numbers. Editing an event, or deleting an event in the middle, breaks the chain.

Status: IMPLEMENTED AND TESTED for in-place edits and middle deletions.

## 4. Signed checkpoints

A checkpoint records the head of the chain (sequence number, event count, head hash) and is signed with an Ed25519 key.

- **Why:** a hash chain alone cannot show that the newest events were deleted, because the remaining chain is still consistent. A checkpoint taken earlier shows how long the chain was.
- **Automatic checkpoints:** a checkpoint is created automatically after each append. Status: PLANNED (v0.2). At baseline, checkpoints were created only manually, and normal runs created none.
- **Pinned public key:** verification uses a public key kept outside the audit database, so an attacker who edits the database cannot also swap the key. Status: PLANNED (v0.2). At baseline, the checkpoint public key was stored in the same database, and a probe showed that deleting the newest rows together with the stored checkpoints passed verification.

## 5. Evidence export

An evidence bundle can be exported with the events, checkpoints and public key, so a third party can verify it independently. Status: export function IMPLEMENTED BUT NOT FULLY VALIDATED (recursive scrubbing of exports IMPLEMENTED AND TESTED; no export endpoint in the demo API at baseline).

## 6. Secret protection in the log

Payloads are scrubbed recursively before they are written, and again on export, so secrets that appear in goals, context or errors are not stored in clear text. Status: IMPLEMENTED AND TESTED for the covered formats; some formats were missed by redaction at baseline (see `DATA_PRIVACY_AND_SYNTHETIC_DATA.md`).

## 7. Honest statement

The audit log is **tamper-evident, not immutable**. A local SQLite database can be edited by someone with access to the machine. The hash chain, sequence checks and signed checkpoints make such edits detectable, especially when checkpoints are kept or exported outside the database. True tamper resistance would require an external append-only store, which is future work.

## 8. How a judge can check

1. Run a few scenarios in the demo.
2. Open the audit view and run verification: the chain should report valid.
3. Use the demo's tamper control (if present in the final build) to alter a record, and verify again: the chain should report the break.
4. Export the evidence bundle and check the checkpoint signature.

Exact buttons depend on the v0.4 control centre and v0.5 judge demo.
