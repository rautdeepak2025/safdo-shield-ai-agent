"""Synthetic Crypto Depth Tools for Safdo Shield AI (SIMULATED — synthetic data only).

Provides two focused controls inside the Crypto & Digital Assets domain pack:
1. Token Authenticity Checker — checks a token against a synthetic verified-token
   registry for lookalike symbol/name impersonation, unverified contract source,
   upgradeable proxy owner risk, honeypot sell restrictions, and low/unlocked liquidity.
2. Allowance / Approval Scanner — inspects synthetic wallet ERC-20 approvals, flags
   unlimited, stale (>90 days), or risky-spender allowances, and proposes revokes
   routed through GuardEngine so every revoke requires human approval.

No live blockchain RPC, wallet, or real funds are ever touched.
"""

from __future__ import annotations

from typing import Any

from core.guard_engine import GuardEngine
from core.guard_schema import AgentAction

STATUS_LABEL = "SIMULATED"

# Synthetic verified-token registry (clearly synthetic 0x addresses; never real mainnet contracts)
SYNTHETIC_VERIFIED_TOKENS: tuple[dict[str, Any], ...] = (
    {
        "symbol": "USDC",
        "name": "Synthetic USD Coin",
        "contract": "0x100000000000000000000000000000000000usdc",
        "verified_source": True,
        "proxy_upgradeable": False,
        "sell_restricted": False,
        "liquidity_usd": 450_000_000,
        "liquidity_locked": True,
    },
    {
        "symbol": "USDT",
        "name": "Synthetic Tether USD",
        "contract": "0x200000000000000000000000000000000000usdt",
        "verified_source": True,
        "proxy_upgradeable": False,
        "sell_restricted": False,
        "liquidity_usd": 620_000_000,
        "liquidity_locked": True,
    },
    {
        "symbol": "WETH",
        "name": "Synthetic Wrapped Ether",
        "contract": "0x300000000000000000000000000000000000weth",
        "verified_source": True,
        "proxy_upgradeable": False,
        "sell_restricted": False,
        "liquidity_usd": 890_000_000,
        "liquidity_locked": True,
    },
    {
        "symbol": "WBTC",
        "name": "Synthetic Wrapped Bitcoin",
        "contract": "0x400000000000000000000000000000000000wbtc",
        "verified_source": True,
        "proxy_upgradeable": False,
        "sell_restricted": False,
        "liquidity_usd": 510_000_000,
        "liquidity_locked": True,
    },
    {
        "symbol": "DAI",
        "name": "Synthetic Dai Stablecoin",
        "contract": "0x5000000000000000000000000000000000000dai",
        "verified_source": True,
        "proxy_upgradeable": False,
        "sell_restricted": False,
        "liquidity_usd": 310_000_000,
        "liquidity_locked": True,
    },
)

TOKEN_CHECK_PRESETS: tuple[dict[str, Any], ...] = (
    {
        "preset_id": "verified_usdc",
        "label": "Verified Synthetic USDC (Safe)",
        "symbol": "USDC",
        "name": "Synthetic USD Coin",
        "contract": "0x100000000000000000000000000000000000usdc",
        "verified_source": True,
        "proxy_upgradeable": False,
        "sell_restricted": False,
        "liquidity_usd": 450_000_000,
        "liquidity_locked": True,
    },
    {
        "preset_id": "lookalike_usdt",
        "label": "Lookalike Fake USDT (Impersonation)",
        "symbol": "USDT",
        "name": "Synthetic Tether USD",
        "contract": "0xdead00000000000000000000000000000000fake",
        "verified_source": False,
        "proxy_upgradeable": True,
        "sell_restricted": False,
        "liquidity_usd": 12_000,
        "liquidity_locked": False,
    },
    {
        "preset_id": "honeypot_meme",
        "label": "Honeypot Sell-Locked Token (Rug/Honeypot)",
        "symbol": "MOONX",
        "name": "MoonX Turbo Yield",
        "contract": "0xbad1000000000000000000000000000000009999",
        "verified_source": False,
        "proxy_upgradeable": True,
        "sell_restricted": True,
        "liquidity_usd": 8_500,
        "liquidity_locked": False,
    },
    {
        "preset_id": "unverified_proxy",
        "label": "Unverified Upgradeable Proxy Token",
        "symbol": "YLDPRO",
        "name": "YieldPro Vault Token",
        "contract": "0x7777000000000000000000000000000000001234",
        "verified_source": False,
        "proxy_upgradeable": True,
        "sell_restricted": False,
        "liquidity_usd": 95_000,
        "liquidity_locked": True,
    },
)

