"""Safdo Shield AI — Local FastAPI Control Plane & Interactive Demo API (v0.2.0 Hardened)."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import uvicorn
from fastapi import Depends, FastAPI
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

from agent_core import SovereignPulseAgent
from core.auth import require_local_token
from core.branding import PLATFORM_NAME, PLATFORM_SUBTITLE, PLATFORM_TAGLINE
from core.models import ActionSpec

app = FastAPI(title=f"{PLATFORM_NAME} — {PLATFORM_SUBTITLE}")
agent = SovereignPulseAgent(db_path=Path("demo_audit.db"), use_local_llm=True)


class TaskRequest(BaseModel):
    user_goal: str
    untrusted_context: str = ""
    recipient: str | None = None
    amount: str | None = None
    currency: str | None = None
    target_resource: str = "local_workspace"


class ApprovalRequest(BaseModel):
    approval_id: str
    approve: bool
    owner_note: str = ""
    approver_id: str = "owner_deepak"
    owner_pin: str | None = None
    revalidation_recipient: str | None = None
    revalidation_amount: str | None = None
    revalidation_tool: str | None = None
    outbound_payload: str | None = None


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"/>
<title>{PLATFORM_NAME} — Local Control Plane</title>
<style>
body{{font-family:Inter,system-ui,sans-serif;background:#0b1020;color:#e6eef8;margin:0;padding:24px;}}
h1{{margin:0 0 6px;color:#38bdf8;}}
.sub{{color:#94a3b8;margin-bottom:20px;}}
.card{{background:#131b31;border:1px solid #243252;border-radius:12px;padding:16px;margin-bottom:16px;}}
</style>
</head>
<body>
<h1>{PLATFORM_NAME}</h1>
<div class="sub">{PLATFORM_TAGLINE}</div>
<div class="card">Local hardened API active. Authenticate mutating calls with <code>X-Safdo-Token</code>.</div>
</body>
</html>"""


@app.get("/api/health")
def api_health() -> dict[str, Any]:
    return {
        "ok": True,
        "platform": PLATFORM_NAME,
        "tagline": PLATFORM_TAGLINE,
        "chain_valid": agent.ledger.verify_chain()["valid"],
    }


@app.post("/api/run")
def api_run(req: TaskRequest, _auth: str = Depends(require_local_token)) -> JSONResponse:
    result = agent.run_task(
        req.user_goal,
        req.untrusted_context,
        recipient=req.recipient,
        amount=req.amount,
        currency=req.currency,
        target_resource=req.target_resource,
    )
    return JSONResponse(result)


@app.post("/api/approve")
def api_approve(req: ApprovalRequest, _auth: str = Depends(require_local_token)) -> JSONResponse:
    reval_spec: ActionSpec | None = None
    if any(x is not None for x in (req.revalidation_recipient, req.revalidation_amount, req.revalidation_tool)):
        ticket = agent.approvals.get_ticket(req.approval_id)
        if ticket and isinstance(ticket.get("action"), dict):
            a = ticket["action"]
            reval_spec = ActionSpec(
                tool=req.revalidation_tool or a.get("tool", ""),
                args=a.get("args", {}),
                target_resource=a.get("target_resource", "local_workspace"),
                amount=req.revalidation_amount if req.revalidation_amount is not None else a.get("amount"),
                currency=a.get("currency"),
                recipient=req.revalidation_recipient if req.revalidation_recipient is not None else a.get("recipient"),
                agent_id=a.get("agent_id", agent.agent_id),
                requester_id=a.get("requester_id", agent.requester_id),
                target_external=bool(a.get("target_external", False)),
            )
    result = agent.resolve_approval(
        req.approval_id,
        req.approve,
        req.owner_note,
        approver_id=req.approver_id,
        owner_pin=req.owner_pin,
        revalidation_spec=reval_spec,
        outbound_payload=req.outbound_payload,
    )
    return JSONResponse(result)


@app.get("/api/audit")
def api_audit() -> JSONResponse:
    return JSONResponse(
        {
            "events": agent.ledger.list_recent(30),
            "verification": agent.ledger.verify_chain(),
            "pending_approvals": agent.approvals.list_tickets(status="PENDING_OWNER_APPROVAL", limit=20),
        }
    )


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8791)
