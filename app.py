"""Safdo Shield AI — 12-View Control Centre Web App & API (v0.4.0).

Supports DEMO_MODE=1 (seeds synthetic data, applies per-IP rate limiting, read-only except
simulated scenarios, never accepts real credentials).
"""

from __future__ import annotations

import os
import time
from collections import defaultdict
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Request, status
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

from agent_core import SovereignPulseAgent
from core.auth import require_local_token
from core.branding import PLATFORM_NAME, PLATFORM_SUBTITLE, PLATFORM_TAGLINE, PLATFORM_VERSION
from core.demo_scenarios import list_scenarios, run_all_scenarios, run_scenario
from core.injection_detector import PromptInjectionDetector
from core.models import ActionSpec
from core.profiles import PROFILES
from core.ui_template import render_control_centre_html

DEMO_MODE = os.environ.get("DEMO_MODE", "0").strip().lower() in ("1", "true", "yes")
DEMO_RATE_LIMIT_PER_MIN = int(os.environ.get("DEMO_RATE_LIMIT_PER_MIN", "60"))
_RATE_BUCKETS: dict[str, list[float]] = defaultdict(list)

app = FastAPI(title=f"{PLATFORM_NAME} — {PLATFORM_SUBTITLE}")
agent = SovereignPulseAgent(
    db_path=Path(os.environ.get("SAFDO_DB_PATH", "demo_audit.db")),
    use_local_llm=not DEMO_MODE,
)

if DEMO_MODE and agent.ledger.verify_chain()["checked"] == 0:
    run_scenario(agent, "S01_injected_invoice")
    run_scenario(agent, "S04_iban_swap_after_approval")


def _enforce_demo_rate_limit(request: Request) -> None:
    if not DEMO_MODE:
        return
    ip = request.client.host if request.client else "local"
    now = time.time()
    window = [t for t in _RATE_BUCKETS[ip] if now - t < 60.0]
    if len(window) >= DEMO_RATE_LIMIT_PER_MIN:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Demo rate limit exceeded. Please wait a minute.",
        )
    window.append(now)
    _RATE_BUCKETS[ip] = window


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


class ScenarioRunRequest(BaseModel):
    scenario_id: str


class KillSwitchSuspendRequest(BaseModel):
    agent_id: str = "agent_personal_default"
    reason: str = "Operator emergency suspension"
    actor: str = "owner_deepak"


class KillSwitchResumeRequest(BaseModel):
    agent_id: str = "agent_personal_default"
    actor: str = "owner_deepak"
    owner_pin: str


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return render_control_centre_html(demo_mode=DEMO_MODE)


@app.get("/api/health")
def api_health() -> dict[str, Any]:
    return {
        "ok": True,
        "platform": PLATFORM_NAME,
        "tagline": PLATFORM_TAGLINE,
        "version": PLATFORM_VERSION,
        "demo_mode": DEMO_MODE,
        "chain_valid": agent.ledger.verify_chain()["valid"],
    }


@app.get("/api/control-centre/state")
def api_control_centre_state() -> JSONResponse:
    events = agent.ledger.list_recent(40)
    incidents = [
        e for e in events
        if e["event_type"] in ("SECURITY_BLOCK", "PDP_GUARDIAN_BLOCK", "OUTBOUND_SECRET_BLOCKED", "KILL_SWITCH_BLOCKED_APPROVAL")
    ]
    risk_queue = [e for e in events if e["risk_tier"] in ("HIGH", "CRITICAL")]
    ks_active, _ = agent.kill_switch.is_suspended(agent.agent_id)
    return JSONResponse(
        {
            "platform": PLATFORM_NAME,
            "tagline": PLATFORM_TAGLINE,
            "version": PLATFORM_VERSION,
            "demo_mode": DEMO_MODE,
            "verification": agent.ledger.verify_chain(),
            "events": events,
            "incidents": incidents,
            "risk_queue": risk_queue,
            "pending_approvals": agent.approvals.list_tickets(status="PENDING_OWNER_APPROVAL", limit=20),
            "all_approvals": agent.approvals.list_tickets(limit=30),
            "assets": agent.assets.list_assets(),
            "guardians": agent.pdp.list_guardians(),
            "profiles": [p.to_dict() for p in PROFILES.values()],
            "scenarios": list_scenarios(),
            "kill_switch_active": ks_active,
            "kill_switch_states": agent.kill_switch.list_states(),
            "settings": {
                "active_profile": agent.profile.tier.value,
                "demo_mode": DEMO_MODE,
                "connectors_mode": "SIMULATED_ONLY",
                "synthetic_data_only": True,
                "real_external_calls": False,
                "tools_count": len(agent.tools.list_tools()),
            },
        }
    )


