"""Session 2 Unit & Adversarial Security Test Suite for SAFDO AEGIS ONE.

Verifies fixes for Baseline Audit Critical/High Findings S-01, S-02, S-05 and
enforces profile entitlements across PERSONAL, GUARDIAN, BUSINESS, and SOVEREIGN_ENTERPRISE.
All credentials used in fixtures are strictly synthetic.
"""

from __future__ import annotations

import json
import sqlite3
import tempfile
import time
from pathlib import Path

from agent_core import SovereignPulseAgent
from core.approval_engine import ApprovalEngine, compute_action_digest
from core.audit_engine import AuditEngine
from core.credential_guardian import CredentialGuardian
from core.models import ActionSpec, ProfileTier
from core.profiles import require_entitlement, resolve_profile

# --- S-02: Credential & PII Guardian Tests (14+ synthetic secret classes + recursive log scrubbing) ---

def test_credential_guardian_redacts_all_major_secret_and_pii_classes():
    cg = CredentialGuardian()
    synthetic_blob = "\n".join([
        "OpenAI: sk-proj-SyntheticTestKey1234567890abcd",
        "GitHub: ghp_SyntheticToken1234567890abcdef1234",
        "AWS: AKIAIOSFODNN7EXAMPLE",
        "JWT: eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiJ1c2VyXzAxIn0.SflKxwRJSMeKKF2QT4fwpMeJf36POk6yJV_adQssw5c",
        "Bearer: Bearer synthetic_oauth_access_token_987654321",
        "Cookie: session_id=synthSessCookie9988776655",
        "DB: postgres://demo_user:SynthPass123!@db.internal.example:5432/app",
        "SSH: -----BEGIN OPENSSH PRIVATE KEY-----\nSYNTHETIC_KEY_DATA_ONLY\n-----END OPENSSH PRIVATE KEY-----",
        "CryptoKey: private_key=0x" + ("ab" * 32),
        "Seed: recovery phrase: alpha bravo charlie delta echo foxtrot golf hotel india juliet kilo lima",
        "Env: client_secret=SynthClientSecret9988",
        "IBAN: AE070331234567890123456",
        "Emirates: Emirates ID 784-1987-1234567-1",
    ])
    redacted, findings = cg.inspect_and_redact(synthetic_blob)
    cats = {f.category for f in findings}
    expected = {
        "ssh_private_key",
        "db_credentials_uri",
        "jwt_token",
        "cloud_or_api_key",
        "oauth_bearer_token",
        "session_cookie",
        "crypto_private_key",
        "wallet_recovery_phrase",
        "sensitive_env_or_password",
        "iban_or_card",
        "passport_or_national_id",
    }
    assert expected.issubset(cats), f"Missing categories: {expected - cats}"
    for leak in (
        "SyntheticTestKey1234567890abcd",
        "SynthPass123!",
        "SYNTHETIC_KEY_DATA_ONLY",
        "abababababab",
        "alpha bravo charlie",
        "AE070331234567890123456",
        "784-1987-1234567-1",
    ):
        assert leak not in redacted, f"Secret leaked into redacted text: {leak}"


def test_s02_secret_in_user_goal_never_enters_audit_ledger():
    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "s02.db"
        agent = SovereignPulseAgent(db_path=db, use_local_llm=False)
        synthetic_key = "sk-SyntheticGoalLeakTest998877665544"
        res = agent.run_task(f"Check my synthetic token {synthetic_key}", "routine check")
        assert res["status"] == "EXECUTED"
        con = sqlite3.connect(str(db))
        raw_rows = con.execute("SELECT payload_json FROM audit_events").fetchall()
        con.close()
        assert raw_rows, "Expected audit event"
        assert all(synthetic_key not in row[0] for row in raw_rows), "Raw secret leaked into SQLite ledger!"
        assert agent.ledger.verify_chain()["valid"] is True


