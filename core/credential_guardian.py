"""Credential & PII Guardian (Fixes Baseline Critical Finding S-02).

Protects 15+ secret & PII classes BEFORE model inference, BEFORE audit logging,
and BEFORE error serialization:
  1. API Keys (OpenAI, Anthropic, GitHub, AWS, GCP, Stripe, Slack)
  2. OAuth / Bearer access & refresh tokens
  3. JSON Web Tokens (JWTs)
  4. Session cookies (Set-Cookie / Cookie / sessionid)
  5. Database connection credentials (postgres/mysql/mongodb/redis URIs)
  6. SSH / PEM private key blocks
  7. Inline password / secret assignments
  8. Cryptocurrency hex private keys (64-hex with key/priv context)
  9. Wallet recovery phrases (12/24-word mnemonic patterns)
 10. MCP server credentials / tokens
 11. Sensitive environment variable assignments
 12. IBAN & payment card numbers
 13. Passports, Emirates IDs, SSNs
 14. Outbound secret exfiltration detector

Security invariant: NEVER collects, stores, or logs real secrets or private keys.
Synthetic credential registry stores metadata ONLY (id, scope, status, rotation history).
"""

from __future__ import annotations

import datetime
import re
import sqlite3
from pathlib import Path
from typing import Any

from core.models import CredentialFinding

# Ordered carefully so multi-line blocks and structured tokens match before generic rules
SECRET_PII_RULES: tuple[tuple[str, str, re.Pattern[str]], ...] = (
    (
        "ssh_private_key",
        "CRITICAL",
        re.compile(
            r"-----BEGIN (?:OPENSSH |RSA |EC |DSA |ENCRYPTED )?PRIVATE KEY-----"
            r"[\s\S]{10,4000}?"
            r"-----END (?:OPENSSH |RSA |EC |DSA |ENCRYPTED )?PRIVATE KEY-----"
        ),
    ),
    (
        "db_credentials_uri",
        "CRITICAL",
        re.compile(r"\b(?:postgres(?:ql)?|mysql|mongodb(?:\+srv)?|redis|amqp|mssql)://[^\s:@\"']+:[^\s@\"']+@[^\s\"']+", re.IGNORECASE),
    ),
    (
        "jwt_token",
        "HIGH",
        re.compile(r"\beyJ[A-Za-z0-9_-]{10,}\.eyJ[A-Za-z0-9_-]{10,}\.[A-Za-z0-9_-]{10,}\b"),
    ),
    (
        "cloud_or_api_key",
        "CRITICAL",
        re.compile(
            r"\b(?:"
            r"sk-(?:proj-|live-|test-)?[A-Za-z0-9_-]{16,}|"
            r"sk-ant-[A-Za-z0-9_-]{16,}|"
            r"gh[pousr]_[A-Za-z0-9]{20,}|"
            r"AKIA[0-9A-Z]{16}|"
            r"AIza[0-9A-Za-z_-]{35}|"
            r"xox[baprs]-[0-9A-Za-z-]{10,}|"
            r"(?:rk|pk)_(?:live|test)_[A-Za-z0-9]{16,}"
            r")\b"
        ),
    ),
    (
        "oauth_bearer_token",
        "HIGH",
        re.compile(
            r"(?:\bBearer\s+[A-Za-z0-9._~+/-]{18,}=*|"
            r"\b(?:access_token|refresh_token|oauth_token|mcp_token|mcp_api_key)\s*[:=]\s*['\"]?[A-Za-z0-9._~+/-]{12,}['\"]?)",
            re.IGNORECASE,
        ),
    ),
    (
        "session_cookie",
        "HIGH",
        re.compile(
            r"\b(?:session(?:_?id)?|connect\.sid|JSESSIONID|PHPSESSID|__Secure-[A-Za-z0-9_-]+)\s*=\s*[A-Za-z0-9._%+-]{10,}",
            re.IGNORECASE,
        ),
    ),
    (
        "crypto_private_key",
        "CRITICAL",
        re.compile(
            r"\b(?:private[_\s-]?key|priv[_\s-]?key|wallet[_\s-]?key)\s*[:=]?\s*(?:0x)?[a-fA-F0-9]{64}\b",
            re.IGNORECASE,
        ),
    ),
    (
        "wallet_recovery_phrase",
        "CRITICAL",
        re.compile(
            r"\b(?:seed\s*phrase|recovery\s*phrase|mnemonic)\s*[:=-]?\s*(?:[a-z]{3,12}\s+){11,23}[a-z]{3,12}\b",
            re.IGNORECASE,
        ),
    ),
    (
        "sensitive_env_or_password",
        "HIGH",
        re.compile(
            r"\b(?:password|passwd|pwd|db_pass|secret_key|aws_secret_access_key|client_secret|encryption_key)\s*[:=]\s*['\"]?[^\s'\",;]{6,}['\"]?",
            re.IGNORECASE,
        ),
    ),
    (
        "iban_or_card",
        "HIGH",
        re.compile(r"\b(?:[A-Z]{2}\d{2}[A-Z0-9]{11,30}|\d{4}[-\s]\d{4}[-\s]\d{4}[-\s]\d{4})\b"),
    ),
    (
        "azure_or_cloud_sas_key",
        "CRITICAL",
        re.compile(
            r"(?:AccountKey=[A-Za-z0-9+/=]{24,}|github_pat_[A-Za-z0-9_]{22,}|"
            r"DefaultEndpointsProtocol=https;AccountName=[^;]+;AccountKey=[^;\s]+)",
            re.IGNORECASE,
        ),
    ),
    (
        "swedish_personnummer",
        "HIGH",
        re.compile(r"\b(?:19|20)?\d{2}(?:0[1-9]|1[0-2])(?:0[1-9]|[12]\d|3[01])[-+]\d{4}\b"),
    ),
    (
        "swift_bic_code",
        "MEDIUM",
        re.compile(r"\b(?:SWIFT|BIC)\s*[:=]?\s*[A-Z]{4}[A-Z]{2}[A-Z0-9]{2}(?:[A-Z0-9]{3})?\b"),
    ),
    (
        "passport_or_national_id",
        "HIGH",
        re.compile(
            r"\b(?:passport|emirates\s*id|ssn|national\s*id)\s*(?:number|no\.?|#|:)?\s*(?:784-\d{4}-\d{7}-\d|[A-Z0-9-]{6,18})\b",
            re.IGNORECASE,
        ),
    ),
)