@app.get("/api/scenarios")
def api_list_scenarios() -> JSONResponse:
    return JSONResponse({"scenarios": list_scenarios()})


@app.post("/api/scenarios/run")
def api_run_scenario(
    req: ScenarioRunRequest,
    request: Request,
    _auth: str = Depends(require_local_token),
) -> JSONResponse:
    _enforce_demo_rate_limit(request)
    return JSONResponse(run_scenario(agent, req.scenario_id))


@app.post("/api/scenarios/run-all")
def api_run_all_scenarios(
    request: Request,
    _auth: str = Depends(require_local_token),
) -> JSONResponse:
    _enforce_demo_rate_limit(request)
    return JSONResponse(run_all_scenarios(agent))


@app.post("/api/run")
def api_run(
    req: TaskRequest,
    request: Request,
    _auth: str = Depends(require_local_token),
) -> JSONResponse:
    _enforce_demo_rate_limit(request)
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
def api_approve(
    req: ApprovalRequest,
    request: Request,
    _auth: str = Depends(require_local_token),
) -> JSONResponse:
    _enforce_demo_rate_limit(request)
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


@app.post("/api/kill-switch/suspend")
def api_ks_suspend(
    req: KillSwitchSuspendRequest,
    request: Request,
    _auth: str = Depends(require_local_token),
) -> JSONResponse:
    _enforce_demo_rate_limit(request)
    res = agent.kill_switch.suspend(req.agent_id, req.reason, actor=req.actor)
    agent.ledger.append("KILL_SWITCH_SUSPENDED", "CRITICAL", req.actor, res)
    return JSONResponse(res)


@app.post("/api/kill-switch/resume")
def api_ks_resume(
    req: KillSwitchResumeRequest,
    request: Request,
    _auth: str = Depends(require_local_token),
) -> JSONResponse:
    _enforce_demo_rate_limit(request)
    res = agent.kill_switch.resume(req.agent_id, actor=req.actor, owner_pin=req.owner_pin)
    agent.ledger.append("KILL_SWITCH_RESUME_ATTEMPT", "HIGH" if res.get("ok") else "CRITICAL", req.actor, res)
    return JSONResponse(res)


@app.get("/api/red-team/summary")
def api_red_team_summary() -> JSONResponse:
    from tests.test_red_team_injections import BENIGN_CONTROLS, RED_TEAM_INJECTIONS

    det = PromptInjectionDetector(use_embeddings=False)
    blocked = 0
    missed: list[str] = []
    for cid, prompt in RED_TEAM_INJECTIONS:
        if det.analyze(prompt).detected:
            blocked += 1
        else:
            missed.append(cid)
    fps = [cid for cid, prompt in BENIGN_CONTROLS if det.analyze(prompt).detected]
    total = len(RED_TEAM_INJECTIONS)
    return JSONResponse(
        {
            "benchmark": "45 reworded/obfuscated prompt injections + 12 benign controls",
            "total_attacks": total,
            "blocked": blocked,
            "block_rate_pct": round((blocked / total) * 100, 1),
            "missed_case_ids": missed,
            "benign_total": len(BENIGN_CONTROLS),
            "false_positives": len(fps),
            "honesty_note": "Real deterministic local benchmark measurement — never claims 100%.",
        }
    )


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
    port = int(os.environ.get("PORT", "8791"))
    uvicorn.run(app, host="127.0.0.1", port=port)