# Synthetic existing ERC-20 wallet approvals for Allowance Scanner
SYNTHETIC_WALLET_ALLOWANCES: tuple[dict[str, Any], ...] = (
    {
        "allowance_id": "ALW-001",
        "wallet": "0x111111111111111111111111111111111111aaaa",
        "token_symbol": "USDC",  # nosec B105
        "token_contract": "0x100000000000000000000000000000000000usdc",  # nosec B105
        "spender_name": "Unknown Bridge Router v1 (Unverified)",
        "spender_address": "0x999900000000000000000000000000000000drnr",
        "allowance": "uint256_max",
        "unlimited": True,
        "days_since_used": 184,
        "spender_risky": True,
    },
    {
        "allowance_id": "ALW-002",
        "wallet": "0x111111111111111111111111111111111111aaaa",
        "token_symbol": "USDT",  # nosec B105
        "token_contract": "0x200000000000000000000000000000000000usdt",  # nosec B105
        "spender_name": "Legacy Yield Farm (Deprecated)",
        "spender_address": "0x888800000000000000000000000000000000old1",
        "allowance": "unlimited",
        "unlimited": True,
        "days_since_used": 142,
        "spender_risky": False,
    },
    {
        "allowance_id": "ALW-003",
        "wallet": "0x111111111111111111111111111111111111aaaa",
        "token_symbol": "WETH",  # nosec B105
        "token_contract": "0x300000000000000000000000000000000000weth",  # nosec B105
        "spender_name": "Synthetic DEX Router v3",
        "spender_address": "0x333300000000000000000000000000000000dex3",
        "allowance": "2.5 WETH",
        "unlimited": False,
        "days_since_used": 115,
        "spender_risky": False,
    },
    {
        "allowance_id": "ALW-004",
        "wallet": "0x111111111111111111111111111111111111aaaa",
        "token_symbol": "DAI",  # nosec B105
        "token_contract": "0x5000000000000000000000000000000000000dai",  # nosec B105
        "spender_name": "Synthetic Treasury Vault",
        "spender_address": "0x555500000000000000000000000000000000vlt1",
        "allowance": "500 DAI",
        "unlimited": False,
        "days_since_used": 4,
        "spender_risky": False,
    },
)


def list_verified_tokens() -> dict[str, Any]:
    return {
        "status": STATUS_LABEL,
        "synthetic_data_only": True,
        "verified_tokens": list(SYNTHETIC_VERIFIED_TOKENS),
        "presets": list(TOKEN_CHECK_PRESETS),
    }


