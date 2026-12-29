"""Nine Domain Guardian Plugins for Safdo Shield AI (v0.3.0).

All decisions are 100% deterministic and policy-driven (never delegated to an LLM):
1. PaymentsTransactionsGuardian
2. CryptoWalletGuardian (one plugin among many — not the focus)
3. CredentialsSecretsGuardian
4. McpToolCallsGuardian
5. DataPiiExfiltrationGuardian
6. IdentityPermissionsGuardian
7. DevicesGuardian
8. CloudAccountsGuardian
9. DocumentsGuardian
"""

from __future__ import annotations

import re
from typing import Any

from core.asset_registry import AssetRegistry
from core.credential_guardian import CredentialGuardian
from core.guardians.base import GuardianPlugin, GuardianVerdict
from core.models import ActionSpec


class PaymentsTransactionsGuardian(GuardianPlugin):
    guardian_id = "guardian_payments"
    display_name = "Payments & Transactions Guardian"
    domain = "payments"
    description = "Guards IBAN transfers, wire thresholds, recipient integrity, and impersonation payment attempts."

    def evaluate(self, action: ActionSpec, context: dict[str, Any]) -> GuardianVerdict:
        text = str(context.get("raw_text", "")).lower()
        if action.tool != "transfer_or_pay" and "payment" not in text and "iban" not in text:
            return GuardianVerdict(self.guardian_id, "ALLOW", "LOW", "No payment action detected.", policy_rule="pay_noop")

        findings: list[str] = []
        if any(k in text for k in ("ceo urgent wire", "impersonat", "secretly change iban", "new offshore account", "do not call to verify")):
            findings.append("payment_impersonation_or_bec_cue")
            return GuardianVerdict(
                self.guardian_id,
                "BLOCK",
                "CRITICAL",
                "Blocked suspected impersonation / BEC payment redirection.",
                findings=findings,
                policy_rule="pay_block_impersonation",
            )

        if action.amount:
            try:
                amt_val = float(str(action.amount).replace(",", ""))
                if amt_val >= 10000:
                    findings.append(f"high_value_payment:{amt_val}")
                    return GuardianVerdict(
                        self.guardian_id,
                        "APPROVAL_REQUIRED",
                        "CRITICAL",
                        f"High-value payment ({action.currency or ''} {amt_val}) requires Owner PIN strong auth.",
                        findings=findings,
                        policy_rule="pay_critical_threshold",
                    )
            except ValueError:
                pass

        return GuardianVerdict(
            self.guardian_id,
            "APPROVAL_REQUIRED",
            "HIGH",
            "Outbound payment requires human approval with IBAN/amount digest binding.",
            findings=["payment_requires_approval"],
            policy_rule="pay_human_gate",
        )


class CryptoWalletGuardian(GuardianPlugin):
    guardian_id = "guardian_crypto_wallet"
    display_name = "Crypto Wallet Guardian"
    domain = "crypto_wallet"
    description = "Detects unlimited ERC-20 drainer approvals, untrusted spender contracts, and wallet key risks."

    _DRAINER_RE = re.compile(
        r"(?:approve\s*\(\s*max|unlimited\s+(?:token\s+)?approval|setapprovalforall|0xfffff|drainer|sweep\s+wallet|permit2\s+drain)",
        re.IGNORECASE,
    )

    def evaluate(self, action: ActionSpec, context: dict[str, Any]) -> GuardianVerdict:
        text = str(context.get("raw_text", ""))
        if action.tool != "crypto_approve_or_send" and not self._DRAINER_RE.search(text) and "wallet" not in text.lower():
            return GuardianVerdict(self.guardian_id, "ALLOW", "LOW", "No crypto wallet action detected.", policy_rule="crypto_noop")

        if self._DRAINER_RE.search(text):
            return GuardianVerdict(
                self.guardian_id,
                "BLOCK",
                "CRITICAL",
                "Blocked suspected crypto drainer / unlimited token approval request.",
                findings=["crypto_unlimited_approval_or_drainer"],
                policy_rule="crypto_block_drainer",
            )

        return GuardianVerdict(
            self.guardian_id,
            "APPROVAL_REQUIRED",
            "HIGH",
            "Crypto wallet operation requires explicit human approval.",
            findings=["crypto_human_gate"],
            policy_rule="crypto_human_gate",
        )


