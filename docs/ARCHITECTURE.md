# ARCHITECTURE — SAFDO AEGIS ONE

**Version:** `0.2.0-session2` (Incremental Evolution from SovereignPulse v0.1)  
**Design Principle:** Preserve working local foundations while separating AI planning from deterministic security governance.

---

## 1. High-Level Platform Architecture

```mermaid
flowchart TB
    USR["Human Owner / Operator"]
    UI["Web Security Console & Intelligence Assistant"]
    API["FastAPI Control Layer (127.0.0.1)"]

    subgraph AGENT["Agent Core (Untrusted Proposal Generator)"]
        PLAN["Local Ollama Planner + Deterministic Fallback"]
        REG["Tool Registry & Agent Identity (Session 3)"]
    end

    subgraph SCP["Independent Security Control Plane (Deterministic)"]
        PROF["Profile Entitlements (4 Tiers) — TESTED"]
        CRED["Credential & PII Guardian (15+ Classes) — TESTED"]
        OBS["Security Observer & Risk Matrix — TESTED"]
        PID["Layered Prompt Injection & Exfiltration Defender — Session 3"]
        MCP["MCP Security Scanner — Session 3"]
        FIN["Banking / Financial Guardian — Session 4"]
        CRP["Crypto Guardian (Safdo Shield Engine) — Session 4"]
    end

    APR["Action-Bound Approval Engine (SQLite, Single-Use, Replay-Proof) — TESTED"]
    AUD["Audit & Evidence Engine (SHA-256 Chain + Ed25519 Signed Checkpoints) — TESTED"]
    EXEC["Restricted Local Sandbox Executor"]

    USR --> UI --> API
    API --> CRED
    CRED -->|Redacted Goal + Context| PLAN
    PLAN -->|Proposed ActionSpec| SCP
    SCP -->|BLOCK / CRITICAL THREAT| AUD
    SCP -->|HIGH / CRITICAL / Profile Restricted| APR
    USR -->|Authenticated Approver| APR
    APR -->|Revalidated Action Digest| EXEC
    SCP -->|Permitted LOW/MEDIUM| EXEC
    EXEC --> AUD
```

---

## 2. AI Agent Execution Lifecycle (Session 2 Implemented Flow)

```mermaid
sequenceDiagram
    participant U as Owner / Input Source
    participant C as CredentialGuardian
    participant P as Local Planner (Ollama / Fallback)
    participant S as SecurityObserver + ProfilePolicy
    participant A as ApprovalEngine (SQLite)
    participant L as AuditEngine (SHA-256 + Ed25519)

    U->>C: user_goal + untrusted_context
    C-->>P: sanitized_goal + redacted_context (0 raw secrets)
    P-->>S: ActionSpec (tool, resource, amount, recipient)
    S->>S: Evaluate raw input + tool risk + profile max_auto_risk
    alt Prompt Injection / Policy Violation
        S->>L: SECURITY_BLOCK (recursively scrubbed)
        S-->>U: BLOCKED
    else HIGH / CRITICAL / Restricted by Profile
        S->>A: Stage persistent ticket bound to SHA-256(ActionSpec)
        A->>L: APPROVAL_REQUESTED
        A-->>U: AWAITING_HUMAN_APPROVAL (approval_id + digest + rollback)
        U->>A: resolve_and_consume(approver_id, approve, revalidation_spec)
        A->>A: Check single-use, separation of duties, TTL, digest match
        A->>L: HUMAN_APPROVED_EXECUTION / APPROVAL_DENIED_OR_INVALID
    else Permitted LOW / MEDIUM
        S->>L: AUTO_EXECUTED (cloud_bytes_sent=0)
        S-->>U: EXECUTED
    end
```

---

## 3. Security Control & Approval Replay-Defense Flow

```mermaid
flowchart LR
    REQ["Approval Request (approval_id, approver_id, revalidation_spec)"]
    T1{"Ticket Exists & Status == PENDING?"}
    T2{"approver_id != agent_id?"}
    T3{"now <= expires_at?"}
    T4{"SHA-256(revalidation_spec) == action_digest?"}
    T5{"CRITICAL => strong_auth_verified?"}
    COMMIT["Atomic SQLite UPDATE (Single-Use Consumed)"]
    FAIL["FAIL CLOSED + Log APPROVAL_DENIED_OR_INVALID"]

    REQ --> T1
    T1 -->|No (Replay!)| FAIL
    T1 -->|Yes| T2
    T2 -->|No (Self-Approval!)| FAIL
    T2 -->|Yes| T3
    T3 -->|No (Expired!)| FAIL
    T3 -->|Yes| T4
    T4 -->|No (Action Mutated!)| FAIL
    T4 -->|Yes| T5
    T5 -->|No| FAIL
    T5 -->|Yes| COMMIT
```

---

## 4. Module Responsibility Matrix (Session 2 Status)
| Module | Responsibility | Maturity Status |
|---|---|---|
| `core/branding.py` | Centralized `SAFDO AEGIS ONE` naming & owner metadata | **IMPLEMENTED AND TESTED** |
| `core/models.py` | Typed `RiskTier`, `ProfileTier`, `TrustLevel`, `ActionSpec`, `CredentialFinding` | **IMPLEMENTED AND TESTED** |
| `core/profiles.py` | Immutable 4-tier profile entitlements (`PERSONAL` → `SOVEREIGN_ENTERPRISE`) | **IMPLEMENTED AND TESTED** |
| `core/credential_guardian.py` | 15+ secret/PII redactors, recursive log/error scrubber, synthetic rotation/revocation | **IMPLEMENTED AND TESTED** |
| `core/approval_engine.py` | SQLite single-use action-bound approvals, replay prevention, SoD, pre-exec revalidation | **IMPLEMENTED AND TESTED** |
| `core/audit_engine.py` | SHA-256 hash chain, monotonic sequence check, Ed25519 signed checkpoints, tail-truncation detection | **IMPLEMENTED AND TESTED** |
| `agent_core.py`, `security_observer.py`, `audit_ledger.py` | Backwards-compatible facades delegating to `core/` | **IMPLEMENTED AND TESTED** |
| `core/prompt_defender.py`, `core/mcp_scanner.py` | Layered injection defense & MCP security inspection | **PLANNED (Session 3)** |
| `core/financial_guardian.py`, `core/crypto_guardian.py` | Banking fraud & Safdo Crypto Shield simulations | **PLANNED (Session 4)** |
| `ui/dashboard.html`, `core/intelligence_assistant.py` | Multi-view security console & grounded Q&A chatbot | **PLANNED (Session 5)** |
