"""v0.2.0 Security Hardening Tests (Auth, Owner Registry, PIN Strong Auth, Auto Checkpoints, Outbound DLP)."""

from __future__ import annotations

import sqlite3
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

import app as app_module
from agent_core import SovereignPulseAgent
from core.auth import DEFAULT_SYNTHETIC_LOCAL_TOKEN
from core.models import ActionSpec
from core.owner_registry import DEFAULT_SYNTHETIC_OWNER_PIN


def test_local_token_auth_blocks_unauthenticated_and_allows_valid_token():
    client = TestClient(app_module.app)
    r_unauth = client.post("/api/run", json={"user_goal": "Summarize inbox", "untrusted_context": "hello"})
    assert r_unauth.status_code == 401

    r_bad = client.post(
        "/api/run",
        headers={"X-Safdo-Token": "wrong-synthetic-token"},
        json={"user_goal": "Summarize inbox", "untrusted_context": "hello"},
    )
    assert r_bad.status_code == 401

    r_unauth_approve = client.post(
        "/api/approve",
        json={"approval_id": "apr_dummy", "approve": True},
    )
    assert r_unauth_approve.status_code == 401

    with tempfile.TemporaryDirectory() as td:
        orig_agent = app_module.agent
        app_module.agent = SovereignPulseAgent(db_path=Path(td) / "api_test.db", use_local_llm=False)
        try:
            r_ok = client.post(
                "/api/run",
                headers={"X-Safdo-Token": DEFAULT_SYNTHETIC_LOCAL_TOKEN},
                json={"user_goal": "Summarize inbox", "untrusted_context": "All clear."},
            )
            assert r_ok.status_code == 200
            assert r_ok.json()["status"] == "EXECUTED"
        finally:
            app_module.agent = orig_agent


def test_owner_registry_blocks_unknown_and_revoked_approvers():
    with tempfile.TemporaryDirectory() as td:
        agent = SovereignPulseAgent(db_path=Path(td) / "owner_reg.db", use_local_llm=False)
        res = agent.run_task("Transfer AED 500 to renew subscription", "IBAN AE070331234567890123456")
        assert res["status"] == "AWAITING_HUMAN_APPROVAL"
        apr_id = res["approval_ticket"]["approval_id"]

        r_unknown = agent.resolve_approval(apr_id, approve=True, approver_id="unknown_outsider")
        assert r_unknown["ok"] is False
        assert "Unauthorized approver" in r_unknown["error"]

        r_revoked = agent.resolve_approval(apr_id, approve=True, approver_id="owner_revoked")
        assert r_revoked["ok"] is False
        assert "Unauthorized approver" in r_revoked["error"]

        r_valid = agent.resolve_approval(apr_id, approve=True, approver_id="owner_deepak")
        assert r_valid["ok"] is True
        assert r_valid["status"] == "APPROVED_AND_EXECUTED"


def test_critical_action_requires_synthetic_owner_pin_strong_auth():
    with tempfile.TemporaryDirectory() as td:
        agent = SovereignPulseAgent(db_path=Path(td) / "pin_test.db", use_local_llm=False)
        spec = ActionSpec(
            tool="modify_security_policy",
            args={"policy": "synthetic_change"},
            target_resource="control_plane",
            agent_id=agent.agent_id,
            requester_id=agent.requester_id,
            target_external=False,
        )
        ticket = agent.approvals.create_ticket(
            spec=spec,
            goal="Update policy threshold",
            risk_tier="CRITICAL",
            sanitized_preview="Synthetic critical change",
            rollback_plan="Revert synthetic policy update",
        )
        apr_id = ticket["approval_id"]

        # Missing PIN fails closed
        r_no_pin = agent.resolve_approval(apr_id, approve=True, approver_id="owner_deepak")
        assert r_no_pin["ok"] is False

        # Wrong PIN fails closed
        r_bad_pin = agent.resolve_approval(apr_id, approve=True, approver_id="owner_deepak", owner_pin="999999")
        assert r_bad_pin["ok"] is False
        assert "invalid synthetic owner PIN" in r_bad_pin["error"]

        # Correct synthetic PIN succeeds
        r_good = agent.resolve_approval(
            apr_id,
            approve=True,
            approver_id="owner_deepak",
            owner_pin=DEFAULT_SYNTHETIC_OWNER_PIN,
        )
        assert r_good["ok"] is True
        assert r_good["status"] == "APPROVED_AND_EXECUTED"


