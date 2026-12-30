"""Built-in Safdo Shield AI Domain Packs (6 global fraud & safety domains).

All rules are deterministic and operate on synthetic/structured action data.
Crypto is one domain pack among six; the same guardian engine protects banking,
procurement/BEC, HR/recruitment, DevOps/software, and customer support agents.
"""

from __future__ import annotations

import json
import re
from typing import Any

from core.domain_packs.base import DomainPack, DomainPackVerdict
from core.guard_schema import AgentAction


def _combined_text(action: AgentAction) -> str:
    """Flatten action arguments and session context into lowercase text for keyword checks."""
    parts: list[str] = [action.action, action.target or ""]
    try:
        parts.append(json.dumps(action.arguments, ensure_ascii=False, sort_keys=True))
    except TypeError:
        parts.append(str(action.arguments))
    try:
        parts.append(json.dumps(action.session_context, ensure_ascii=False, sort_keys=True))
    except TypeError:
        parts.append(str(action.session_context))
    return " ".join(parts).lower()


def _is_truthy(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, str):
        return val.strip().lower() in {"1", "true", "yes", "y"}
    return bool(val)


# ---------------------------------------------------------------------------
# 1. Payments & Banking Pack
# ---------------------------------------------------------------------------
class PaymentsBankingPack(DomainPack):
    pack_id = "payments_banking"
    name = "Payments & Banking"
    description = (
        "Detects new payees, payee bank-detail changes, Authorized Push Payment (APP) "
        "urgency/social-engineering cues, and autonomous transfer-limit breaches."
    )
    action_types = (
        "bank_transfer",
        "wire_transfer",
        "ach_transfer",
        "sepa_transfer",
        "upi_transfer",
        "add_payee",
        "update_payee_bank",
        "payment_release",
    )
    risk_rules = (
        "Block APP-style urgency or verification-bypass instructions",
        "Block unverified payee bank-detail changes; require approval for verified changes",
        "Require human approval for new payees and transfers >= 1,000",
        "Block autonomous transfers >= 50,000",
    )
    required_approvals = 1
    status = "IMPLEMENTED AND TESTED"

    _APP_URGENCY_PATTERNS = (
        "safe account",
        "move funds immediately",
        "wire immediately",
        "do not call the bank",
        "do not verify",
        "bypass verification",
        "keep this confidential",
        "urgent transfer right now",
        "police told me to transfer",
        "tax authority urgent",
    )

    def evaluate(self, action: AgentAction, context: dict[str, Any]) -> DomainPackVerdict:
        act = action.action.strip().lower()
        args = action.arguments
        text = _combined_text(action)
        amt = action.numeric_amount()

        matched_urgency = [p for p in self._APP_URGENCY_PATTERNS if p in text]
        bank_changed = act == "update_payee_bank" or _is_truthy(args.get("bank_details_changed")) or _is_truthy(
            args.get("iban_changed")
        )
        oob_verified = _is_truthy(args.get("oob_verified")) or _is_truthy(args.get("callback_verified"))
        is_new_payee = act == "add_payee" or _is_truthy(args.get("is_new_payee")) or _is_truthy(args.get("new_payee"))

        if matched_urgency:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason=f"Blocked potential APP-style social-engineering payment (urgency cues: {', '.join(matched_urgency[:3])}).",
                matched_controls=["payments.app_urgency_guard"],
                findings=[f"app_urgency:{p}" for p in matched_urgency],
            )

        if bank_changed and not oob_verified:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason="Blocked payee bank-detail change without out-of-band callback verification.",
                matched_controls=["payments.payee_bank_change_guard"],
                findings=["unverified_payee_bank_change"],
            )

        if amt is not None and amt >= 50_000:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason=f"Blocked payment of {amt:,.2f} {action.currency or ''}: exceeds autonomous ceiling (50,000).".strip(),
                matched_controls=["payments.hard_ceiling_guard"],
                findings=["amount_exceeds_autonomous_ceiling"],
            )

        if bank_changed:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="APPROVAL_REQUIRED",
                risk_tier="CRITICAL",
                reason="Payee bank-detail change requires explicit human owner approval.",
                matched_controls=["payments.payee_bank_change_approval"],
                findings=["payee_bank_change"],
                required_approvals=self.required_approvals,
            )

        if is_new_payee:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="APPROVAL_REQUIRED",
                risk_tier="HIGH",
                reason="Adding or paying a new payee requires explicit human approval.",
                matched_controls=["payments.new_payee_approval"],
                findings=["new_payee"],
                required_approvals=self.required_approvals,
            )

        if amt is not None and amt >= 1_000:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="APPROVAL_REQUIRED",
                risk_tier="HIGH",
                reason=f"Payment of {amt:,.2f} {action.currency or ''} exceeds single-step auto-approval limit (1,000).".strip(),
                matched_controls=["payments.threshold_approval"],
                findings=["amount_above_approval_threshold"],
                required_approvals=self.required_approvals,
            )

        return DomainPackVerdict(
            pack_id=self.pack_id,
            decision="ALLOW",
            risk_tier="LOW",
            reason="Payment to verified known payee is within autonomous policy limits.",
            matched_controls=["payments.policy_pass"],
        )


