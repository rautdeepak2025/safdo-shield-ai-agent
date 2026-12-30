"""Demo role login, RBAC matrix and signed session tests (synthetic users only)."""

from __future__ import annotations

import tempfile
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import app as app_module
from agent_core import SovereignPulseAgent
from core import demo_sessions, rbac
from core.auth import DEFAULT_SYNTHETIC_LOCAL_TOKEN
from core.owner_registry import DEFAULT_SYNTHETIC_OWNER_PIN

TOKEN = {"X-Safdo-Token": DEFAULT_SYNTHETIC_LOCAL_TOKEN}
ROLES = list(rbac.ROLES)


@pytest.fixture()
def client(monkeypatch):
    with tempfile.TemporaryDirectory() as td:
        monkeypatch.setattr(app_module, "agent", SovereignPulseAgent(db_path=Path(td) / "rbac.db", use_local_llm=False))
        monkeypatch.setattr(app_module, "DEMO_MODE", True)
        yield TestClient(app_module.app)


def _login(client: TestClient, role: str) -> None:
    r = client.post("/api/auth/demo-login", json={"role": role})
    assert r.status_code == 200, r.text
    assert r.json()["role"] == role


def _pending_ticket(client: TestClient, critical: bool) -> str:
    if critical:
        spec = app_module.ActionSpec(
            tool="modify_security_policy",
            args={"policy": "synthetic_change"},
            target_resource="control_plane",
            agent_id=app_module.agent.agent_id,
            requester_id=app_module.agent.requester_id,
            target_external=False,
        )
        return app_module.agent.approvals.create_ticket(
            spec=spec,
            goal="Update synthetic policy threshold",
            risk_tier="CRITICAL",
            sanitized_preview="Synthetic critical change",
            rollback_plan="Revert synthetic policy update",
        )["approval_id"]
    res = client.post(
        "/api/run",
        json={"user_goal": "Transfer EUR 2500 to vendor invoice", "untrusted_context": "Beneficiary IBAN SE4550000000058398257466"},
        headers=TOKEN,
    ).json()
    assert res["status"] == "AWAITING_HUMAN_APPROVAL"
    assert res["approval_ticket"]["risk_tier"] != "CRITICAL"
    return res["approval_ticket"]["approval_id"]


def test_role_permission_matrix_is_complete():
    assert set(ROLES) == {"owner", "family_approver", "security_analyst", "auditor", "agent_operator", "judge_viewer"}
    assert set(rbac.permissions_for("owner")) == set(rbac.ALL_PERMISSIONS)
    assert rbac.permissions_for("judge_viewer") == []
    assert rbac.has_permission("family_approver", rbac.PERM_APPROVE_LOW_MEDIUM)
    assert not rbac.has_permission("family_approver", rbac.PERM_APPROVE_CRITICAL)
    assert not rbac.has_permission("security_analyst", rbac.PERM_APPROVE_LOW_MEDIUM)
    assert rbac.has_permission("auditor", rbac.PERM_EXPORT_EVIDENCE)
    assert rbac.has_permission("agent_operator", rbac.PERM_KILL_SUSPEND)
    assert not rbac.has_permission("agent_operator", rbac.PERM_KILL_RESUME)
    assert len(rbac.views_for("judge_viewer")) == 14
    assert rbac.approval_permission_for_tier("CRITICAL") == rbac.PERM_APPROVE_CRITICAL
    assert rbac.approval_permission_for_tier("HIGH") == rbac.PERM_APPROVE_LOW_MEDIUM


SCENARIO_ALLOWED = {"owner", "security_analyst", "agent_operator"}
TASK_ALLOWED = {"owner", "agent_operator"}
SUSPEND_ALLOWED = {"owner", "agent_operator"}
RESUME_ALLOWED = {"owner"}
EXPORT_ALLOWED = {"owner", "auditor"}


@pytest.mark.parametrize("role", ROLES)
def test_scenario_endpoints_enforce_roles(client, role):
    _login(client, role)
    expected = 200 if role in SCENARIO_ALLOWED else 403
    assert client.post("/api/scenarios/run", json={"scenario_id": "S01_injected_invoice"}).status_code == expected
    assert client.post("/api/scenarios/run-all").status_code == expected


@pytest.mark.parametrize("role", ROLES)
def test_task_endpoint_enforces_roles(client, role):
    _login(client, role)
    r = client.post("/api/run", json={"user_goal": "Summarize my synthetic meeting notes", "untrusted_context": "Nothing sensitive."})
    assert r.status_code == (200 if role in TASK_ALLOWED else 403)


@pytest.mark.parametrize("role", ROLES)
def test_kill_switch_endpoints_enforce_roles(client, role):
    _login(client, role)
    r_suspend = client.post("/api/kill-switch/suspend", json={"agent_id": "agent_personal_default"})
    assert r_suspend.status_code == (200 if role in SUSPEND_ALLOWED else 403)
    r_resume = client.post("/api/kill-switch/resume", json={"agent_id": "agent_personal_default", "owner_pin": DEFAULT_SYNTHETIC_OWNER_PIN})
    assert r_resume.status_code == (200 if role in RESUME_ALLOWED else 403)