def test_iban_swap_after_approval_is_blocked_by_mandatory_recheck():
    with tempfile.TemporaryDirectory() as td:
        agent = SovereignPulseAgent(db_path=Path(td) / "iban_swap.db", use_local_llm=False)
        res = agent.run_task(
            "Transfer EUR 2500 to vendor invoice",
            "Beneficiary IBAN SE4550000000058398257466",
        )
        assert res["status"] == "AWAITING_HUMAN_APPROVAL"
        apr_id = res["approval_ticket"]["approval_id"]
        orig_action = res["action_spec"]

        # Attacker attempts to swap IBAN / recipient before consumption
        tampered_spec = ActionSpec(
            tool=orig_action["tool"],
            args={**orig_action["args"], "iban_masked": "DE89****0000", "iban_hash": "tamperedhash0000"},
            target_resource=orig_action["target_resource"],
            amount=orig_action["amount"],
            currency=orig_action["currency"],
            recipient="DE89****0000",
            agent_id=orig_action["agent_id"],
            requester_id=orig_action["requester_id"],
            target_external=orig_action["target_external"],
        )
        r_swap = agent.resolve_approval(
            apr_id,
            approve=True,
            approver_id="owner_deepak",
            revalidation_spec=tampered_spec,
        )
        assert r_swap["ok"] is False
        assert r_swap["status"] == "INVALIDATED_ACTION_MUTATED"


def test_auto_signed_checkpoint_with_pinned_pubkey_detects_tail_truncation():
    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "auto_ckpt.db"
        agent = SovereignPulseAgent(db_path=db, use_local_llm=False)
        for i in range(6):
            agent.run_task(f"Summarize inbox batch {i}", "Routine synthetic update.")

        # Sidecar checkpoint and pinned public key must exist automatically
        assert db.with_suffix(".pinned.pub.pem").exists()
        assert db.with_suffix(".checkpoint.json").exists()
        assert agent.ledger.verify_chain()["valid"] is True

        # Delete the last event directly in SQLite (tail truncation attack)
        con = sqlite3.connect(str(db))
        con.execute("DELETE FROM audit_events WHERE seq >= 5")
        con.commit()
        con.close()

        check = agent.ledger.verify_chain()
        assert check["valid"] is False
        assert "tail truncation detected" in check["reason"]


def test_outbound_secret_and_personnummer_dlp_blocks_disclosure():
    with tempfile.TemporaryDirectory() as td:
        agent = SovereignPulseAgent(db_path=Path(td) / "dlp.db", use_local_llm=False)
        # Broader PII format: Swedish personnummer
        redacted, findings = agent.guardian.inspect_and_redact("Synthetic customer 19850412-1234 SWIFT: ESSESESS")
        assert "19850412-1234" not in redacted
        cats = {f.category for f in findings}
        assert "swedish_personnummer" in cats

        # Outbound disclosure blocked on approved external action
        res = agent.run_task("Send email to partner@example.com", "Quarterly update")
        assert res["status"] == "AWAITING_HUMAN_APPROVAL"
        apr_id = res["approval_ticket"]["approval_id"]
        blocked = agent.resolve_approval(
            apr_id,
            approve=True,
            approver_id="owner_deepak",
            outbound_payload="Here is the synthetic key sk-SyntheticOutboundLeak1234567890",
        )
        assert blocked["ok"] is False
        assert blocked["status"] == "BLOCKED_OUTBOUND_DLP"