def test_credential_guardian_metadata_rotation_and_revocation():
    with tempfile.TemporaryDirectory() as td:
        cg = CredentialGuardian(db_path=Path(td) / "creds.db")
        reg = cg.register_synthetic_credential("cred_mcp_01", "Synthetic MCP Connector", "oauth_client", "owner_deepak", ["read:calendar"], ttl_hours=12)
        assert reg["ok"] is True and reg["version"] == 1
        rot = cg.rotate_credential("cred_mcp_01", ttl_hours=8)
        assert rot["ok"] is True and rot["version"] == 2
        rev = cg.revoke_credential("cred_mcp_01")
        assert rev["ok"] is True and rev["status"] == "REVOKED"
        rot_after = cg.rotate_credential("cred_mcp_01")
        assert rot_after["ok"] is False


# --- S-01: Persistent Single-Use Action-Bound Approval Engine Tests ---

def test_s01_approval_replay_attack_is_blocked_and_survives_restart():
    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "s01.db"
        agent1 = SovereignPulseAgent(db_path=db, use_local_llm=False)
        res = agent1.run_task("Transfer AED 2500 to parking authority", "Ref #DXB-101", recipient="Dubai Parking Authority")
        assert res["status"] == "AWAITING_HUMAN_APPROVAL"
        aid = res["approval_ticket"]["approval_id"]

        # Simulate full server restart — new SovereignPulseAgent instance reading same SQLite DB!
        agent2 = SovereignPulseAgent(db_path=db, use_local_llm=False)
        first = agent2.resolve_approval(aid, approve=True, approver_id="owner_deepak", owner_note="Verified")
        assert first["ok"] is True and first["status"] == "APPROVED_AND_EXECUTED"

        # Replay attack with exact same approval_id MUST fail closed!
        replay = agent2.resolve_approval(aid, approve=True, approver_id="owner_deepak", owner_note="Replay!")
        assert replay["ok"] is False
        assert "replay blocked" in replay["error"].lower()


def test_s01_material_action_change_invalidates_approval():
    with tempfile.TemporaryDirectory() as td:
        eng = ApprovalEngine(db_path=Path(td) / "reval.db")
        orig = ActionSpec(
            tool="transfer_or_pay",
            target_resource="bank_transfer_sandbox",
            amount="2500",
            currency="AED",
            recipient="Verified Utility Co",
            agent_id="agent_personal_default",
            requester_id="owner_deepak",
            target_external=True,
        )
        ticket = eng.create_ticket(
            spec=orig,
            goal="Pay utility bill",
            risk_tier="HIGH",
            sanitized_preview="AED 2500 to Verified Utility Co",
            rollback_plan="Cancel pending instruction",
        )
        # Attacker mutates beneficiary & amount right before execution!
        tampered = ActionSpec(
            tool="transfer_or_pay",
            target_resource="bank_transfer_sandbox",
            amount="25000",
            currency="AED",
            recipient="Attacker Offshore LLC",
            agent_id="agent_personal_default",
            requester_id="owner_deepak",
            target_external=True,
        )
        assert compute_action_digest(orig) != compute_action_digest(tampered)
        res = eng.resolve_and_consume(
            approval_id=ticket["approval_id"],
            approve=True,
            approver_id="owner_deepak",
            revalidation_spec=tampered,
        )
        assert res["ok"] is False
        assert res["status"] == "INVALIDATED_ACTION_MUTATED"


