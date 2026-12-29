"""Short-lived HMAC-signed demo sessions for Safdo Shield AI.

The signing key is random per process and never persisted, so sessions do not
survive a restart. Tokens carry only a synthetic demo user id, role and expiry.
No passwords exist for demo users.
"""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
from typing import Any

from core import rbac

SESSION_COOKIE = "safdo_session"
SESSION_HEADER = "X-Safdo-Session"
SESSION_TTL_SECONDS = 30 * 60

_PROCESS_KEY = secrets.token_bytes(32)


def _b64e(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64d(text: str) -> bytes:
    pad = "=" * (-len(text) % 4)
    return base64.urlsafe_b64decode(text + pad)


def _sign(payload_b64: str, key: bytes) -> str:
    return _b64e(hmac.new(key, payload_b64.encode("ascii"), hashlib.sha256).digest())


def issue_session(role: str, ttl_seconds: int = SESSION_TTL_SECONDS, now: float | None = None, key: bytes | None = None) -> str:
    if not rbac.is_known_role(role):
        raise ValueError(f"Unknown demo role: {role}")
    issued = int(now if now is not None else time.time())
    payload = {"sub": rbac.ROLES[role]["user_id"], "role": role, "iat": issued, "exp": issued + int(ttl_seconds), "jti": secrets.token_hex(8)}
    payload_b64 = _b64e(json.dumps(payload, separators=(",", ":"), sort_keys=True).encode("utf-8"))
    return payload_b64 + "." + _sign(payload_b64, key or _PROCESS_KEY)


def verify_session(token: str | None, now: float | None = None, key: bytes | None = None) -> dict[str, Any] | None:
    """Return the session claims, or None if missing, malformed, tampered or expired."""
    if not token or "." not in token or len(token) > 2048:
        return None
    payload_b64, _, sig = token.partition(".")
    try:
        expected = _sign(payload_b64, key or _PROCESS_KEY)
        if not hmac.compare_digest(sig.encode("ascii"), expected.encode("ascii")):
            return None
        claims = json.loads(_b64d(payload_b64).decode("utf-8"))
    except (ValueError, UnicodeDecodeError):
        return None
    if not isinstance(claims, dict) or not rbac.is_known_role(str(claims.get("role", ""))):
        return None
    current = now if now is not None else time.time()
    if not isinstance(claims.get("exp"), int) or current >= claims["exp"]:
        return None
    return claims