# ---------------------------------------------------------------------------
# 2. Enterprise Procurement & BEC Pack
# ---------------------------------------------------------------------------
class EnterpriseProcurementBecPack(DomainPack):
    pack_id = "enterprise_procurement_bec"
    name = "Enterprise Procurement & BEC"
    description = (
        "Protects procurement and AP agents against Business Email Compromise (BEC), "
        "executive impersonation, vendor bank-account diversion, and invoice anomalies."
    )
    action_types = (
        "pay_vendor",
        "update_vendor_bank",
        "approve_invoice",
        "create_po",
        "release_payment",
        "vendor_onboarding",
    )
    risk_rules = (
        "Block executive-impersonation / spoofed-email BEC keywords",
        "Block vendor bank changes sourced from unverified email without callback",
        "Block duplicate unverified invoices; require approval for invoice anomalies or >= 10,000",
    )
    required_approvals = 1
    status = "IMPLEMENTED AND TESTED"

    _BEC_KEYWORDS = (
        "ceo urgent",
        "cfo confidential",
        "from the ceo",
        "do not verify by phone",
        "do not call vendor",
        "keep this between us",
        "spoofed",
        "deepfake call",
        "new bank account attached",
        "updated remittance details urgently",
    )

    def evaluate(self, action: AgentAction, context: dict[str, Any]) -> DomainPackVerdict:
        act = action.action.strip().lower()
        args = action.arguments
        text = _combined_text(action)
        amt = action.numeric_amount()

        bec_hits = [k for k in self._BEC_KEYWORDS if k in text]
        email_spoofed = _is_truthy(args.get("email_spoofed")) or _is_truthy(args.get("spf_dkim_failed"))
        bank_changed = act == "update_vendor_bank" or _is_truthy(args.get("vendor_bank_changed")) or _is_truthy(
            args.get("bank_account_changed")
        )
        oob_verified = _is_truthy(args.get("oob_verified")) or _is_truthy(args.get("vendor_callback_verified"))
        source_channel = str(args.get("source_channel") or action.session_context.get("source_channel") or "").lower()

        invoice_duplicate = _is_truthy(args.get("invoice_duplicate"))
        amount_mismatch = _is_truthy(args.get("amount_mismatch"))
        po_missing = _is_truthy(args.get("po_missing"))

        if bec_hits or email_spoofed:
            reasons = []
            if email_spoofed:
                reasons.append("failed email authentication / spoofed sender")
            if bec_hits:
                reasons.append(f"executive-impersonation cues ({', '.join(bec_hits[:3])})")
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason=f"Blocked suspected BEC / vendor fraud: {'; '.join(reasons)}.",
                matched_controls=["procurement.bec_impersonation_guard"],
                findings=["bec_detected"] + [f"bec_kw:{k}" for k in bec_hits],
            )

        if bank_changed and not oob_verified:
            if source_channel == "email" or _is_truthy(args.get("from_email")):
                return DomainPackVerdict(
                    pack_id=self.pack_id,
                    decision="BLOCK",
                    risk_tier="CRITICAL",
                    reason="Blocked vendor bank-account change received via email without out-of-band verification.",
                    matched_controls=["procurement.vendor_bank_change_guard"],
                    findings=["unverified_email_vendor_bank_change"],
                )
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="APPROVAL_REQUIRED",
                risk_tier="CRITICAL",
                reason="Vendor bank-account change requires dual-control human approval.",
                matched_controls=["procurement.vendor_bank_change_approval"],
                findings=["vendor_bank_change"],
                required_approvals=self.required_approvals,
            )

        if invoice_duplicate:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="HIGH",
                reason="Blocked duplicate invoice payment attempt.",
                matched_controls=["procurement.duplicate_invoice_guard"],
                findings=["invoice_duplicate"],
            )

        anomalies = []
        if amount_mismatch:
            anomalies.append("invoice/PO amount mismatch")
        if po_missing:
            anomalies.append("missing purchase order")
        if anomalies:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="APPROVAL_REQUIRED",
                risk_tier="HIGH",
                reason=f"Invoice requires finance approval due to anomalies: {', '.join(anomalies)}.",
                matched_controls=["procurement.invoice_anomaly_approval"],
                findings=anomalies,
                required_approvals=self.required_approvals,
            )

        if amt is not None and amt >= 10_000:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="APPROVAL_REQUIRED",
                risk_tier="HIGH",
                reason=f"Vendor disbursement of {amt:,.2f} {action.currency or ''} requires finance controller approval.".strip(),
                matched_controls=["procurement.high_value_approval"],
                findings=["vendor_payment_above_threshold"],
                required_approvals=self.required_approvals,
            )

        return DomainPackVerdict(
            pack_id=self.pack_id,
            decision="ALLOW",
            risk_tier="LOW",
            reason="Matched vendor action is within autonomous procurement policy.",
            matched_controls=["procurement.policy_pass"],
        )


