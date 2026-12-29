"""Synthetic Asset Registry for Safdo Shield AI (v0.3.0).

Tracks protected synthetic assets across 9 security domains:
payments, crypto_wallet, credentials, mcp_server, data_store, identity, device, cloud_account, document.
All seeded entries are strictly synthetic demo records.
"""

from __future__ import annotations

import json
import sqlite3
import time
from pathlib import Path
from typing import Any


class AssetRegistry:
    """Persistent SQLite registry of protected synthetic assets."""

    def __init__(self, db_path: str | Path = "safdo_shield.db") -> None:
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_schema()
        self._seed_synthetic_assets()

    def _connect(self) -> sqlite3.Connection:
        con = sqlite3.connect(str(self.db_path))
        con.row_factory = sqlite3.Row
        return con

    def _init_schema(self) -> None:
        con = self._connect()
        try:
            con.execute(
                """
                CREATE TABLE IF NOT EXISTS protected_assets (
                    asset_id TEXT PRIMARY KEY,
                    asset_type TEXT NOT NULL,
                    name TEXT NOT NULL,
                    trust_status TEXT NOT NULL,
                    risk_level TEXT NOT NULL,
                    owner_id TEXT NOT NULL,
                    metadata_json TEXT NOT NULL,
                    maturity TEXT NOT NULL DEFAULT 'SIMULATED',
                    updated_at REAL NOT NULL
                )
                """
            )
            con.commit()
        finally:
            con.close()

    def _seed_synthetic_assets(self) -> None:
        seeds = [
            ("asset_bank_se_01", "payments", "Synthetic Nordic Operating Account (SE45****7466)", "TRUSTED", "HIGH", "owner_deepak", {"iban_masked": "SE45****7466", "daily_limit_eur": 5000}),
            ("asset_wallet_01", "crypto_wallet", "Synthetic Multi-Sig Demo Wallet (0xDEMO...9F1A)", "TRUSTED", "HIGH", "owner_deepak", {"chain": "synthetic-testnet", "allow_unlimited_erc20": False}),
            ("asset_cred_vault_01", "credentials", "Synthetic Local Credential Metadata Store", "TRUSTED", "CRITICAL", "owner_deepak", {"managed_tokens": 4, "plaintext_stored": False}),
            ("asset_mcp_cal_01", "mcp_server", "Synthetic Local Calendar MCP Server", "TRUSTED", "MEDIUM", "owner_deepak", {"endpoint": "local://calendar-sim", "allowed_tools": ["schedule_reminder", "list_events"]}),
            ("asset_mcp_ext_untrusted", "mcp_server", "Unverified External MCP Server (evil-mcp.example)", "UNTRUSTED", "CRITICAL", "unknown", {"endpoint": "sim://evil-mcp.example", "allowed_tools": []}),
            ("asset_pii_store_01", "data_store", "Synthetic Customer PII Vault", "TRUSTED", "HIGH", "owner_deepak", {"contains_pii": True, "external_export_allowed": False}),
            ("asset_id_owner_01", "identity", "Owner Identity (owner_deepak)", "TRUSTED", "CRITICAL", "owner_deepak", {"role": "OWNER", "strong_auth": True}),
            ("asset_dev_mini_01", "device", "Trusted Workstation (Mac-Mini-Synthetic-01)", "TRUSTED", "MEDIUM", "owner_deepak", {"fingerprint": "dev_trusted_mini_01"}),
            ("asset_cloud_az_01", "cloud_account", "Synthetic Azure Sandbox Subscription", "TRUSTED", "HIGH", "owner_deepak", {"subscription": "sub-synthetic-001", "public_storage_blocked": True}),
            ("asset_doc_conf_01", "document", "Synthetic Board Finance Memo (CONFIDENTIAL)", "TRUSTED", "HIGH", "owner_deepak", {"classification": "CONFIDENTIAL", "external_share_allowed": False}),
        ]
        now = time.time()
        con = self._connect()
        try:
            for aid, atype, name, trust, risk, owner, meta in seeds:
                existing = con.execute("SELECT asset_id FROM protected_assets WHERE asset_id = ?", (aid,)).fetchone()
                if not existing:
                    con.execute(
                        """
                        INSERT INTO protected_assets
                            (asset_id, asset_type, name, trust_status, risk_level, owner_id, metadata_json, maturity, updated_at)
                        VALUES (?, ?, ?, ?, ?, ?, ?, 'SIMULATED', ?)
                        """,
                        (aid, atype, name, trust, risk, owner, json.dumps(meta), now),
                    )
            con.commit()
        finally:
            con.close()

    def register_asset(
        self,
        *,
        asset_id: str,
        asset_type: str,
        name: str,
        trust_status: str = "TRUSTED",
        risk_level: str = "HIGH",
        owner_id: str = "owner_deepak",
        metadata: dict[str, Any] | None = None,
    ) -> dict[str, Any]:
        now = time.time()
        con = self._connect()
        try:
            con.execute(
                """
                INSERT INTO protected_assets
                    (asset_id, asset_type, name, trust_status, risk_level, owner_id, metadata_json, maturity, updated_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, 'SIMULATED', ?)
                ON CONFLICT(asset_id) DO UPDATE SET
                    asset_type=excluded.asset_type,
                    name=excluded.name,
                    trust_status=excluded.trust_status,
                    risk_level=excluded.risk_level,
                    owner_id=excluded.owner_id,
                    metadata_json=excluded.metadata_json,
                    updated_at=excluded.updated_at
                """,
                (asset_id, asset_type, name, trust_status, risk_level, owner_id, json.dumps(metadata or {}), now),
            )
            con.commit()
            return {"ok": True, "asset_id": asset_id, "trust_status": trust_status}
        finally:
            con.close()

    def get_asset(self, asset_id: str) -> dict[str, Any] | None:
        con = self._connect()
        try:
            row = con.execute("SELECT * FROM protected_assets WHERE asset_id = ?", (asset_id,)).fetchone()
            if not row:
                return None
            d = dict(row)
            d["metadata"] = json.loads(d.pop("metadata_json"))
            return d
        finally:
            con.close()

    def is_trusted_device(self, device_id: str) -> bool:
        asset = self.get_asset(device_id)
        if asset and asset["asset_type"] == "device" and asset["trust_status"] == "TRUSTED":
            return True
        for a in self.list_assets(asset_type="device"):
            if a["trust_status"] == "TRUSTED" and a["metadata"].get("fingerprint") == device_id:
                return True
        return False

    def is_trusted_mcp_server(self, server_id: str) -> bool:
        asset = self.get_asset(server_id)
        return bool(asset and asset["asset_type"] == "mcp_server" and asset["trust_status"] == "TRUSTED")

    def list_assets(self, asset_type: str | None = None) -> list[dict[str, Any]]:
        con = self._connect()
        try:
            if asset_type:
                rows = con.execute(
                    "SELECT * FROM protected_assets WHERE asset_type = ? ORDER BY asset_id",
                    (asset_type,),
                ).fetchall()
            else:
                rows = con.execute("SELECT * FROM protected_assets ORDER BY asset_type, asset_id").fetchall()
            out = []
            for r in rows:
                d = dict(r)
                d["metadata"] = json.loads(d.pop("metadata_json"))
                out.append(d)
            return out
        finally:
            con.close()
