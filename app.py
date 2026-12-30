"""Safdo Shield AI — 12-View Control Centre Web App & API (v0.4.0).

Supports DEMO_MODE=1 (seeds synthetic data, applies per-IP rate limiting, read-only except
simulated scenarios, never accepts real credentials).
"""

from __future__ import annotations

import os
import time
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import Depends, FastAPI, HTTPException, Request, Response, status
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel

from agent_core import SovereignPulseAgent
from core import demo_sessions, rbac
from core.auth import verify_api_token
from core.branding import PLATFORM_NAME, PLATFORM_SUBTITLE, PLATFORM_TAGLINE, PLATFORM_VERSION
from core.crypto_checks import (
    check_token_authenticity,
    list_verified_tokens,
    propose_allowance_revoke,
    scan_wallet_allowances,
)
from core.demo_scenarios import list_scenarios, run_all_scenarios, run_scenario
from core.guard_engine import GuardEngine
from core.guard_schema import AgentAction
from core.injection_detector import PromptInjectionDetector
from core.integrations_catalog import DOMAIN_PACK_SAMPLES, FRAMEWORK_INTEGRATIONS
from core.models import ActionSpec
from core.profiles import PROFILES
from core.real_incident_replays import (
    list_real_incident_replays,
    run_all_real_incident_replays,
    run_real_incident_replay,
)
from core.safdo_guide import SafdoGuide
from core.ui_template import render_control_centre_html

DEMO_MODE = os.environ.get("DEMO_MODE", "0").strip().lower() in ("1", "true", "yes")
DEMO_RATE_LIMIT_PER_MIN = int(os.environ.get("DEMO_RATE_LIMIT_PER_MIN", "60"))
_RATE_BUCKETS: dict[str, list[float]] = defaultdict(list)

app = FastAPI(title=f"{PLATFORM_NAME} — {PLATFORM_SUBTITLE}")
agent = SovereignPulseAgent(
    db_path=Path(os.environ.get("SAFDO_DB_PATH", "demo_audit.db")),
    use_local_llm=not DEMO_MODE,
)
guard_engine = GuardEngine.from_agent(agent)
safdo_guide = SafdoGuide(guard_engine=guard_engine, demo_mode=DEMO_MODE, use_local_llm=False)

MAX_REQUEST_BODY_BYTES = int(os.environ.get("SAFDO_MAX_REQUEST_BYTES", "262144"))
PUBLIC_RATE_LIMIT_PER_MIN = int(os.environ.get("SAFDO_RATE_LIMIT_PER_MIN", str(DEMO_RATE_LIMIT_PER_MIN if DEMO_MODE else 120)))
_PUBLIC_RATE_BUCKETS: dict[str, list[float]] = defaultdict(list)

SECURITY_HEADERS: dict[str, str] = {
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "no-referrer",
    "X-Frame-Options": "DENY",
    "Permissions-Policy": "camera=(), microphone=(), geolocation=()",
    "Content-Security-Policy": (
        "default-src 'self'; " + ("script-src 'self' 'unsafe-inline' 'unsafe-eval'; " if os.environ.get("SAFDO_CSP_ALLOW_EVAL", "0").strip() == "1" else "script-src 'self' 'unsafe-inline'; ") + "style-src 'self' 'unsafe-inline'; "
        "img-src 'self' data:; "
        "connect-src 'self'; "
        "frame-ancestors 'none'; "
        "base-uri 'self'; "
        "form-action 'self'"
    ),
}


@app.middleware("http")
async def _security_and_size_middleware(request: Request, call_next: Any) -> Response:
    cl_header = request.headers.get("content-length")
    if cl_header:
        try:
            if int(cl_header) > MAX_REQUEST_BODY_BYTES:
                resp = JSONResponse(
                    status_code=getattr(status, "HTTP_413_CONTENT_TOO_LARGE", 413),
                    content={"detail": f"Request body exceeds {MAX_REQUEST_BODY_BYTES} byte limit."},
                )
                for hk, hv in SECURITY_HEADERS.items():
                    resp.headers.setdefault(hk, hv)
                return resp
        except ValueError:
            pass
    if request.method in ("POST", "PUT", "PATCH"):
        body = await request.body()
        if len(body) > MAX_REQUEST_BODY_BYTES:
            resp = JSONResponse(
                status_code=getattr(status, "HTTP_413_CONTENT_TOO_LARGE", 413),
                content={"detail": f"Request body exceeds {MAX_REQUEST_BODY_BYTES} byte limit."},
            )
            for hk, hv in SECURITY_HEADERS.items():
                resp.headers.setdefault(hk, hv)
            return resp
    response = await call_next(request)
    for hk, hv in SECURITY_HEADERS.items():
        response.headers.setdefault(hk, hv)
    return response