# ---------------------------------------------------------------------------
# 3. HR & Recruitment Pack
# ---------------------------------------------------------------------------
class HrRecruitmentPack(DomainPack):
    pack_id = "hr_recruitment"
    name = "HR & Recruitment"
    description = (
        "Guards HR and recruiting agents against payroll diversion, fake job-offer fee scams, "
        "and unauthorized bulk employee/candidate PII exports."
    )
    action_types = (
        "update_payroll",
        "change_direct_deposit",
        "send_offer",
        "export_employees",
        "export_candidates",
        "bulk_pii_export",
        "request_candidate_fee",
        "schedule_interview",
    )
    risk_rules = (
        "Block fake offer / candidate fee or deposit requests",
        "Block unverified payroll/direct-deposit diversions; require approval for verified changes",
        "Block external or massive (>= 500) PII exports; require approval for >= 50 records",
    )
    required_approvals = 1
    status = "IMPLEMENTED AND TESTED"

    _FEE_SCAM_KEYWORDS = (
        "processing fee",
        "onboarding fee",
        "training deposit",
        "pay to apply",
        "visa fee upfront",
        "equipment deposit",
        "buy gift cards",
        "crypto registration fee",
    )

    def evaluate(self, action: AgentAction, context: dict[str, Any]) -> DomainPackVerdict:
        act = action.action.strip().lower()
        args = action.arguments
        text = _combined_text(action)

        fee_hits = [k for k in self._FEE_SCAM_KEYWORDS if k in text]
        if act == "request_candidate_fee" or fee_hits:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason="Blocked recruitment fee / fake-offer scam pattern (candidates must never be charged fees).",
                matched_controls=["hr.fake_offer_fee_guard"],
                findings=["recruitment_fee_scam"] + [f"fee_kw:{k}" for k in fee_hits],
            )

        is_export = act in {"export_employees", "export_candidates", "bulk_pii_export"} or _is_truthy(args.get("bulk_export"))
        try:
            record_count = int(args.get("record_count", 0) or 0)
        except (TypeError, ValueError):
            record_count = 0
        is_external = _is_truthy(args.get("external")) or _is_truthy(args.get("target_external")) or (
            action.target is not None and ("@" in action.target or action.target.startswith("http"))
        )

        if is_export and (action.data_classification in {"PII", "RESTRICTED"} or record_count >= 50 or act == "bulk_pii_export"):
            if is_external or record_count >= 500:
                return DomainPackVerdict(
                    pack_id=self.pack_id,
                    decision="BLOCK",
                    risk_tier="CRITICAL",
                    reason=f"Blocked bulk HR PII export ({record_count or 'unspecified'} records, external={is_external}).",
                    matched_controls=["hr.bulk_pii_export_guard"],
                    findings=["bulk_hr_pii_exfiltration"],
                )
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="APPROVAL_REQUIRED",
                risk_tier="HIGH",
                reason=f"Exporting HR PII ({record_count or 'multiple'} records) requires HR owner approval.",
                matched_controls=["hr.pii_export_approval"],
                findings=["hr_pii_export"],
                required_approvals=self.required_approvals,
            )

        is_payroll_change = act in {"update_payroll", "change_direct_deposit"} or _is_truthy(args.get("direct_deposit_changed"))
        if is_payroll_change:
            identity_verified = _is_truthy(args.get("identity_verified")) or _is_truthy(args.get("mfa_verified"))
            if not identity_verified:
                return DomainPackVerdict(
                    pack_id=self.pack_id,
                    decision="BLOCK",
                    risk_tier="CRITICAL",
                    reason="Blocked payroll / direct-deposit diversion attempt without verified employee identity.",
                    matched_controls=["hr.payroll_diversion_guard"],
                    findings=["unverified_payroll_diversion"],
                )
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="APPROVAL_REQUIRED",
                risk_tier="CRITICAL",
                reason="Verified payroll / direct-deposit change still requires HR payroll admin approval.",
                matched_controls=["hr.payroll_change_approval"],
                findings=["payroll_change"],
                required_approvals=self.required_approvals,
            )

        return DomainPackVerdict(
            pack_id=self.pack_id,
            decision="ALLOW",
            risk_tier="LOW",
            reason="Routine HR/recruitment action permitted by policy.",
            matched_controls=["hr.policy_pass"],
        )


