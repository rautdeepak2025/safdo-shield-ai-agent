"""Role-based access control for Safdo Shield AI demo users (synthetic only).

One place maps each demo role to its server-side permissions and visible views.
The API token path (X-Safdo-Token) keeps full local-operator rights, as before.
"""

from __future__ import annotations

from typing import Any

PERM_RUN_TASK = "run_task"
PERM_RUN_SCENARIO = "run_scenario"
PERM_APPROVE_LOW_MEDIUM = "approve_low_medium"
PERM_APPROVE_CRITICAL = "approve_critical"
PERM_KILL_SUSPEND = "kill_suspend"
PERM_KILL_RESUME = "kill_resume"
PERM_EXPORT_EVIDENCE = "export_evidence"

ALL_PERMISSIONS = (
    PERM_RUN_TASK,
    PERM_RUN_SCENARIO,
    PERM_APPROVE_LOW_MEDIUM,
    PERM_APPROVE_CRITICAL,
    PERM_KILL_SUSPEND,
    PERM_KILL_RESUME,
    PERM_EXPORT_EVIDENCE,
)

ALL_VIEWS = (
    "overview",
    "activity",
    "risk-queue",
    "approvals",
    "assets",
    "guardians",
    "domain-packs",
    "integrations",
    "policies",
    "audit",
    "incidents",
    "red-team",
    "kill-switch",
    "settings",
)

ROLES: dict[str, dict[str, Any]] = {
    "owner": {
        "label": "Owner",
        "user_id": "demo_owner",
        "permissions": list(ALL_PERMISSIONS),
        "views": list(ALL_VIEWS),
    },
    "family_approver": {
        "label": "Family member / Approver",
        "user_id": "demo_family_approver",
        "permissions": [PERM_APPROVE_LOW_MEDIUM],
        "views": ["overview", "approvals", "assets", "policies", "settings"],
    },
    "security_analyst": {
        "label": "Security analyst",
        "user_id": "demo_security_analyst",
        "permissions": [PERM_RUN_SCENARIO],
        "views": ["overview", "risk-queue", "guardians", "domain-packs", "integrations", "audit", "incidents", "red-team", "settings"],
    },
    "auditor": {
        "label": "Auditor",
        "user_id": "demo_auditor",
        "permissions": [PERM_EXPORT_EVIDENCE],
        "views": ["overview", "domain-packs", "integrations", "audit", "settings"],
    },
    "agent_operator": {
        "label": "Agent operator",
        "user_id": "demo_agent_operator",
        "permissions": [PERM_RUN_TASK, PERM_RUN_SCENARIO, PERM_KILL_SUSPEND],
        "views": ["overview", "activity", "assets", "guardians", "domain-packs", "integrations", "kill-switch", "settings"],
    },
    "judge_viewer": {
        "label": "Judge (read-only viewer)",
        "user_id": "demo_judge_viewer",
        "permissions": [],
        "views": list(ALL_VIEWS),
    },
}


def is_known_role(role: str) -> bool:
    return role in ROLES


def role_label(role: str) -> str:
    return str(ROLES.get(role, {}).get("label", role))


def permissions_for(role: str) -> list[str]:
    return list(ROLES.get(role, {}).get("permissions", []))


def views_for(role: str) -> list[str]:
    return list(ROLES.get(role, {}).get("views", []))


def has_permission(role: str, permission: str) -> bool:
    return permission in ROLES.get(role, {}).get("permissions", [])


def approval_permission_for_tier(risk_tier: str | None) -> str:
    """CRITICAL approvals need the owner-only permission; everything else the LOW/MEDIUM one."""
    return PERM_APPROVE_CRITICAL if str(risk_tier or "").upper() == "CRITICAL" else PERM_APPROVE_LOW_MEDIUM


def demo_users() -> list[dict[str, Any]]:
    return [
        {
            "role": role,
            "label": info["label"],
            "user_id": info["user_id"],
            "permissions": list(info["permissions"]),
            "views": list(info["views"]),
        }
        for role, info in ROLES.items()
    ]