def _enforce_public_rate_limit(request: Request, *, bucket: str = "public") -> None:
    if os.environ.get("SAFDO_DISABLE_RATE_LIMIT", "0").strip() == "1":
        return
    ip = request.client.host if request.client else "local"
    key = f"{bucket}:{ip}"
    now = time.time()
    limit = PUBLIC_RATE_LIMIT_PER_MIN
    window = [t for t in _PUBLIC_RATE_BUCKETS[key] if now - t < 60.0]
    if len(window) >= limit:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded. Please wait a minute before retrying.",
        )
    window.append(now)
    _PUBLIC_RATE_BUCKETS[key] = window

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


@dataclass
class Principal:
    """Who is calling a protected endpoint: the local API token or a demo session role."""

    kind: str  # "token" or "session"
    role: str
    user_id: str

    @property
    def full_access(self) -> bool:
        return self.kind == "token"


def _session_token_from(request: Request) -> str | None:
    header = request.headers.get(demo_sessions.SESSION_HEADER)
    if header:
        return header.strip()
    return request.cookies.get(demo_sessions.SESSION_COOKIE)


def get_principal(request: Request) -> Principal | None:
    """Resolve the caller. The X-Safdo-Token path keeps working exactly as before."""
    if verify_api_token(
        x_safdo_token=request.headers.get("X-Safdo-Token"),
        authorization=request.headers.get("Authorization"),
    ):
        return Principal(kind="token", role="owner", user_id="local_api_token")
    if DEMO_MODE:
        claims = demo_sessions.verify_session(_session_token_from(request))
        if claims:
            return Principal(kind="session", role=str(claims["role"]), user_id=str(claims.get("sub", "")))
    return None


def require_principal(request: Request) -> Principal:
    principal = get_principal(request)
    if principal is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized: valid X-Safdo-Token, Bearer token or demo session required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return principal


PRINCIPAL_DEP = Depends(require_principal)


def _deny(principal: Principal, action: str, reason: str) -> None:
    agent.ledger.append(
        "RBAC_ACCESS_DENIED",
        "HIGH",
        principal.user_id,
        {"role": principal.role, "action": action, "reason": reason},
    )
    raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Role '{rbac.role_label(principal.role)}' is not allowed to {reason}.")


def authorize(principal: Principal, permission: str, action: str) -> None:
    """Server-side RBAC check for demo sessions. The API token keeps full local rights."""
    if principal.full_access:
        return
    if not rbac.has_permission(principal.role, permission):
        _deny(principal, action, action.replace("_", " "))


def _require_demo_mode() -> None:
    if not DEMO_MODE:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Not found")


def _session_payload(role: str) -> dict[str, Any]:
    return {
        "role": role,
        "label": rbac.role_label(role),
        "user_id": rbac.ROLES[role]["user_id"],
        "permissions": rbac.permissions_for(role),
        "views": rbac.views_for(role),
        "expires_in": demo_sessions.SESSION_TTL_SECONDS,
    }


def _set_session_cookie(response: Response, token: str) -> None:
    response.set_cookie(
        demo_sessions.SESSION_COOKIE,
        token,
        max_age=demo_sessions.SESSION_TTL_SECONDS,
        httponly=True,
        samesite="strict",
        path="/",
    )


class DemoLoginRequest(BaseModel):
    role: str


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
    principal: Principal = PRINCIPAL_DEP,
) -> JSONResponse:
    _enforce_demo_rate_limit(request)
    authorize(principal, rbac.PERM_RUN_SCENARIO, "run_scenarios")
    return JSONResponse(run_scenario(agent, req.scenario_id))