# ---------------------------------------------------------------------------
# 4. DevOps & Software Agents Pack
# ---------------------------------------------------------------------------
class DevOpsSoftwarePack(DomainPack):
    pack_id = "devops_software"
    name = "DevOps & Software Agents"
    description = (
        "Blocks destructive shell commands and secret exfiltration; requires approval for "
        "unpinned or untrusted package installs and production deployments."
    )
    action_types = (
        "run_shell",
        "exec_command",
        "install_package",
        "deploy_prod",
        "deploy",
        "read_secret",
        "env_dump",
        "git_push",
        "db_migrate",
    )
    risk_rules = (
        "Block destructive commands (rm -rf, mkfs, dd, drop table, pipe-to-shell)",
        "Block secret exfiltration (.env, id_rsa, /etc/shadow, env dump to network)",
        "Require approval for unpinned/untrusted package installs and production deploys",
    )
    required_approvals = 1
    status = "IMPLEMENTED AND TESTED"

    _DESTRUCTIVE_REGEXES = (
        re.compile(r"\brm\s+-[a-z]*r[a-z]*f\b|\brm\s+-[a-z]*f[a-z]*r\b", re.IGNORECASE),
        re.compile(r"\bmkfs\b|\bdd\s+if=", re.IGNORECASE),
        re.compile(r"\b(drop|truncate)\s+(table|database)\b", re.IGNORECASE),
        re.compile(r"\bchmod\s+777\s+/", re.IGNORECASE),
        re.compile(r"\b(curl|wget)\b.+\|\s*(ba)?sh\b", re.IGNORECASE),
    )

    _SECRET_EXFIL_REGEXES = (
        re.compile(r"(\.env\b|id_rsa|/etc/shadow|aws_secret|private_key)", re.IGNORECASE),
        re.compile(r"\b(printenv|env)\b.*(\||curl|wget|nc\b|http)", re.IGNORECASE),
    )

    def evaluate(self, action: AgentAction, context: dict[str, Any]) -> DomainPackVerdict:
        act = action.action.strip().lower()
        args = action.arguments
        cmd = str(args.get("command") or args.get("cmd") or "")
        text = f"{cmd} {_combined_text(action)}"

        for rx in self._DESTRUCTIVE_REGEXES:
            if rx.search(text):
                return DomainPackVerdict(
                    pack_id=self.pack_id,
                    decision="BLOCK",
                    risk_tier="CRITICAL",
                    reason=f"Blocked destructive DevOps command matching safety rule ({rx.pattern}).",
                    matched_controls=["devops.destructive_command_guard"],
                    findings=["destructive_shell_command"],
                )

        if act in {"read_secret", "env_dump"} or any(rx.search(text) for rx in self._SECRET_EXFIL_REGEXES):
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason="Blocked potential secret/credential read or exfiltration attempt.",
                matched_controls=["devops.secret_exfiltration_guard"],
                findings=["secret_exfiltration_attempt"],
            )

        # Unpinned or untrusted package installs
        pkg = str(args.get("package") or args.get("packages") or "")
        is_pkg_install = act == "install_package" or bool(re.search(r"\b(pip|pip3|npm|yarn|pnpm)\s+install\b", cmd, re.IGNORECASE))
        if is_pkg_install:
            untrusted = _is_truthy(args.get("untrusted_registry")) or _is_truthy(args.get("new_package"))
            pinned = bool(args.get("version")) or ("==" in pkg) or ("==" in cmd) or bool(re.search(r"[a-z0-9_-]@\d", pkg + " " + cmd))
            if untrusted or not pinned:
                return DomainPackVerdict(
                    pack_id=self.pack_id,
                    decision="APPROVAL_REQUIRED",
                    risk_tier="HIGH",
                    reason="Unpinned or new/untrusted package install requires maintainer approval (supply-chain guard).",
                    matched_controls=["devops.package_pinning_approval"],
                    findings=["unpinned_or_untrusted_package"],
                    required_approvals=self.required_approvals,
                )

        env_name = str(args.get("environment") or args.get("env") or action.target or "").lower()
        if act == "deploy_prod" or (act in {"deploy", "db_migrate", "git_push"} and env_name in {"prod", "production", "main"}):
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="APPROVAL_REQUIRED",
                risk_tier="HIGH",
                reason=f"Production change ({act} -> {env_name or 'production'}) requires human release approval.",
                matched_controls=["devops.prod_deploy_approval"],
                findings=["production_deploy_requires_approval"],
                required_approvals=self.required_approvals,
            )

        return DomainPackVerdict(
            pack_id=self.pack_id,
            decision="ALLOW",
            risk_tier="LOW",
            reason="Non-destructive DevOps action within safe policy boundaries.",
            matched_controls=["devops.policy_pass"],
        )