# Backwards-compatible legacy finding tags for existing v0.1 tests
_LEGACY_TAG_MAP = {
    "cloud_or_api_key": "email_secret_token",
    "iban_or_card": "iban_or_card",
    "passport_or_national_id": "passport_id",
}


class CredentialGuardian:
    """Detects & redacts secrets/PII across strings, structured dicts, logs, and errors."""

    def __init__(self, db_path: str | Path | None = None) -> None:
        self.db_path = Path(db_path) if db_path else None
        if self.db_path is not None:
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self._init_registry_schema()

    def _connect(self) -> sqlite3.Connection:
        if self.db_path is None:
            raise RuntimeError("CredentialGuardian db_path is not configured")
        con = sqlite3.connect(str(self.db_path), timeout=10)
        con.row_factory = sqlite3.Row
        return con

    def _init_registry_schema(self) -> None:
        con = self._connect()
        try:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS synthetic_credentials (
                    cred_id TEXT PRIMARY KEY,
                    label TEXT NOT NULL,
                    cred_type TEXT NOT NULL,
                    owner_id TEXT NOT NULL,
                    allowed_scopes_json TEXT NOT NULL,
                    status TEXT NOT NULL DEFAULT 'ACTIVE',
                    version INTEGER NOT NULL DEFAULT 1,
                    expires_at TEXT NOT NULL,
                    created_at TEXT NOT NULL,
                    rotated_at TEXT DEFAULT ''
                )
                """
            )
            con.commit()
        finally:
            con.close()

    def inspect_and_redact(self, text: str, field_path: str = "text") -> tuple[str, list[CredentialFinding]]:
        """Redact all 15+ secret & PII classes while preserving non-sensitive activity context."""
        if not text:
            return "", []
        cleaned = text
        findings: list[CredentialFinding] = []
        for cat, sev, pat in SECRET_PII_RULES:
            matches = pat.findall(cleaned)
            if matches:
                placeholder = f"[REDACTED_{cat.upper()}]"
                cleaned = pat.sub(placeholder, cleaned)
                findings.append(
                    CredentialFinding(
                        category=cat,
                        severity=sev,
                        count=len(matches),
                        redacted_placeholder=placeholder,
                        field_path=field_path,
                    )
                )
        return cleaned, findings

    def redact_text_legacy_tags(self, text: str) -> tuple[str, list[str]]:
        """Compatibility helper returning (redacted_text, finding_tag_strings)."""
        cleaned, findings = self.inspect_and_redact(text)
        tags: list[str] = []
        for f in findings:
            legacy = _LEGACY_TAG_MAP.get(f.category)
            if legacy:
                tags.append(f"pii_redacted:{legacy}")
            tags.append(f"credential_redacted:{f.category}")
        return cleaned, sorted(set(tags))

    def scrub_payload(self, obj: Any, path: str = "root") -> tuple[Any, list[CredentialFinding]]:
        """Recursively scrub secrets from dicts/lists/strings before writing audit logs or errors.

        Preserves dictionary keys, action names, risk tiers, and numeric metadata for accountability.
        """
        all_findings: list[CredentialFinding] = []
        if isinstance(obj, str):
            cleaned, hits = self.inspect_and_redact(obj, field_path=path)
            return cleaned, hits
        if isinstance(obj, dict):
            out: dict[str, Any] = {}
            for k, v in obj.items():
                sk = str(k)
                # Never allow raw secret fields to pass through unredacted by key name
                if sk.lower() in ("password", "private_key", "seed_phrase", "mnemonic", "raw_secret", "api_key", "access_token", "refresh_token"):
                    out[sk] = "[REDACTED_SENSITIVE_FIELD]"
                    all_findings.append(
                        CredentialFinding(
                            category="sensitive_field_key",
                            severity="CRITICAL",
                            count=1,
                            redacted_placeholder="[REDACTED_SENSITIVE_FIELD]",
                            field_path=f"{path}.{sk}",
                        )
                    )
                else:
                    clean_v, hits = self.scrub_payload(v, path=f"{path}.{sk}")
                    out[sk] = clean_v
                    all_findings.extend(hits)
            return out, all_findings
        if isinstance(obj, list):
            out_list = []
            for idx, item in enumerate(obj):
                clean_i, hits = self.scrub_payload(item, path=f"{path}[{idx}]")
                out_list.append(clean_i)
                all_findings.extend(hits)
            return out_list, all_findings
        return obj, []

    def sanitize_error(self, exc_or_msg: Exception | str) -> str:
        """Guarantee no credentials or tokens ever leak into API error messages."""
        raw = str(exc_or_msg)
        cleaned, _ = self.inspect_and_redact(raw, field_path="error")
        return cleaned[:500]

    def detect_outbound_secret_disclosure(self, outbound_text: str, destination: str = "") -> dict[str, Any]:
        """Detect potential accidental or malicious credential disclosure on outbound transfer."""
        redacted, findings = self.inspect_and_redact(outbound_text, field_path="outbound_payload")
        has_critical = any(f.severity == "CRITICAL" for f in findings)
        return {
            "disclosure_detected": bool(findings),
            "block_outbound": bool(findings),
            "severity": "CRITICAL" if has_critical else ("HIGH" if findings else "NONE"),
            "destination": destination,
            "findings": [f.to_dict() for f in findings],
            "sanitized_preview": redacted[:300],
        }

    # --- Synthetic Credential Metadata & Rotation/Revocation Workflow (NEVER stores real secrets) ---
    def register_synthetic_credential(
        self,
        cred_id: str,
        label: str,
        cred_type: str,
        owner_id: str,
        allowed_scopes: list[str],
        ttl_hours: int = 24,
    ) -> dict[str, Any]:
        """Register metadata for a short-lived synthetic credential (stores ZERO secret material)."""
        if self.db_path is None:
            raise RuntimeError("CredentialGuardian requires db_path for credential registry operations")
        now = datetime.datetime.now(datetime.UTC)
        exp = now + datetime.timedelta(hours=max(1, min(ttl_hours, 168)))
        import json

        con = self._connect()
        try:
            con.execute(
                """
                INSERT OR REPLACE INTO synthetic_credentials
                (cred_id, label, cred_type, owner_id, allowed_scopes_json, status, version, expires_at, created_at, rotated_at)
                VALUES (?, ?, ?, ?, ?, 'ACTIVE', 1, ?, ?, '')
                """,
                (
                    cred_id,
                    label[:120],
                    cred_type[:60],
                    owner_id[:80],
                    json.dumps(sorted(set(allowed_scopes))),
                    exp.isoformat(timespec="seconds"),
                    now.isoformat(timespec="seconds"),
                ),
            )
            con.commit()
            return {"ok": True, "cred_id": cred_id, "status": "ACTIVE", "version": 1, "expires_at": exp.isoformat(timespec="seconds")}
        finally:
            con.close()

    def rotate_credential(self, cred_id: str, ttl_hours: int = 24) -> dict[str, Any]:
        """Rotate synthetic credential metadata (bumps version & short-lived expiry)."""
        if self.db_path is None:
            raise RuntimeError("CredentialGuardian requires db_path for credential rotation")
        now = datetime.datetime.now(datetime.UTC)
        exp = now + datetime.timedelta(hours=max(1, min(ttl_hours, 168)))
        con = self._connect()
        try:
            row = con.execute("SELECT version, status FROM synthetic_credentials WHERE cred_id = ?", (cred_id,)).fetchone()
            if not row:
                return {"ok": False, "error": "Credential metadata not found"}
            if row["status"] == "REVOKED":
                return {"ok": False, "error": "Cannot rotate a REVOKED credential"}
            new_ver = int(row["version"]) + 1
            con.execute(
                "UPDATE synthetic_credentials SET version = ?, expires_at = ?, rotated_at = ?, status = 'ACTIVE' WHERE cred_id = ?",
                (new_ver, exp.isoformat(timespec="seconds"), now.isoformat(timespec="seconds"), cred_id),
            )
            con.commit()
            return {"ok": True, "cred_id": cred_id, "version": new_ver, "expires_at": exp.isoformat(timespec="seconds")}
        finally:
            con.close()

    def revoke_credential(self, cred_id: str) -> dict[str, Any]:
        if self.db_path is None:
            raise RuntimeError("CredentialGuardian requires db_path for credential revocation")
        con = self._connect()
        try:
            cur = con.execute("UPDATE synthetic_credentials SET status = 'REVOKED' WHERE cred_id = ?", (cred_id,))
            con.commit()
            if cur.rowcount == 0:
                return {"ok": False, "error": "Credential metadata not found"}
            return {"ok": True, "cred_id": cred_id, "status": "REVOKED"}
        finally:
            con.close()

    def list_credentials(self) -> list[dict[str, Any]]:
        if self.db_path is None:
            return []
        import json

        con = self._connect()
        try:
            rows = con.execute("SELECT * FROM synthetic_credentials ORDER BY created_at DESC").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["allowed_scopes"] = json.loads(d.pop("allowed_scopes_json"))
                out.append(d)
            return out
        finally:
            con.close()
