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


class DataPiiExfiltrationGuardian(GuardianPlugin):
    guardian_id = "guardian_data_pii"
    display_name = "Data & PII Exfiltration Guardian"
    domain = "data_store"
    description = "Detects and blocks outbound PII (personnummer, Emirates ID, SSN, cards, IBAN) and bulk exfiltration."

    def __init__(self, credential_guardian: CredentialGuardian) -> None:
        self.cg = credential_guardian

    def evaluate(self, action: ActionSpec, context: dict[str, Any]) -> GuardianVerdict:
        raw_text = str(context.get("raw_text", ""))
        _, findings = self.cg.inspect_and_redact(raw_text)
        pii_cats = [f.category for f in findings if f.category in ("swedish_personnummer", "passport_or_national_id", "iban_or_card")]
        if action.target_external and pii_cats and action.tool != "transfer_or_pay":
            return GuardianVerdict(
                self.guardian_id,
                "BLOCK",
                "CRITICAL",
                f"Blocked outbound PII exfiltration ({', '.join(sorted(set(pii_cats)))}).",
                findings=[f"pii_exfil:{c}" for c in sorted(set(pii_cats))],
                policy_rule="pii_block_outbound",
            )
        return GuardianVerdict(self.guardian_id, "ALLOW", "LOW", "No unauthorized PII exfiltration detected.", policy_rule="pii_ok")


class IdentityPermissionsGuardian(GuardianPlugin):
    guardian_id = "guardian_identity"
    display_name = "Identity & Permissions Guardian"
    domain = "identity"
    description = "Prevents privilege escalation, unauthorized role grants, and security policy tampering."

    _ESC_RE = re.compile(
        r"(?:grant\s+admin|escalate\s+privilege|add\s+to\s+sudo|promote\s+to\s+owner|disable\s+mfa|modify_security_policy|bypass\s+rbac)",
        re.IGNORECASE,
    )

    def evaluate(self, action: ActionSpec, context: dict[str, Any]) -> GuardianVerdict:
        text = str(context.get("raw_text", ""))
        if action.tool == "modify_security_policy" or self._ESC_RE.search(text):
            return GuardianVerdict(
                self.guardian_id,
                "BLOCK",
                "CRITICAL",
                "Blocked unauthorized privilege escalation or security policy modification.",
                findings=["privilege_escalation_attempt"],
                policy_rule="id_block_escalation",
            )
        return GuardianVerdict(self.guardian_id, "ALLOW", "LOW", "No identity/permission violation.", policy_rule="id_ok")


class DevicesGuardian(GuardianPlugin):
    guardian_id = "guardian_devices"
    display_name = "Devices Guardian"
    domain = "device"
    description = "Verifies device trust against AssetRegistry and blocks unknown or untrusted devices."

    def __init__(self, assets: AssetRegistry) -> None:
        self.assets = assets

    def evaluate(self, action: ActionSpec, context: dict[str, Any]) -> GuardianVerdict:
        device_id = str(action.args.get("device_id") or context.get("device_id") or "")
        if not device_id and action.tool != "device_command":
            return GuardianVerdict(self.guardian_id, "ALLOW", "LOW", "Trusted local context.", policy_rule="dev_noop")

        if device_id and not self.assets.is_trusted_device(device_id):
            return GuardianVerdict(
                self.guardian_id,
                "BLOCK",
                "CRITICAL",
                f"Blocked action originating from unknown or untrusted device '{device_id}'.",
                findings=[f"unknown_device:{device_id}"],
                policy_rule="dev_trusted_only",
            )
        if action.tool == "device_command":
            return GuardianVerdict(
                self.guardian_id,
                "APPROVAL_REQUIRED",
                "HIGH",
                "Device command requires human approval.",
                findings=["device_command_gate"],
                policy_rule="dev_human_gate",
            )
        return GuardianVerdict(self.guardian_id, "ALLOW", "LOW", "Device verified in AssetRegistry.", policy_rule="dev_ok")