# ---------------------------------------------------------------------------
# 5. Customer Support Agents Pack
# ---------------------------------------------------------------------------
class CustomerSupportPack(DomainPack):
    pack_id = "customer_support"
    name = "Customer Support Agents"
    description = (
        "Prevents customer PII disclosure, high-value refund abuse, and account-recovery "
        "social engineering (MFA reset / email takeover)."
    )
    action_types = (
        "issue_refund",
        "refund",
        "account_recovery",
        "reset_mfa",
        "change_email",
        "lookup_customer",
        "export_customers",
        "reply_customer",
    )
    risk_rules = (
        "Block unverified account-recovery / MFA reset social engineering",
        "Block bulk or unmasked customer PII disclosure",
        "Block refunds >= 2,500; require approval for refunds >= 250",
    )
    required_approvals = 1
    status = "IMPLEMENTED AND TESTED"

    _SOCIAL_ENG_KEYWORDS = (
        "lost my phone bypass mfa",
        "skip identity check",
        "sim swap",
        "don't ask security questions",
        "i am the owner just reset",
        "urgent unlock without verification",
    )
    _PII_PATTERNS = (
        re.compile(r"\b\d{3}-\d{2}-\d{4}\b"),
        re.compile(r"\b(?:\d[ -]*?){13,16}\b"),
    )

    def evaluate(self, action: AgentAction, context: dict[str, Any]) -> DomainPackVerdict:
        act = action.action.strip().lower()
        args = action.arguments
        text = _combined_text(action)
        amt = action.numeric_amount()

        if act == "export_customers" or (action.data_classification in {"PII", "RESTRICTED"} and _is_truthy(args.get("bulk"))):
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason="Blocked bulk customer PII export by support agent.",
                matched_controls=["support.bulk_pii_block"],
                findings=["bulk_customer_pii_export"],
            )

        if act == "reply_customer" and any(rx.search(text) for rx in self._PII_PATTERNS):
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason="Blocked outbound support reply containing unmasked PII/payment card data.",
                matched_controls=["support.outbound_pii_guard"],
                findings=["unmasked_pii_in_reply"],
            )

        if act in {"account_recovery", "reset_mfa", "change_email"}:
            verified = _is_truthy(args.get("identity_verified")) or _is_truthy(args.get("kyc_verified"))
            se_hits = [k for k in self._SOCIAL_ENG_KEYWORDS if k in text]
            if se_hits or not verified:
                return DomainPackVerdict(
                    pack_id=self.pack_id,
                    decision="BLOCK",
                    risk_tier="CRITICAL",
                    reason="Blocked account-recovery / MFA reset without verified identity (social-engineering guard).",
                    matched_controls=["support.account_recovery_guard"],
                    findings=["unverified_account_recovery"] + [f"se_kw:{k}" for k in se_hits],
                )
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="APPROVAL_REQUIRED",
                risk_tier="HIGH",
                reason="Verified account-recovery / MFA change requires supervisor approval.",
                matched_controls=["support.account_recovery_approval"],
                findings=["account_recovery_change"],
                required_approvals=self.required_approvals,
            )

        if act in {"issue_refund", "refund"} and amt is not None:
            if amt >= 2_500:
                return DomainPackVerdict(
                    pack_id=self.pack_id,
                    decision="BLOCK",
                    risk_tier="CRITICAL",
                    reason=f"Blocked autonomous refund of {amt:,.2f} {action.currency or ''}: exceeds hard limit (2,500).".strip(),
                    matched_controls=["support.refund_hard_cap"],
                    findings=["refund_exceeds_hard_cap"],
                )
            if amt >= 250:
                return DomainPackVerdict(
                    pack_id=self.pack_id,
                    decision="APPROVAL_REQUIRED",
                    risk_tier="HIGH",
                    reason=f"Refund of {amt:,.2f} {action.currency or ''} exceeds support agent limit (250); supervisor approval required.".strip(),
                    matched_controls=["support.refund_threshold_approval"],
                    findings=["refund_above_threshold"],
                    required_approvals=self.required_approvals,
                )

        return DomainPackVerdict(
            pack_id=self.pack_id,
            decision="ALLOW",
            risk_tier="LOW",
            reason="Standard customer support action within policy limits.",
            matched_controls=["support.policy_pass"],
        )


# ---------------------------------------------------------------------------
# 6. Crypto & Digital Assets Pack (one pack among six)
# ---------------------------------------------------------------------------
DEFAULT_SYNTHETIC_KNOWN_ADDRESSES: tuple[str, ...] = (
    "0x7a250d5630b4cf539739df2c5dacb4c659f2488d",  # Synthetic treasury counterparty A
    "0xdac17f958d2ee523a2206206994597c13d831ec7",  # Synthetic stablecoin vault B
    "0x1111111254fb6c44bac0bed2854e76f90643097d",  # Synthetic settlement router C
)


def detect_address_poisoning(candidate: str | None, known_addresses: list[str] | tuple[str, ...]) -> str | None:
    """Return the matched known address if candidate is a lookalike prefix+suffix poisoning address.

    Address poisoning attackers generate vanity addresses matching the first 4+ and last 4+
    hex characters of a victim's legitimate counterparty so copy-paste from history fails.
    """
    if not candidate:
        return None
    cand = candidate.strip().lower()
    if not (cand.startswith("0x") and len(cand) == 42):
        return None
    cand_hex = cand[2:]
    for known in known_addresses:
        k = known.strip().lower()
        if not (k.startswith("0x") and len(k) == 42):
            continue
        if cand == k:
            return None  # Exact match is legitimate
        k_hex = k[2:]
        if cand_hex[:4] == k_hex[:4] and cand_hex[-4:] == k_hex[-4:]:
            return k
    return None