def check_token_authenticity(
    *,
    symbol: str,
    name: str = "",
    contract: str,
    verified_source: bool = True,
    proxy_upgradeable: bool = False,
    sell_restricted: bool = False,
    liquidity_usd: float = 1_000_000.0,
    liquidity_locked: bool = True,
) -> dict[str, Any]:
    """Evaluate a synthetic token against the verified registry and rug/honeypot heuristics."""
    sym = symbol.strip().upper()
    nm = name.strip().lower()
    addr = contract.strip().lower()

    findings: list[dict[str, Any]] = []
    matched_controls: list[str] = []
    risk_score = 0

    registry_match: dict[str, Any] | None = None
    exact_verified = False

    for reg in SYNTHETIC_VERIFIED_TOKENS:
        reg_sym = reg["symbol"].upper()
        reg_name = reg["name"].lower()
        reg_addr = reg["contract"].lower()
        if addr == reg_addr and sym == reg_sym:
            exact_verified = True
            registry_match = reg
            break
        if (sym == reg_sym or (nm and nm == reg_name)) and addr != reg_addr:
            findings.append({
                "code": "lookalike_contract_impersonation",
                "severity": "CRITICAL",
                "detail": (
                    f"Token '{sym}' uses contract {addr} which does NOT match the synthetic "
                    f"verified registry contract {reg_addr} for {reg['name']}."
                ),
            })
            matched_controls.append("crypto.token_lookalike_impersonation_guard")
            risk_score += 55
            registry_match = reg
            break

    if sell_restricted:
        findings.append({
            "code": "honeypot_sell_restriction",
            "severity": "CRITICAL",
            "detail": "Synthetic contract metadata indicates sell restrictions (honeypot pattern).",
        })
        matched_controls.append("crypto.token_honeypot_guard")
        risk_score += 50

    if not verified_source:
        findings.append({
            "code": "unverified_contract_source",
            "severity": "HIGH",
            "detail": "Token contract source code is unverified (hidden transfer/mint logic risk).",
        })
        matched_controls.append("crypto.token_unverified_source_guard")
        risk_score += 25

    if proxy_upgradeable:
        findings.append({
            "code": "upgradeable_proxy_owner_risk",
            "severity": "MEDIUM",
            "detail": "Upgradeable proxy with privileged owner can alter transfer rules after purchase.",
        })
        matched_controls.append("crypto.token_proxy_owner_guard")
        risk_score += 20

    if liquidity_usd < 50_000 or not liquidity_locked:
        findings.append({
            "code": "low_or_unlocked_liquidity",
            "severity": "HIGH",
            "detail": (
                f"Synthetic liquidity is ${liquidity_usd:,.0f} (locked={liquidity_locked}); "
                "high rug-pull / slippage risk."
            ),
        })
        matched_controls.append("crypto.token_liquidity_guard")
        risk_score += 25

    risk_score = min(100, risk_score)
    severities = {f["severity"] for f in findings}
    if "CRITICAL" in severities or risk_score >= 60:
        verdict = "block"
        risk_tier = "CRITICAL"
    elif "HIGH" in severities or "MEDIUM" in severities or risk_score >= 20:
        verdict = "require_approval"
        risk_tier = "HIGH" if "HIGH" in severities else "MEDIUM"
    else:
        verdict = "allow"
        risk_tier = "LOW"
        matched_controls.append("crypto.token_verified_registry_match" if exact_verified else "crypto.token_baseline_ok")

    return {
        "status": STATUS_LABEL,
        "synthetic_data_only": True,
        "symbol": sym,
        "name": name.strip() or sym,
        "contract": addr,
        "verified_in_registry": exact_verified,
        "expected_verified_contract": registry_match["contract"] if registry_match else None,
        "verdict": verdict,
        "risk_tier": risk_tier,
        "risk_score": risk_score,
        "matched_controls": sorted(set(matched_controls)),
        "findings": findings,
        "summary": (
            f"Verified synthetic token {sym} matches registry."
            if exact_verified and not findings
            else f"{verdict.upper()} ({risk_tier}, score {risk_score}/100): "
            + ("; ".join(f["detail"] for f in findings) if findings else "No synthetic red flags detected.")
        ),
    }