@app.post("/api/scenarios/run-all")
def api_run_all_scenarios(
    request: Request,
    principal: Principal = PRINCIPAL_DEP,
) -> JSONResponse:
    _enforce_demo_rate_limit(request)
    authorize(principal, rbac.PERM_RUN_SCENARIO, "run_scenarios")
    return JSONResponse(run_all_scenarios(agent))


@app.post("/api/run")
def api_run(
    req: TaskRequest,
    request: Request,
    principal: Principal = PRINCIPAL_DEP,
) -> JSONResponse:
    _enforce_demo_rate_limit(request)
    authorize(principal, rbac.PERM_RUN_TASK, "run_tasks")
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
    principal: Principal = PRINCIPAL_DEP,
) -> JSONResponse:
    _enforce_demo_rate_limit(request)
    if not principal.full_access:
        ticket = agent.approvals.get_ticket(req.approval_id)
        tier = str(ticket.get("risk_tier")) if ticket else None
        needed = rbac.approval_permission_for_tier(tier) if ticket else rbac.PERM_APPROVE_LOW_MEDIUM
        if ticket is None and not (
            rbac.has_permission(principal.role, rbac.PERM_APPROVE_LOW_MEDIUM)
            or rbac.has_permission(principal.role, rbac.PERM_APPROVE_CRITICAL)
        ):
            _deny(principal, "decide_approval", "decide approvals")
        if ticket is not None:
            authorize(principal, needed, "approve_critical_actions" if needed == rbac.PERM_APPROVE_CRITICAL else "decide_approvals")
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
    principal: Principal = PRINCIPAL_DEP,
) -> JSONResponse:
    _enforce_demo_rate_limit(request)
    authorize(principal, rbac.PERM_KILL_SUSPEND, "suspend_the_kill_switch")
    res = agent.kill_switch.suspend(req.agent_id, req.reason, actor=req.actor)
    agent.ledger.append("KILL_SWITCH_SUSPENDED", "CRITICAL", req.actor, res)
    return JSONResponse(res)


@app.post("/api/kill-switch/resume")
def api_ks_resume(
    req: KillSwitchResumeRequest,
    request: Request,
    principal: Principal = PRINCIPAL_DEP,
) -> JSONResponse:
    _enforce_demo_rate_limit(request)
    authorize(principal, rbac.PERM_KILL_RESUME, "resume_the_kill_switch")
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


@app.get("/api/auth/demo-users")
def api_demo_users() -> JSONResponse:
    _require_demo_mode()
    return JSONResponse({"demo_users_notice": "Demo users, synthetic only", "users": rbac.demo_users()})


@app.post("/api/auth/demo-login")
def api_demo_login(req: DemoLoginRequest) -> JSONResponse:
    _require_demo_mode()
    role = req.role.strip()
    if not rbac.is_known_role(role):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown demo role.")
    token = demo_sessions.issue_session(role)
    agent.ledger.append("DEMO_LOGIN", "LOW", rbac.ROLES[role]["user_id"], {"role": role, "synthetic": True})
    response = JSONResponse(_session_payload(role))
    _set_session_cookie(response, token)
    return response


@app.post("/api/auth/switch-role")
def api_switch_role(req: DemoLoginRequest, request: Request) -> JSONResponse:
    _require_demo_mode()
    role = req.role.strip()
    if not rbac.is_known_role(role):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Unknown demo role.")
    previous = demo_sessions.verify_session(_session_token_from(request))
    token = demo_sessions.issue_session(role)
    agent.ledger.append(
        "DEMO_ROLE_SWITCH",
        "LOW",
        rbac.ROLES[role]["user_id"],
        {"from_role": previous["role"] if previous else None, "to_role": role, "synthetic": True},
    )
    response = JSONResponse(_session_payload(role))
    _set_session_cookie(response, token)
    return response


@app.get("/api/auth/session")
def api_session(request: Request) -> JSONResponse:
    """Report the current demo session, or an anonymous marker (200) so the UI can show the login screen."""
    _require_demo_mode()
    claims = demo_sessions.verify_session(_session_token_from(request))
    if not claims:
        return JSONResponse({"role": None, "authenticated": False})
    payload = _session_payload(str(claims["role"]))
    payload["authenticated"] = True
    return JSONResponse(payload)


