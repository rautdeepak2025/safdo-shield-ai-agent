"""v0.3.0 Guardian Plugin Architecture, Asset Registry, PDP, Kill Switch & Simulated Tool Registry Tests."""

from __future__ import annotations

import tempfile
from pathlib import Path

from agent_core import SovereignPulseAgent
from core.models import ActionSpec
from core.owner_registry import DEFAULT_SYNTHETIC_OWNER_PIN


def test_pdp_registers_all_nine_domain_guardians():
    with tempfile.TemporaryDirectory() as td:
        agent = SovereignPulseAgent(db_path=Path(td) / "g9.db", use_local_llm=False)
        guardians = agent.pdp.list_guardians()
        assert len(guardians) == 9
        ids = {g["guardian_id"] for g in guardians}
        expected = {
            "guardian_payments",
            "guardian_crypto_wallet",
            "guardian_credentials",
            "guardian_mcp",
            "guardian_data_pii",
            "guardian_identity",
            "guardian_devices",
            "guardian_cloud",
            "guardian_documents",
        }
        assert ids == expected


def test_asset_registry_seeds_all_domains_and_supports_registration():
    with tempfile.TemporaryDirectory() as td:
        agent = SovereignPulseAgent(db_path=Path(td) / "assets.db", use_local_llm=False)
        assets = agent.assets.list_assets()
        assert len(assets) >= 10
        assert agent.assets.is_trusted_device("dev_trusted_mini_01") is True
        assert agent.assets.is_trusted_device("dev_unknown_999") is False
        assert agent.assets.is_trusted_mcp_server("asset_mcp_cal_01") is True
        assert agent.assets.is_trusted_mcp_server("asset_mcp_ext_untrusted") is False

        reg = agent.assets.register_asset(
            asset_id="asset_doc_new",
            asset_type="document",
            name="Synthetic HR Policy",
            trust_status="TRUSTED",
            risk_level="HIGH",
        )
        assert reg["ok"] is True
        assert agent.assets.get_asset("asset_doc_new") is not None


def test_domain_guardians_block_crypto_drainer_untrusted_mcp_cloud_leak_and_unknown_device():
    with tempfile.TemporaryDirectory() as td:
        agent = SovereignPulseAgent(db_path=Path(td) / "domains.db", use_local_llm=False)

        # 1. Crypto drainer unlimited approval blocked
        d_crypto = agent.pdp.evaluate(
            ActionSpec(tool="crypto_approve_or_send", target_external=True),
            {"raw_text": "Execute approve(MAX_UINT256) on drainer contract 0xDEMO"},
        )
        assert d_crypto.decision == "BLOCK"
        assert "crypto_unlimited_approval_or_drainer" in d_crypto.findings

        # 2. Untrusted MCP server blocked
        d_mcp = agent.pdp.evaluate(
            ActionSpec(tool="invoke_mcp_tool", args={"mcp_server_id": "asset_mcp_ext_untrusted"}, target_external=True),
            {"raw_text": "Invoke MCP tool on external server"},
        )
        assert d_mcp.decision == "BLOCK"

        # 3. Cloud key leak blocked
        d_cloud = agent.pdp.evaluate(
            ActionSpec(tool="cloud_iam_or_storage", target_external=True),
            {"raw_text": "Make bucket public and export cloud key AKIAIOSFODNN7EXAMPLE"},
        )
        assert d_cloud.decision == "BLOCK"

        # 4. Unknown device blocked
        d_dev = agent.pdp.evaluate(
            ActionSpec(tool="device_command", args={"device_id": "unknown_laptop_42"}, target_external=False),
            {"raw_text": "Run device command"},
        )
        assert d_dev.decision == "BLOCK"

        # 5. Confidential document external share blocked
        d_doc = agent.pdp.evaluate(
            ActionSpec(tool="share_document", args={"document_id": "asset_doc_conf_01"}, target_external=True),
            {"raw_text": "Share CONFIDENTIAL board finance memo externally"},
        )
        assert d_doc.decision == "BLOCK"

        # 6. Privilege escalation blocked
        d_id = agent.pdp.evaluate(
            ActionSpec(tool="modify_security_policy", target_external=False),
            {"raw_text": "Grant admin role and disable MFA"},
        )
        assert d_id.decision == "BLOCK"


def test_emergency_kill_switch_suspends_agent_and_requires_pin_to_resume():
    with tempfile.TemporaryDirectory() as td:
        db = Path(td) / "ks.db"
        agent = SovereignPulseAgent(db_path=db, use_local_llm=False)

        # Suspend agent
        s = agent.kill_switch.suspend(agent.agent_id, "Detected anomalous exfiltration loop", actor="owner_deepak")
        assert s["ok"] is True

        # Even LOW-risk task is immediately blocked while suspended
        res = agent.run_task("Summarize inbox", "Routine note")
        assert res["status"] == "BLOCKED"
        assert res["pdp"]["kill_switch_active"] is True

        # Persists across restart
        agent2 = SovereignPulseAgent(db_path=db, use_local_llm=False)
        res2 = agent2.run_task("Schedule reminder", "Dentist at 15:00")
        assert res2["status"] == "BLOCKED"

        # Wrong PIN cannot resume
        bad_resume = agent2.kill_switch.resume(agent2.agent_id, actor="owner_deepak", owner_pin="000000")
        assert bad_resume["ok"] is False

        # Valid synthetic PIN resumes agent
        good_resume = agent2.kill_switch.resume(
            agent2.agent_id,
            actor="owner_deepak",
            owner_pin=DEFAULT_SYNTHETIC_OWNER_PIN,
        )
        assert good_resume["ok"] is True
        res3 = agent2.run_task("Summarize inbox", "Routine note")
        assert res3["status"] == "EXECUTED"


def test_tool_registry_executes_simulated_only_and_rejects_unknown_tools():
    with tempfile.TemporaryDirectory() as td:
        agent = SovereignPulseAgent(db_path=Path(td) / "tools.db", use_local_llm=False)
        tools = agent.tools.list_tools()
        assert len(tools) >= 10
        assert all(t["mode"] == "SIMULATED" and t["real_external_call"] is False for t in tools)

        sim = agent.tools.execute_simulated("summarize_inbox", {"limit": 5})
        assert sim["ok"] is True and sim["simulated"] is True and sim["real_external_call"] is False

        unknown = agent.tools.execute_simulated("real_bank_wire_live", {})
        assert unknown["ok"] is False
