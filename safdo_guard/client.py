"""Lightweight Python client for Safdo Shield AI (REST and in-process modes).

Zero heavy dependencies: uses Python's standard library for REST calls, or invokes
core.guard_engine.GuardEngine directly when in_process=True.
"""

from __future__ import annotations

import json
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path
from typing import Any

from core.auth import DEFAULT_SYNTHETIC_LOCAL_TOKEN
from core.guard_engine import GuardEngine
from core.guard_schema import AgentAction, Decision
from safdo_guard.exceptions import SafdoError

TransportFn = Callable[[str, str, dict[str, Any] | None, dict[str, str]], dict[str, Any]]


class SafdoClient:
    """Framework-agnostic client for Safdo Shield AI guard decisions."""

    def __init__(
        self,
        *,
        base_url: str = "http://127.0.0.1:8791",
        token: str | None = None,
        in_process: bool = False,
        engine: GuardEngine | None = None,
        db_path: str | Path | None = None,
        timeout: float = 10.0,
        transport: TransportFn | None = None,
    ) -> None:
        self.base_url = base_url.rstrip("/")
        self.token = token or DEFAULT_SYNTHETIC_LOCAL_TOKEN
        self.in_process = in_process or (engine is not None)
        self.timeout = timeout
        self._transport = transport
        self._engine: GuardEngine | None = engine
        if self.in_process and self._engine is None:
            self._engine = GuardEngine.from_db(db_path or "safdo_guard_sdk.db")

    @property
    def engine(self) -> GuardEngine | None:
        return self._engine

    def _headers(self) -> dict[str, str]:
        return {
            "Content-Type": "application/json",
            "X-Safdo-Token": self.token,
        }

    def _http_json(self, method: str, path: str, payload: dict[str, Any] | None = None) -> dict[str, Any]:
        if self._transport is not None:
            return self._transport(method, path, payload, self._headers())
        url = f"{self.base_url}{path}"
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        req = urllib.request.Request(url, data=data, headers=self._headers(), method=method)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as resp:  # nosec B310
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="replace")
            raise SafdoError(f"Safdo API HTTP {exc.code} on {method} {path}: {body}") from exc
        except urllib.error.URLError as exc:
            raise SafdoError(f"Safdo API connection error on {method} {path}: {exc}") from exc

    def decide(self, action: AgentAction | dict[str, Any]) -> Decision:
        """Evaluate an AgentAction and return a deterministic Decision."""
        model = action if isinstance(action, AgentAction) else AgentAction.model_validate(action)
        if self.in_process:
            assert self._engine is not None
            return self._engine.decide(model)
        data = self._http_json("POST", "/api/v1/guard/decide", model.model_dump())
        return Decision.model_validate(data)

    def get_decision(self, decision_id: str) -> Decision | None:
        """Retrieve a previously recorded decision by decision_id."""
        if self.in_process:
            assert self._engine is not None
            return self._engine.get_decision(decision_id)
        data = self._http_json("GET", f"/api/v1/guard/decision/{decision_id}")
        return Decision.model_validate(data)

    def list_packs(self) -> list[dict[str, Any]]:
        """List registered domain packs and their status labels."""
        if self.in_process:
            assert self._engine is not None
            return self._engine.list_packs()
        data = self._http_json("GET", "/api/v1/guard/packs")
        return list(data.get("packs", []))

    def resolve_approval(
        self,
        approval_id: str,
        approve: bool,
        *,
        owner_note: str = "",
        approver_id: str = "owner_deepak",
        owner_pin: str | None = None,
        revalidation_action: AgentAction | None = None,
        revalidation_recipient: str | None = None,
        revalidation_amount: str | None = None,
        revalidation_tool: str | None = None,
    ) -> dict[str, Any]:
        """Resolve a single-use human approval ticket (in-process or via REST)."""
        if self.in_process:
            assert self._engine is not None
            return self._engine.resolve_approval(
                approval_id=approval_id,
                approve=approve,
                owner_note=owner_note,
                approver_id=approver_id,
                owner_pin=owner_pin,
                revalidation_action=revalidation_action,
            )
        payload: dict[str, Any] = {
            "approval_id": approval_id,
            "approve": approve,
            "owner_note": owner_note,
            "approver_id": approver_id,
            "owner_pin": owner_pin,
            "revalidation_recipient": revalidation_recipient,
            "revalidation_amount": revalidation_amount,
            "revalidation_tool": revalidation_tool,
        }
        return self._http_json("POST", "/api/v1/guard/approve", payload)