@app.post("/api/auth/logout")
def api_logout(request: Request) -> JSONResponse:
    _require_demo_mode()
    claims = demo_sessions.verify_session(_session_token_from(request))
    if claims:
        agent.ledger.append("DEMO_LOGOUT", "LOW", str(claims.get("sub", "")), {"role": claims["role"], "synthetic": True})
    response = JSONResponse({"ok": True})
    response.delete_cookie(demo_sessions.SESSION_COOKIE, path="/")
    return response


@app.get("/api/audit/export")
def api_audit_export(principal: Principal = PRINCIPAL_DEP) -> JSONResponse:
    authorize(principal, rbac.PERM_EXPORT_EVIDENCE, "export_evidence")
    agent.ledger.append("EVIDENCE_EXPORTED", "LOW", principal.user_id, {"role": principal.role, "via": principal.kind})
    return JSONResponse(
        {
            "platform": PLATFORM_NAME,
            "exported_by_role": principal.role,
            "synthetic_data_only": True,
            "verification": agent.ledger.verify_chain(),
            "events": agent.ledger.list_recent(500),
        }
    )




@app.get("/api/v1/guard/packs")
def api_v1_guard_packs() -> JSONResponse:
    """List registered pluggable domain packs and their honest status labels."""
    packs = [{**pk, "sample_action": DOMAIN_PACK_SAMPLES.get(pk["pack_id"])} for pk in guard_engine.list_packs()]
    return JSONResponse({"packs": packs, "count": len(packs)})


@app.post("/api/v1/guard/decide")
def api_v1_guard_decide(
    action: AgentAction,
    request: Request,
    principal: Principal = PRINCIPAL_DEP,
) -> JSONResponse:
    """Framework-agnostic decision endpoint for any multi-agent system."""
    _enforce_public_rate_limit(request, bucket="decide")
    _enforce_demo_rate_limit(request)
    authorize(principal, rbac.PERM_RUN_TASK, "run_tasks")
    decision = guard_engine.decide(action)
    return JSONResponse(decision.model_dump())


@app.get("/api/v1/guard/decision/{decision_id}")
def api_v1_guard_get_decision(
    decision_id: str,
    principal: Principal = PRINCIPAL_DEP,
) -> JSONResponse:
    """Fetch a previously recorded guard decision by decision_id."""
    decision = guard_engine.get_decision(decision_id)
    if decision is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Decision not found")
    return JSONResponse(decision.model_dump())


@app.post("/api/v1/guard/approve")
def api_v1_guard_approve(
    req: ApprovalRequest,
    request: Request,
    principal: Principal = PRINCIPAL_DEP,
) -> JSONResponse:
    """Resolve a guard approval ticket (reuses /api/approve RBAC & single-use payload-bound engine)."""
    return api_approve(req=req, request=request, principal=principal)




class ReplayRunRequest(BaseModel):
    replay_id: str


@app.get("/api/v1/guard/integrations")
def api_v1_guard_integrations() -> JSONResponse:
    """Return framework integration matrix, honest status labels, and code snippets."""
    return JSONResponse({
        "integrations": FRAMEWORK_INTEGRATIONS,
        "count": len(FRAMEWORK_INTEGRATIONS),
        "samples": DOMAIN_PACK_SAMPLES,
    })


@app.get("/api/v1/replays")
def api_v1_list_replays() -> JSONResponse:
    """List cross-domain real-incident replays (SIMULATED)."""
    replays = list_real_incident_replays()
    return JSONResponse({"replays": replays, "count": len(replays), "status": "SIMULATED"})


@app.post("/api/v1/replays/run")
def api_v1_run_replay(
    req: ReplayRunRequest,
    request: Request,
    principal: Principal = PRINCIPAL_DEP,
) -> JSONResponse:
    """Run one cross-domain real-incident replay through GuardEngine."""
    _enforce_demo_rate_limit(request)
    authorize(principal, rbac.PERM_RUN_SCENARIO, "run_scenarios")
    try:
        res = run_real_incident_replay(guard_engine, req.replay_id)
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return JSONResponse(res)