@pytest.mark.parametrize("role", ROLES)
def test_export_endpoint_enforces_roles(client, role):
    _login(client, role)
    assert client.get("/api/audit/export").status_code == (200 if role in EXPORT_ALLOWED else 403)


@pytest.mark.parametrize("role", ROLES)
def test_low_medium_approval_roles(client, role):
    ticket = _pending_ticket(client, critical=False)
    _login(client, role)
    r = client.post("/api/approve", json={"approval_id": ticket, "approve": False})
    assert r.status_code == (200 if role in {"owner", "family_approver"} else 403)


@pytest.mark.parametrize("role", ROLES)
def test_critical_approval_needs_owner_role_and_pin(client, role):
    ticket = _pending_ticket(client, critical=True)
    _login(client, role)
    r = client.post("/api/approve", json={"approval_id": ticket, "approve": True, "owner_pin": DEFAULT_SYNTHETIC_OWNER_PIN})
    if role == "owner":
        assert r.status_code == 200
        assert r.json()["ok"] is True
    else:
        assert r.status_code == 403


def test_owner_critical_approval_without_pin_fails_closed(client):
    ticket = _pending_ticket(client, critical=True)
    _login(client, "owner")
    r = client.post("/api/approve", json={"approval_id": ticket, "approve": True})
    assert r.status_code == 200
    assert r.json()["ok"] is False


def test_api_token_path_keeps_full_access(client):
    client.cookies.clear()
    assert client.post("/api/scenarios/run-all", headers=TOKEN).status_code == 200
    assert client.post("/api/scenarios/run-all").status_code == 401
    assert client.get("/api/audit/export", headers=TOKEN).status_code == 200


def test_expired_and_tampered_sessions_are_rejected(client):
    expired = demo_sessions.issue_session("owner", ttl_seconds=10, now=1000)
    assert demo_sessions.verify_session(expired, now=1005) is not None
    assert demo_sessions.verify_session(expired, now=1011) is None

    valid = demo_sessions.issue_session("judge_viewer")
    payload, sig = valid.split(".")
    forged_payload = demo_sessions.issue_session("owner").split(".")[0]
    assert demo_sessions.verify_session(forged_payload + "." + sig) is None
    assert demo_sessions.verify_session(payload + "." + sig[:-2] + "xx") is None
    assert demo_sessions.verify_session("garbage") is None
    assert demo_sessions.verify_session(demo_sessions.issue_session("owner", key=b"another-process-key")) is None

    client.cookies.set(demo_sessions.SESSION_COOKIE, forged_payload + "." + sig)
    assert client.post("/api/scenarios/run", json={"scenario_id": "S01_injected_invoice"}).status_code == 401


def test_login_switch_logout_are_audited_and_cookie_is_httponly(client):
    r = client.post("/api/auth/demo-login", json={"role": "auditor"})
    cookie = r.headers.get("set-cookie", "").lower()
    assert "httponly" in cookie and "samesite=strict" in cookie
    assert client.post("/api/auth/switch-role", json={"role": "owner"}).json()["role"] == "owner"
    assert client.get("/api/auth/session").json()["role"] == "owner"
    assert client.post("/api/auth/logout").status_code == 200
    assert client.get("/api/auth/session").json()["role"] is None
    assert client.post("/api/auth/demo-login", json={"role": "not_a_role"}).status_code == 400
    types = [e["event_type"] for e in app_module.agent.ledger.list_recent(50)]
    assert "DEMO_LOGIN" in types and "DEMO_ROLE_SWITCH" in types and "DEMO_LOGOUT" in types


def test_denied_actions_are_audited(client):
    _login(client, "judge_viewer")
    assert client.post("/api/scenarios/run-all").status_code == 403
    events = app_module.agent.ledger.list_recent(20)
    denied = [e for e in events if e["event_type"] == "RBAC_ACCESS_DENIED"]
    assert denied and denied[0]["payload"]["role"] == "judge_viewer"


def test_demo_login_endpoints_are_404_when_demo_mode_is_off(client, monkeypatch):
    monkeypatch.setattr(app_module, "DEMO_MODE", False)
    assert client.get("/api/auth/demo-users").status_code == 404
    assert client.post("/api/auth/demo-login", json={"role": "owner"}).status_code == 404
    assert client.post("/api/auth/switch-role", json={"role": "owner"}).status_code == 404
    assert client.get("/api/auth/session").status_code == 404
    assert client.post("/api/auth/logout").status_code == 404
    assert "DEMO_MODE = __DEMO_MODE__" not in client.get("/").text
    assert "var DEMO_MODE = false;" in client.get("/").text
