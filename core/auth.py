"""Local Token Authentication for Safdo Shield AI API endpoints.

Protects mutating endpoints (/api/run, /api/approve, /api/kill-switch, etc.)
with constant-time token verification. Uses synthetic demo tokens only in local/demo mode.
"""

from __future__ import annotations

import hmac
import os

from fastapi import Header, HTTPException, status

# Synthetic local-only default token (never a real credential)
DEFAULT_SYNTHETIC_LOCAL_TOKEN = "safdo-synthetic-demo-token-2026"


def get_configured_api_token() -> str:
    """Return configured local API token from SAFDO_API_TOKEN env or synthetic default."""
    env_val = os.environ.get("SAFDO_API_TOKEN", "").strip()
    return env_val if env_val else DEFAULT_SYNTHETIC_LOCAL_TOKEN


def verify_api_token(
    x_safdo_token: str | None = None,
    authorization: str | None = None,
) -> bool:
    """Constant-time verification of X-Safdo-Token or Authorization: Bearer <token>."""
    expected = get_configured_api_token()
    candidate = ""
    if x_safdo_token:
        candidate = x_safdo_token.strip()
    elif authorization and authorization.lower().startswith("bearer "):
        candidate = authorization[7:].strip()

    if not candidate:
        return False
    return hmac.compare_digest(candidate.encode("utf-8"), expected.encode("utf-8"))


async def require_local_token(
    x_safdo_token: str | None = Header(default=None, alias="X-Safdo-Token"),
    authorization: str | None = Header(default=None, alias="Authorization"),
) -> str:
    """FastAPI dependency enforcing local token auth on sensitive endpoints."""
    if not verify_api_token(x_safdo_token=x_safdo_token, authorization=authorization):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized: valid X-Safdo-Token or Bearer token required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return "authenticated_local_client"