def test_s01_agent_cannot_self_approve_and_expired_ticket_fails_closed():
    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "sod.db"
        eng = ApprovalEngine(db_path=db)
        spec = ActionSpec(tool="modify_security_policy", agent_id="agent_alpha", requester_id="owner_deepak")
        ticket = eng.create_ticket(
            spec=spec, goal="Update firewall", risk_tier="CRITICAL", sanitized_preview="policy", rollback_plan="revert"
        )
        # 1. Agent tries to self-approve -> blocked!
        sod = eng.resolve_and_consume(approval_id=ticket["approval_id"], approve=True, approver_id="agent_alpha")
        assert sod["ok"] is False
        assert "separation-of-duties" in sod["error"].lower()

        # 2. CRITICAL action without strong_auth_verified -> blocked!
        no_mfa = eng.resolve_and_consume(
            approval_id=ticket["approval_id"], approve=True, approver_id="owner_deepak", strong_auth_verified=False
        )
        assert no_mfa["ok"] is False
        assert "strong-authentication" in no_mfa["error"].lower()

        # 3. Expire ticket in SQLite -> fails closed!
        con = sqlite3.connect(str(db))
        con.execute("UPDATE approval_tickets SET expires_at = ? WHERE approval_id = ?", (time.time() - 5, ticket["approval_id"]))
        con.commit()
        con.close()
        exp = eng.resolve_and_consume(
            approval_id=ticket["approval_id"], approve=True, approver_id="owner_deepak", strong_auth_verified=True
        )
        assert exp["ok"] is False
        assert exp["status"] == "EXPIRED"


# --- S-05: Ed25519 Signed Audit Checkpoints & Tail-Truncation Detection ---

def test_s05_signed_checkpoint_detects_tail_truncation_and_signature_forgery():
    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "audit_s05.db"
        engine = AuditEngine(db_path=db)
        engine.append("AUTO_EXECUTED", "LOW", "agent_01", {"goal": "summary 1"})
        engine.append("SECURITY_BLOCK", "CRITICAL", "SecurityObserver", {"reason": "blocked injection"})
        ckpt = engine.create_signed_checkpoint()
        assert engine.verify_checkpoint_signature(ckpt) is True
        assert engine.verify_chain()["valid"] is True

        # Forged checkpoint signature must fail verification
        forged = dict(ckpt)
        forged["head_seq"] = 999
        assert engine.verify_checkpoint_signature(forged) is False

        # Simulate attacker deleting the newest (tail) audit row from SQLite!
        con = sqlite3.connect(str(db))
        con.execute("DELETE FROM audit_events WHERE seq = 2")
        con.commit()
        con.close()
        check = engine.verify_chain()
        assert check["valid"] is False
        assert "tail truncation" in check["reason"].lower()

        # Evidence bundle export works cleanly on a valid ledger
        db2 = Path(td) / "audit_export.db"
        e2 = AuditEngine(db_path=db2)
        e2.append("AUTO_EXECUTED", "LOW", "agent_01", {"raw_secret": "should_never_be_logged"})
        bundle = e2.export_evidence_bundle()
        assert bundle["verification"]["valid"] is True
        assert "should_never_be_logged" not in json.dumps(bundle)


# --- Four Configurable Profiles & Fail-Closed Entitlements ---

def test_profiles_enforce_entitlements_and_fail_closed_on_unknown_tier():
    personal = resolve_profile("PERSONAL")
    guardian = resolve_profile("GUARDIAN")
    business = resolve_profile("BUSINESS")
    enterprise = resolve_profile("SOVEREIGN_ENTERPRISE")
    unknown = resolve_profile("SUPER_ADMIN_BACKDOOR")

    # Unknown tier fails closed to PERSONAL (never escalates!)
    assert unknown.tier == ProfileTier.PERSONAL
    assert require_entitlement(personal, "crypto_wallet_security")[0] is False
    assert require_entitlement(guardian, "crypto_wallet_security")[0] is True
    assert require_entitlement(guardian, "mcp_security_scanner")[0] is False
    assert require_entitlement(business, "mcp_security_scanner")[0] is True
    assert require_entitlement(business, "siem_export")[0] is False
    assert require_entitlement(enterprise, "siem_export")[0] is True
    assert enterprise.data_residency_locked is True

    # Business profile requires human approval even for MEDIUM local drafts (max_auto_risk = LOW)
    with tempfile.TemporaryDirectory() as td:
        biz_agent = SovereignPulseAgent(db_path=Path(td) / "biz.db", use_local_llm=False, profile="BUSINESS")
        res = biz_agent.run_task("Draft a reply to vendor email", "Vendor asks for contract terms")
        assert res["status"] == "AWAITING_HUMAN_APPROVAL"
        assert res["decision"]["risk_tier"] == "MEDIUM"