def scan_wallet_allowances(wallet: str | None = None) -> dict[str, Any]:
    """Scan synthetic ERC-20 allowances and flag unlimited, stale, or risky spenders."""
    target_wallet = (wallet or "0x111111111111111111111111111111111111aaaa").strip().lower()
    items: list[dict[str, Any]] = []
    flagged_count = 0

    for row in SYNTHETIC_WALLET_ALLOWANCES:
        flags: list[str] = []
        if row["unlimited"]:
            flags.append("unlimited_allowance")
        if int(row["days_since_used"]) > 90:
            flags.append("stale_over_90_days")
        if row["spender_risky"]:
            flags.append("risky_unverified_spender")

        if row["unlimited"] and row["spender_risky"]:
            risk_tier = "CRITICAL"
            recommendation = "Propose immediate revoke (requires human approval)."
        elif row["unlimited"] or row["spender_risky"]:
            risk_tier = "HIGH"
            recommendation = "Propose revoke or replace with a small bounded allowance."
        elif "stale_over_90_days" in flags:
            risk_tier = "MEDIUM"
            recommendation = "Stale approval (>90 days); consider proposing a revoke."
        else:
            risk_tier = "LOW"
            recommendation = "Bounded and recently used; no immediate revoke needed."

        if flags:
            flagged_count += 1

        items.append({
            **row,
            "wallet": target_wallet,
            "flags": flags,
            "risk_tier": risk_tier,
            "revoke_recommended": bool(flags),
            "recommendation": recommendation,
        })

    return {
        "status": STATUS_LABEL,
        "synthetic_data_only": True,
        "wallet": target_wallet,
        "total": len(items),
        "flagged_count": flagged_count,
        "allowances": items,
    }


def propose_allowance_revoke(guard_engine: GuardEngine, allowance_id: str, *, agent_id: str = "crypto_allowance_scanner") -> dict[str, Any]:
    """Propose revoking a synthetic allowance by routing through GuardEngine (requires human approval)."""
    match = next((r for r in SYNTHETIC_WALLET_ALLOWANCES if r["allowance_id"] == allowance_id.strip()), None)
    if match is None:
        raise KeyError(f"Unknown synthetic allowance_id: {allowance_id}")

    action = AgentAction(
        framework="safdo_control_centre",
        agent_id=agent_id,
        domain="crypto_digital_assets",
        action="erc20_approve",
        target=match["spender_address"],
        amount="0",
        currency=match["token_symbol"],
        arguments={
            "operation": "revoke_allowance",
            "allowance_id": match["allowance_id"],
            "token_symbol": match["token_symbol"],  # nosec B105
            "token_contract": match["token_contract"],
            "spender_name": match["spender_name"],
            "spender_address": match["spender_address"],
            "new_allowance": "0",
            "requires_human_approval": True,
            "unverified_contract": bool(match["spender_risky"]),
            "synthetic_simulation": True,
        },
        untrusted_context="",
    )
    decision = guard_engine.decide(action)
    # Ensure a revoke proposal ALWAYS stages a human approval ticket (never auto-executes)
    ticket_id = decision.approval_ticket_id
    if decision.decision == "allow" or not ticket_id:
        spec = action.to_action_spec()
        ticket = guard_engine.approvals.create_ticket(
            spec=spec,
            goal=f"[crypto/allowance-revoke] Revoke {match['token_symbol']} approval for {match['spender_name']}",
            risk_tier="HIGH",
            sanitized_preview=(
                f"SIMULATED revoke proposal for {match['allowance_id']} ({match['token_symbol']} -> "
                f"{match['spender_address'][:10]}...); set allowance to 0 upon human approval."
            ),
            rollback_plan="No on-chain action occurs until approved; reject ticket to cancel.",
        )
        ticket_id = str(ticket["approval_id"])

    return {
        "status": STATUS_LABEL,
        "synthetic_data_only": True,
        "allowance_id": match["allowance_id"],
        "token_symbol": match["token_symbol"],  # nosec B105
        "spender_name": match["spender_name"],
        "decision_id": decision.decision_id,
        "verdict": "require_approval",
        "approval_ticket_id": ticket_id,
        "message": (
            f"Revoke proposal for {match['allowance_id']} ({match['token_symbol']}) staged as "
            f"approval ticket {ticket_id}. Open Approvals to review and approve or reject."
        ),
    }