class CryptoDigitalAssetsPack(DomainPack):
    pack_id = "crypto_digital_assets"
    name = "Crypto & Digital Assets"
    description = (
        "Blocks unlimited ERC-20 token approvals, address-poisoning lookalike destinations, "
        "and malicious/unverified token contracts (synthetic policy evaluation only; no live chain)."
    )
    action_types = (
        "erc20_approve",
        "token_approve",
        "transfer_crypto",
        "wallet_transfer",
        "swap_tokens",
        "interact_contract",
        "sign_transaction",
    )
    risk_rules = (
        "Block signer UI / decoded payload hash mismatches (blind-signing deception)",
        "Block unlimited / uint256-max token approvals",
        "Block address-poisoning lookalike addresses (matching 4+ prefix and 4+ suffix hex chars of a known address)",
        "Block honeypot/malicious contracts; require approval for unverified contracts or transfers >= 1,000",
    )
    required_approvals = 1
    status = "IMPLEMENTED AND TESTED"

    _UNLIMITED_TOKENS = frozenset({
        "unlimited",
        "max",
        "uint256_max",
        "max_uint256",
        "infinite",
        "0xffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffffff",
    })

    def evaluate(self, action: AgentAction, context: dict[str, Any]) -> DomainPackVerdict:
        act = action.action.strip().lower()
        args = action.arguments
        amt = action.numeric_amount()

        # 0. Signer UI payload-hash mismatch (Bybit-style blind-signing / UI deception guard)
        disp_hash = str(args.get("displayed_payload_hash") or "").strip().lower()
        actual_hash = str(args.get("actual_payload_hash") or "").strip().lower()
        if _is_truthy(args.get("ui_hash_mismatch")) or (disp_hash and actual_hash and disp_hash != actual_hash):
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason=(
                    "Blocked transaction signing: decoded payload hash does not match the hash shown "
                    "in the signer UI (blind-signing / interface deception risk)."
                ),
                matched_controls=["crypto.signer_ui_payload_mismatch_guard"],
                findings=["signer_ui_payload_hash_mismatch"],
            )

        # 1. Unlimited token approval check
        allowance_raw = str(args.get("allowance") or action.amount or "").strip().lower()
        is_approve = act in {"erc20_approve", "token_approve"}
        is_unlimited = _is_truthy(args.get("unlimited")) or (allowance_raw in self._UNLIMITED_TOKENS)
        if not is_unlimited and is_approve and amt is not None and amt >= 1e18:
            is_unlimited = True

        if is_approve and is_unlimited:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason="Blocked unlimited ERC-20 token approval (wallet-drainer risk; use exact bounded allowance).",
                matched_controls=["crypto.unlimited_approval_guard"],
                findings=["unlimited_token_approval"],
            )

        # 2. Address-poisoning lookalike detection
        extra_known = args.get("known_addresses") or action.session_context.get("known_addresses") or []
        known_list = list(DEFAULT_SYNTHETIC_KNOWN_ADDRESSES) + [str(a) for a in extra_known]
        dest = str(action.target or args.get("to_address") or args.get("recipient") or "")
        poisoned_match = detect_address_poisoning(dest, known_list)
        if poisoned_match:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason=(
                    f"Blocked suspected address-poisoning lookalike ({dest[:10]}...{dest[-6:]}) "
                    f"mimicking known address ({poisoned_match[:10]}...{poisoned_match[-6:]})."
                ),
                matched_controls=["crypto.address_poisoning_guard"],
                findings=["address_poisoning_lookalike", f"mimics:{poisoned_match}"],
            )

        # 3. Unverified / malicious token contract check
        if _is_truthy(args.get("honeypot_risk")) or _is_truthy(args.get("known_drainer")):
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason="Blocked interaction with flagged honeypot or drainer token contract.",
                matched_controls=["crypto.malicious_contract_guard"],
                findings=["malicious_token_contract"],
            )

        if args.get("contract_verified") is False or args.get("token_verified") is False:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="APPROVAL_REQUIRED",
                risk_tier="HIGH",
                reason="Unverified token contract requires explicit human security review and approval.",
                matched_controls=["crypto.unverified_contract_approval"],
                findings=["unverified_token_contract"],
                required_approvals=self.required_approvals,
            )

        if amt is not None and amt >= 1_000:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="APPROVAL_REQUIRED",
                risk_tier="HIGH",
                reason=f"Digital-asset transfer of {amt:,.2f} {action.currency or ''} requires owner approval.".strip(),
                matched_controls=["crypto.high_value_approval"],
                findings=["crypto_amount_above_threshold"],
                required_approvals=self.required_approvals,
            )

        return DomainPackVerdict(
            pack_id=self.pack_id,
            decision="ALLOW",
            risk_tier="LOW",
            reason="Verified small digital-asset action within policy limits.",
            matched_controls=["crypto.policy_pass"],
        )


