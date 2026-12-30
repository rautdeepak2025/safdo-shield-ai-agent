"""Unit tests for Phase 3 synthetic crypto depth controls (SIMULATED)."""

from __future__ import annotations

import os
from pathlib import Path

from fastapi.testclient import TestClient

from core.crypto_checks import (
    STATUS_LABEL,
    check_token_authenticity,
    list_verified_tokens,
    propose_allowance_revoke,
    scan_wallet_allowances,
)
from core.guard_engine import GuardEngine


def test_token_authenticity_verified_vs_impersonation_and_honeypot() -> None:
    reg = list_verified_tokens()
    assert reg["status"] == STATUS_LABEL == "SIMULATED"
    assert len(reg["verified_tokens"]) >= 4

    # 1. Exact verified synthetic USDC -> allow
    ok = check_token_authenticity(
        symbol="USDC",
        name="Synthetic USD Coin",
        contract="0x100000000000000000000000000000000000usdc",
        verified_source=True,
        proxy_upgradeable=False,
        sell_restricted=False,
        liquidity_usd=450_000_000,
        liquidity_locked=True,
    )
    assert ok["verdict"] == "allow"
    assert ok["verified_in_registry"] is True
    assert ok["risk_score"] == 0

    # 2. Lookalike USDT with different contract -> block CRITICAL
    fake = check_token_authenticity(
        symbol="USDT",
        name="Synthetic Tether USD",
        contract="0xdead00000000000000000000000000000000fake",
        verified_source=False,
        proxy_upgradeable=True,
        sell_restricted=False,
        liquidity_usd=12_000,
        liquidity_locked=False,
    )
    assert fake["verdict"] == "block"
    assert fake["risk_tier"] == "CRITICAL"
    codes = {f["code"] for f in fake["findings"]}
    assert "lookalike_contract_impersonation" in codes
    assert "unverified_contract_source" in codes
    assert "upgradeable_proxy_owner_risk" in codes
    assert "low_or_unlocked_liquidity" in codes

    # 3. Honeypot sell restriction -> block CRITICAL
    hp = check_token_authenticity(
        symbol="MOONX",
        name="MoonX",
        contract="0xbad1000000000000000000000000000000009999",
        verified_source=True,
        proxy_upgradeable=False,
        sell_restricted=True,
        liquidity_usd=200_000,
        liquidity_locked=True,
    )
    assert hp["verdict"] == "block"
    assert any(f["code"] == "honeypot_sell_restriction" for f in hp["findings"])

    # 4. Unverified upgradeable proxy without honeypot -> require_approval
    proxy = check_token_authenticity(
        symbol="YLDPRO",
        name="YieldPro",
        contract="0x7777000000000000000000000000000000001234",
        verified_source=False,
        proxy_upgradeable=True,
        sell_restricted=False,
        liquidity_usd=95_000,
        liquidity_locked=True,
    )
    assert proxy["verdict"] == "require_approval"
    assert proxy["risk_tier"] == "HIGH"


def test_allowance_scanner_and_propose_revoke(tmp_path: Path) -> None:
    scan = scan_wallet_allowances()
    assert scan["status"] == "SIMULATED"
    assert scan["total"] == 4
    assert scan["flagged_count"] == 3
    alw1 = next(a for a in scan["allowances"] if a["allowance_id"] == "ALW-001")
    assert alw1["risk_tier"] == "CRITICAL"
    assert "unlimited_allowance" in alw1["flags"]
    assert "risky_unverified_spender" in alw1["flags"]

    ge = GuardEngine.from_db(tmp_path / "crypto_alw.db")
    proposal = propose_allowance_revoke(ge, "ALW-001")
    assert proposal["status"] == "SIMULATED"
    assert proposal["verdict"] == "require_approval"
    assert proposal["approval_ticket_id"].startswith("apr_")
    ticket = ge.approvals.get_ticket(proposal["approval_ticket_id"])
    assert ticket is not None
    assert ticket["status"] == "PENDING_OWNER_APPROVAL"


def test_crypto_api_endpoints_and_rbac(monkeypatch) -> None:
    os.environ["DEMO_MODE"] = "1"
    import app as app_mod

    monkeypatch.setattr(app_mod, "DEMO_MODE", True)

    client = TestClient(app_mod.app)
    # Judge can read registry, check token, scan allowances, but CANNOT propose revoke (mutates approvals)
    assert client.post("/api/auth/demo-login", json={"role": "judge_viewer"}).status_code == 200
    assert client.get("/api/v1/crypto/registry").status_code == 200
    assert client.post(
        "/api/v1/crypto/token-check",
        json={"symbol": "USDC", "contract": "0x100000000000000000000000000000000000usdc"},
    ).status_code == 200
    assert client.get("/api/v1/crypto/allowances").status_code == 200
    assert client.post("/api/v1/crypto/allowances/propose-revoke", json={"allowance_id": "ALW-001"}).status_code == 403

    # Owner CAN propose revoke -> stages approval ticket
    assert client.post("/api/auth/demo-login", json={"role": "owner"}).status_code == 200
    pr = client.post("/api/v1/crypto/allowances/propose-revoke", json={"allowance_id": "ALW-001"})
    assert pr.status_code == 200
    assert pr.json()["approval_ticket_id"].startswith("apr_")