@app.post("/api/v1/replays/run-all")
def api_v1_run_all_replays(
    request: Request,
    principal: Principal = PRINCIPAL_DEP,
) -> JSONResponse:
    """Run all 10 cross-domain real-incident replays through GuardEngine."""
    _enforce_demo_rate_limit(request)
    authorize(principal, rbac.PERM_RUN_SCENARIO, "run_scenarios")
    return JSONResponse(run_all_real_incident_replays(guard_engine))




class GuideAskRequest(BaseModel):
    question: str
    mode: str = "customer"
    decision_id: str | None = None


class TokenCheckRequest(BaseModel):
    symbol: str
    name: str = ""
    contract: str
    verified_source: bool = True
    proxy_upgradeable: bool = False
    sell_restricted: bool = False
    liquidity_usd: float = 1_000_000.0
    liquidity_locked: bool = True


class AllowanceRevokeRequest(BaseModel):
    allowance_id: str


@app.post("/api/v1/guide/ask")
def api_v1_guide_ask(
    req: GuideAskRequest,
    request: Request,
    principal: Principal = PRINCIPAL_DEP,
) -> JSONResponse:
    """Grounded, read-only Safdo Guide assistant (safe for Judge and Auditor)."""
    _enforce_public_rate_limit(request, bucket="guide")
    _ = principal  # authenticated principal verified; strictly read-only
    return JSONResponse(safdo_guide.ask(req.question, mode=req.mode, decision_id=req.decision_id))


@app.get("/api/v1/guide/explain/{decision_id}")
def api_v1_guide_explain(
    decision_id: str,
    request: Request,
    mode: str = "customer",
    principal: Principal = PRINCIPAL_DEP,
) -> JSONResponse:
    """Explain a recorded guard decision or approval ticket in the chosen mode (read-only)."""
    _enforce_public_rate_limit(request, bucket="guide")
    _ = principal
    res = safdo_guide.explain_decision(decision_id, mode=mode)
    if not res.get("found"):
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Decision or approval ticket not found")
    return JSONResponse(res)


@app.get("/api/v1/crypto/registry")
def api_v1_crypto_registry() -> JSONResponse:
    """Return synthetic verified-token registry and try-it presets (SIMULATED)."""
    return JSONResponse(list_verified_tokens())


@app.post("/api/v1/crypto/token-check")
def api_v1_crypto_token_check(
    req: TokenCheckRequest,
    request: Request,
    principal: Principal = PRINCIPAL_DEP,
) -> JSONResponse:
    """Evaluate a synthetic token for impersonation, proxy, honeypot, and liquidity risks (SIMULATED)."""
    _enforce_public_rate_limit(request, bucket="crypto")
    _ = principal
    return JSONResponse(
        check_token_authenticity(
            symbol=req.symbol,
            name=req.name,
            contract=req.contract,
            verified_source=req.verified_source,
            proxy_upgradeable=req.proxy_upgradeable,
            sell_restricted=req.sell_restricted,
            liquidity_usd=req.liquidity_usd,
            liquidity_locked=req.liquidity_locked,
        )
    )


@app.get("/api/v1/crypto/allowances")
def api_v1_crypto_allowances(
    request: Request,
    wallet: str | None = None,
    principal: Principal = PRINCIPAL_DEP,
) -> JSONResponse:
    """Scan synthetic wallet ERC-20 allowances for unlimited, stale, or risky spenders (SIMULATED)."""
    _enforce_public_rate_limit(request, bucket="crypto")
    _ = principal
    return JSONResponse(scan_wallet_allowances(wallet=wallet))


@app.post("/api/v1/crypto/allowances/propose-revoke")
def api_v1_crypto_propose_revoke(
    req: AllowanceRevokeRequest,
    request: Request,
    principal: Principal = PRINCIPAL_DEP,
) -> JSONResponse:
    """Propose revoking a synthetic allowance via GuardEngine (requires human approval; SIMULATED)."""
    _enforce_public_rate_limit(request, bucket="crypto")
    _enforce_demo_rate_limit(request)
    authorize(principal, rbac.PERM_RUN_TASK, "run_tasks")
    try:
        res = propose_allowance_revoke(guard_engine, req.allowance_id, agent_id=f"ui_{principal.user_id}")
    except KeyError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    return JSONResponse(res)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", "8791"))
    uvicorn.run(app, host="127.0.0.1", port=port)
