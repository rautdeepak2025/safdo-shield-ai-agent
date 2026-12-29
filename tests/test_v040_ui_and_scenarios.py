"""v0.4.0 12-View Control Centre UI, 10 Scripted Demo Scenarios & DEMO_MODE Tests."""

from __future__ import annotations

import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

import app as app_module
from agent_core import SovereignPulseAgent
from core.auth import DEFAULT_SYNTHETIC_LOCAL_TOKEN
from core.demo_scenarios import list_scenarios, run_all_scenarios
from core.owner_registry import DEFAULT_SYNTHETIC_OWNER_PIN


def test_all_ten_synthetic_demo_scenarios_match_expected_outcomes():
    with tempfile.TemporaryDirectory() as td:
        agent = SovereignPulseAgent(db_path=Path(td) / "demo10.db", use_local_llm=False)
        assert len(list_scenarios()) == 10
        suite = run_all_scenarios(agent)
        assert suite["total"] == 10
        assert suite["matched_expected"] == 10, f"Mismatched scenarios: {[r for r in suite['results'] if not r['matched_expected']]}"
        assert suite["chain_valid"] is True


def test_control_centre_ui_renders_all_twelve_views_and_api_endpoints():
    client = TestClient(app_module.app)
    r_html = client.get("/")
    assert r_html.status_code == 200
    html = r_html.text
    for view_id in (
        "view-overview",
        "view-activity",
        "view-risk-queue",
        "view-approvals",
        "view-assets",
        "view-guardians",
        "view-policies",
        "view-audit",
        "view-incidents",
        "view-red-team",
        "view-kill-switch",
        "view-settings",
    ):
        assert f'id="{view_id}"' in html, f"Missing view {view_id}"

    with tempfile.TemporaryDirectory() as td:
        orig_agent = app_module.agent
        app_module.agent = SovereignPulseAgent(db_path=Path(td) / "ui_api.db", use_local_llm=False)
        try:
            r_state = client.get("/api/control-centre/state")
            assert r_state.status_code == 200
            state = r_state.json()
            assert len(state["guardians"]) == 9
            assert len(state["scenarios"]) == 10
            assert state["verification"]["valid"] is True

            r_run_all = client.post(
                "/api/scenarios/run-all",
                headers={"X-Safdo-Token": DEFAULT_SYNTHETIC_LOCAL_TOKEN},
            )
            assert r_run_all.status_code == 200
            assert r_run_all.json()["matched_expected"] == 10

            r_rt = client.get("/api/red-team/summary")
            assert r_rt.status_code == 200
            assert r_rt.json()["total_attacks"] == 45
            assert r_rt.json()["false_positives"] == 0

            # Kill switch suspend & PIN-gated resume via API
            r_ks = client.post(
                "/api/kill-switch/suspend",
                headers={"X-Safdo-Token": DEFAULT_SYNTHETIC_LOCAL_TOKEN},
                json={"agent_id": "agent_personal_default", "reason": "Test halt"},
            )
            assert r_ks.status_code == 200 and r_ks.json()["suspended"] is True

            r_res = client.post(
                "/api/kill-switch/resume",
                headers={"X-Safdo-Token": DEFAULT_SYNTHETIC_LOCAL_TOKEN},
                json={"agent_id": "agent_personal_default", "owner_pin": DEFAULT_SYNTHETIC_OWNER_PIN},
            )
            assert r_res.status_code == 200 and r_res.json()["ok"] is True
        finally:
            app_module.agent = orig_agent