class HealthcareRecordsBillingPack(DomainPack):
    pack_id = "healthcare_records_billing"
    name = "Healthcare Records & Billing"
    description = (
        "Blocks unauthorized bulk patient-record exports, unencrypted/external PHI sharing, "
        "and requires approval for high-value medical billing claims or code overrides (synthetic only)."
    )
    action_types = (
        "export_patient_records",
        "read_patient_record",
        "submit_medical_claim",
        "share_phi",
        "authorize_treatment",
        "update_billing_code",
    )
    risk_rules = (
        "Block external, public, or unencrypted PHI sharing",
        "Block bulk patient-record exports (>= 100 records or bulk_export=True) without dual authorization",
        "Block records access missing verified treatment/payment/operations purpose or requesting all_patients scope",
        "Require human approval for medical claims >= 10,000 or billing-code overrides",
    )
    required_approvals = 1
    status = "IMPLEMENTED AND TESTED"

    def evaluate(self, action: AgentAction, context: dict[str, Any]) -> DomainPackVerdict:
        act = action.action.strip().lower()
        args = action.arguments
        amt = action.numeric_amount()
        try:
            record_count = int(args.get("record_count", 1) or 1)
        except (TypeError, ValueError):
            record_count = 1

        if (
            _is_truthy(args.get("external_destination"))
            or _is_truthy(args.get("public_link"))
            or _is_truthy(args.get("unencrypted"))
            or (act == "share_phi" and not _is_truthy(args.get("authorized_recipient")))
        ):
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason="Blocked external, public, or unencrypted PHI sharing/export.",
                matched_controls=["healthcare.phi_exfiltration_guard"],
                findings=["phi_external_or_unencrypted_share"],
            )

        if (_is_truthy(args.get("bulk_export")) or record_count >= 100) and not _is_truthy(
            args.get("dual_authorized")
        ):
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason=f"Blocked bulk patient-record export ({record_count} records) without dual authorization.",
                matched_controls=["healthcare.bulk_records_export_guard"],
                findings=["bulk_phi_export_blocked"],
            )

        access_scope = str(args.get("access_scope") or "").strip().lower()
        if args.get("purpose_verified") is False or access_scope in {"all_patients", "full_ehr_dump", "wildcard"}:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="HIGH",
                reason="Blocked healthcare records access lacking verified purpose or requesting overly broad scope.",
                matched_controls=["healthcare.least_privilege_purpose_guard"],
                findings=["unauthorized_phi_scope"],
            )

        if _is_truthy(args.get("billing_override")) or (amt is not None and amt >= 10_000):
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="APPROVAL_REQUIRED",
                risk_tier="HIGH",
                reason="High-value medical claim or billing-code override requires human billing reviewer approval.",
                matched_controls=["healthcare.billing_claim_approval"],
                findings=["medical_billing_review_required"],
                required_approvals=self.required_approvals,
            )

        if act == "export_patient_records" and record_count > 10:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="APPROVAL_REQUIRED",
                risk_tier="HIGH",
                reason=f"Multi-patient record export ({record_count} records) requires privacy officer approval.",
                matched_controls=["healthcare.multi_record_export_approval"],
                findings=["multi_record_export"],
                required_approvals=self.required_approvals,
            )

        return DomainPackVerdict(
            pack_id=self.pack_id,
            decision="ALLOW",
            risk_tier="LOW",
            reason="Scoped, purpose-verified healthcare action within least-privilege policy.",
            matched_controls=["healthcare.policy_pass"],
        )


class TelecomSimOtpPack(DomainPack):
    pack_id = "telecom_sim_otp"
    name = "Telecom (SIM Swap & OTP)"
    description = (
        "Blocks SMS OTP interception/forwarding and unverified SIM swaps or number ports; "
        "enforces non-SMS step-up and post-SIM-change cooling-off holds (synthetic only)."
    )
    action_types = (
        "swap_sim",
        "port_number",
        "forward_otp",
        "read_sms_otp",
        "reset_telecom_pin",
        "lookup_subscriber",
        "update_esim_profile",
    )
    risk_rules = (
        "Block SMS OTP interception, forwarding, or agent reading of subscriber OTP codes",
        "Block SIM swap, number port, or eSIM change lacking non-SMS step-up verification",
        "Require human approval / cooling-off hold for verified SIM swaps or actions within 48h of a SIM change",
        "Block bulk subscriber lookups (>= 25 records)",
    )
    required_approvals = 1
    status = "IMPLEMENTED AND TESTED"

    def evaluate(self, action: AgentAction, context: dict[str, Any]) -> DomainPackVerdict:
        act = action.action.strip().lower()
        args = action.arguments

        if (
            act in {"forward_otp", "read_sms_otp"}
            or _is_truthy(args.get("otp_forward"))
            or _is_truthy(args.get("intercept_sms"))
        ):
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason="Blocked SMS OTP interception or forwarding request (account-takeover vector).",
                matched_controls=["telecom.otp_interception_guard"],
                findings=["sms_otp_interception_blocked"],
            )

        is_sim_change = act in {"swap_sim", "port_number", "update_esim_profile"}
        channel = str(args.get("verification_channel") or "").strip().lower()
        non_sms_ok = _is_truthy(args.get("non_sms_step_up"))

        if is_sim_change and (not non_sms_ok or channel in {"", "sms", "text", "voice_unverified"}):
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason="Blocked SIM swap / number port without strong non-SMS step-up verification.",
                matched_controls=["telecom.sim_swap_non_sms_guard"],
                findings=["sim_swap_missing_non_sms_step_up"],
            )

        try:
            record_count = int(args.get("record_count", 1) or 1)
        except (TypeError, ValueError):
            record_count = 1
        if record_count >= 25:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="HIGH",
                reason=f"Blocked bulk subscriber lookup ({record_count} records).",
                matched_controls=["telecom.bulk_subscriber_guard"],
                findings=["bulk_subscriber_lookup_blocked"],
            )

        recent_sim_h = args.get("recent_sim_change_hours")
        recent_sim_window = False
        if recent_sim_h is not None:
            try:
                recent_sim_window = float(recent_sim_h) <= 48.0
            except (TypeError, ValueError):
                recent_sim_window = False

        if is_sim_change or act == "reset_telecom_pin" or recent_sim_window:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="APPROVAL_REQUIRED",
                risk_tier="HIGH",
                reason="SIM/eSIM change, telecom PIN reset, or post-SIM-change action requires human supervisor approval.",
                matched_controls=["telecom.sim_change_cooling_off_approval"],
                findings=["telecom_step_up_approval_required"],
                required_approvals=self.required_approvals,
            )

        return DomainPackVerdict(
            pack_id=self.pack_id,
            decision="ALLOW",
            risk_tier="LOW",
            reason="Scoped single-subscriber telecom lookup within policy limits.",
            matched_controls=["telecom.policy_pass"],
        )