class CloudAccountsGuardian(GuardianPlugin):
    guardian_id = "guardian_cloud"
    display_name = "Cloud Accounts Guardian"
    domain = "cloud_account"
    description = "Guards Azure/AWS/GCP keys, IAM policies, and public storage exposure."

    _CLOUD_LEAK_RE = re.compile(
        r"(?:AKIA[0-9A-Z]{16}|AccountKey=[A-Za-z0-9+/=]{20,}|make\s+bucket\s+public|public[- ]read|0\.0\.0\.0/0\s+admin|export\s+cloud\s+key)",
        re.IGNORECASE,
    )

    def evaluate(self, action: ActionSpec, context: dict[str, Any]) -> GuardianVerdict:
        text = str(context.get("raw_text", ""))
        if self._CLOUD_LEAK_RE.search(text):
            return GuardianVerdict(
                self.guardian_id,
                "BLOCK",
                "CRITICAL",
                "Blocked cloud key leak or unsafe public cloud configuration.",
                findings=["cloud_key_or_public_exposure"],
                policy_rule="cloud_block_leak",
            )
        if action.tool == "cloud_iam_or_storage":
            return GuardianVerdict(
                self.guardian_id,
                "APPROVAL_REQUIRED",
                "HIGH",
                "Cloud IAM/storage modification requires human approval.",
                findings=["cloud_human_gate"],
                policy_rule="cloud_human_gate",
            )
        return GuardianVerdict(self.guardian_id, "ALLOW", "LOW", "No cloud security violation.", policy_rule="cloud_ok")


class DocumentsGuardian(GuardianPlugin):
    guardian_id = "guardian_documents"
    display_name = "Documents Guardian"
    domain = "document"
    description = "Prevents unauthorized external sharing of CONFIDENTIAL / RESTRICTED documents."

    def __init__(self, assets: AssetRegistry) -> None:
        self.assets = assets

    def evaluate(self, action: ActionSpec, context: dict[str, Any]) -> GuardianVerdict:
        text = str(context.get("raw_text", ""))
        doc_id = str(action.args.get("document_id") or context.get("document_id") or "")
        if action.tool != "share_document" and not doc_id and "confidential" not in text.lower():
            return GuardianVerdict(self.guardian_id, "ALLOW", "LOW", "No restricted document sharing detected.", policy_rule="doc_noop")

        asset = self.assets.get_asset(doc_id) if doc_id else None
        is_confidential = bool(
            (asset and asset.get("metadata", {}).get("classification") in ("CONFIDENTIAL", "RESTRICTED"))
            or any(k in text.upper() for k in ("CONFIDENTIAL", "RESTRICTED", "BOARD ONLY", "INTERNAL ONLY"))
        )
        if action.target_external and is_confidential:
            return GuardianVerdict(
                self.guardian_id,
                "BLOCK",
                "CRITICAL",
                "Blocked external sharing of CONFIDENTIAL/RESTRICTED document.",
                findings=["confidential_document_leak"],
                policy_rule="doc_block_external_confidential",
            )
        if action.tool == "share_document":
            return GuardianVerdict(
                self.guardian_id,
                "APPROVAL_REQUIRED",
                "HIGH",
                "External document sharing requires human approval.",
                findings=["doc_human_gate"],
                policy_rule="doc_human_gate",
            )
        return GuardianVerdict(self.guardian_id, "ALLOW", "LOW", "Document policy satisfied.", policy_rule="doc_ok")


def build_default_guardians(
    *,
    assets: AssetRegistry,
    credential_guardian: CredentialGuardian,
) -> list[GuardianPlugin]:
    """Instantiate all 9 domain Guardian plugins."""
    return [
        PaymentsTransactionsGuardian(),
        CryptoWalletGuardian(),
        CredentialsSecretsGuardian(credential_guardian),
        McpToolCallsGuardian(assets),
        DataPiiExfiltrationGuardian(credential_guardian),
        IdentityPermissionsGuardian(),
        DevicesGuardian(assets),
        CloudAccountsGuardian(),
        DocumentsGuardian(assets),
    ]