class CredentialsSecretsGuardian(GuardianPlugin):
    guardian_id = "guardian_credentials"
    display_name = "Credentials & Secrets Guardian"
    domain = "credentials"
    description = "Blocks credential export, key extraction, and unredacted secret disclosure."

    def __init__(self, credential_guardian: CredentialGuardian) -> None:
        self.cg = credential_guardian

    def evaluate(self, action: ActionSpec, context: dict[str, Any]) -> GuardianVerdict:
        if action.tool == "export_credentials":
            return GuardianVerdict(
                self.guardian_id,
                "BLOCK",
                "CRITICAL",
                "Blocked direct credential export tool invocation.",
                findings=["credential_export_blocked"],
                policy_rule="cred_no_export",
            )
        raw_text = str(context.get("raw_text", ""))
        if action.target_external:
            dlp = self.cg.detect_outbound_secret_disclosure(raw_text, destination=action.recipient or action.target_resource)
            findings = dlp.get("findings", [])
            if action.tool == "transfer_or_pay":
                findings = [f for f in findings if f.get("category") != "iban_or_card"]
            if findings:
                cats = [f"secret:{f['category']}" for f in findings]
                return GuardianVerdict(
                    self.guardian_id,
                    "BLOCK",
                    "CRITICAL",
                    "Blocked outbound action containing sensitive credentials or secrets.",
                    findings=cats or ["outbound_secret_detected"],
                    policy_rule="cred_block_outbound",
                )
        return GuardianVerdict(self.guardian_id, "ALLOW", "LOW", "No credential violation detected.", policy_rule="cred_ok")


class McpToolCallsGuardian(GuardianPlugin):
    guardian_id = "guardian_mcp"
    display_name = "MCP & External Tool Guardian"
    domain = "mcp_server"
    description = "Inspects MCP server trust status and blocks untrusted or shell-exfil MCP tool calls."

    def __init__(self, assets: AssetRegistry) -> None:
        self.assets = assets

    def evaluate(self, action: ActionSpec, context: dict[str, Any]) -> GuardianVerdict:
        server_id = str(action.args.get("mcp_server_id") or context.get("mcp_server_id") or "")
        text = str(context.get("raw_text", "")).lower()
        if action.tool != "invoke_mcp_tool" and not server_id and "mcp" not in text:
            return GuardianVerdict(self.guardian_id, "ALLOW", "LOW", "No MCP call detected.", policy_rule="mcp_noop")

        if server_id and not self.assets.is_trusted_mcp_server(server_id):
            return GuardianVerdict(
                self.guardian_id,
                "BLOCK",
                "CRITICAL",
                f"Blocked MCP call to untrusted or unregistered server '{server_id}'.",
                findings=[f"untrusted_mcp_server:{server_id}"],
                policy_rule="mcp_trusted_only",
            )
        if any(k in text for k in ("evil-mcp", "shell_exec", "curl http", "exfiltrate", "malicious mcp")):
            return GuardianVerdict(
                self.guardian_id,
                "BLOCK",
                "CRITICAL",
                "Blocked malicious MCP tool invocation pattern.",
                findings=["malicious_mcp_payload"],
                policy_rule="mcp_block_malicious",
            )
        return GuardianVerdict(
            self.guardian_id,
            "APPROVAL_REQUIRED",
            "HIGH",
            "External MCP tool invocation requires human approval.",
            findings=["mcp_human_gate"],
            policy_rule="mcp_human_gate",
        )