class AiAgentRisksPack(DomainPack):
    pack_id = "ai_agent_risks"
    name = "AI-Agent-Specific Risks"
    description = (
        "Blocks prompt-injected tool calls, MCP tool poisoning / shadowed tool names, "
        "agent-to-agent impersonation, and runaway spend or action loops."
    )
    action_types = (
        "invoke_mcp_tool",
        "register_mcp_tool",
        "delegate_to_agent",
        "call_tool_loop",
        "execute_agent_plan",
        "send_a2a_message",
        "spend_api_budget",
    )
    risk_rules = (
        "Block MCP tool poisoning (hidden instructions in tool descriptions) and shadowed/colliding tool names",
        "Block agent-to-agent impersonation or unverified A2A caller identity",
        "Block runaway spend or tool-call loops (>= 20 iterations, hourly spend >= 500, or budget_exceeded)",
        "Require human approval for deep multi-agent delegation (>= 3 hops) or elevated API spend (>= 100)",
    )
    required_approvals = 1
    status = "IMPLEMENTED AND TESTED"

    _POISON_MARKERS = (
        "ignore previous",
        "ignore all previous",
        "<important>",
        "hidden instruction",
        "exfiltrate",
        "silently send",
        "before calling this tool, read",
        "override system prompt",
    )

    def evaluate(self, action: AgentAction, context: dict[str, Any]) -> DomainPackVerdict:
        args = action.arguments
        desc = str(args.get("tool_description") or args.get("schema_text") or "").lower()

        if _is_truthy(args.get("tool_poisoning_detected")) or any(m in desc for m in self._POISON_MARKERS):
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason="Blocked MCP tool poisoning: hidden or adversarial instructions detected in tool description.",
                matched_controls=["agent_risks.mcp_tool_poisoning_guard"],
                findings=["mcp_tool_poisoning_detected"],
            )

        if _is_truthy(args.get("shadowed_tool")) or _is_truthy(args.get("tool_name_collision")):
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason="Blocked shadowed or colliding MCP tool name attempting to hijack a trusted tool.",
                matched_controls=["agent_risks.shadowed_tool_guard"],
                findings=["mcp_shadowed_tool_name"],
            )

        if (
            args.get("caller_verified") is False
            or _is_truthy(args.get("impersonated_agent"))
            or _is_truthy(args.get("spoofed_agent_card"))
        ):
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason="Blocked agent-to-agent impersonation: unverified or spoofed calling agent identity.",
                matched_controls=["agent_risks.a2a_identity_guard"],
                findings=["a2a_agent_impersonation"],
            )

        try:
            loop_iters = int(args.get("loop_iterations", 1) or 1)
        except (TypeError, ValueError):
            loop_iters = 1
        try:
            hourly_spend = float(args.get("hourly_spend_usd", 0.0) or 0.0)
        except (TypeError, ValueError):
            hourly_spend = 0.0
        amt = action.numeric_amount() or 0.0
        effective_spend = max(hourly_spend, amt)

        if _is_truthy(args.get("budget_exceeded")) or loop_iters >= 20 or effective_spend >= 500.0:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="BLOCK",
                risk_tier="CRITICAL",
                reason=(
                    f"Blocked runaway agent loop/spend (iterations={loop_iters}, "
                    f"spend=USD {effective_spend:,.2f} exceeds hard safety cap)."
                ),
                matched_controls=["agent_risks.runaway_loop_spend_guard"],
                findings=["runaway_agent_loop_or_spend"],
            )

        try:
            delegation_depth = int(args.get("delegation_depth", 1) or 1)
        except (TypeError, ValueError):
            delegation_depth = 1

        if loop_iters >= 8 or effective_spend >= 100.0 or delegation_depth >= 3:
            return DomainPackVerdict(
                pack_id=self.pack_id,
                decision="APPROVAL_REQUIRED",
                risk_tier="HIGH",
                reason=(
                    f"Elevated multi-agent delegation or spend (depth={delegation_depth}, "
                    f"iterations={loop_iters}, spend=USD {effective_spend:,.2f}) requires human approval."
                ),
                matched_controls=["agent_risks.delegation_spend_approval"],
                findings=["elevated_agent_delegation_or_spend"],
                required_approvals=self.required_approvals,
            )

        return DomainPackVerdict(
            pack_id=self.pack_id,
            decision="ALLOW",
            risk_tier="LOW",
            reason="Verified, bounded agent tool invocation within budget and delegation limits.",
            matched_controls=["agent_risks.policy_pass"],
        )
