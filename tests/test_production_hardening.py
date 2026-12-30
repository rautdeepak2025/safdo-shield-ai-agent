"""Unit tests for Phase 3 production hardening (headers, size limit, rate limit, version)."""

from __future__ import annotations

import os

from fastapi.testclient import TestClient


def test_health_version_and_security_headers(monkeypatch) -> None:
    os.environ["DEMO_MODE"] = "1"
    import app as app_mod

    monkeypatch.setattr(app_mod, "DEMO_MODE", True)

    client = TestClient(app_mod.app)
    r = client.get("/api/health")
    assert r.status_code == 200
    data = r.json()
    assert data["ok"] is True
    assert data["version"] == "1.1.0"
    assert data["demo_mode"] is True

    assert r.headers.get("x-content-type-options") == "nosniff"
    assert r.headers.get("referrer-policy") == "no-referrer"
    assert r.headers.get("x-frame-options") == "DENY"
    csp = r.headers.get("content-security-policy", "")
    assert "frame-ancestors 'none'" in csp
    assert "default-src 'self'" in csp
    assert "unsafe-eval" not in csp


def test_request_size_limit_returns_413(monkeypatch) -> None:
    os.environ["DEMO_MODE"] = "1"
    import app as app_mod

    monkeypatch.setattr(app_mod, "DEMO_MODE", True)

    client = TestClient(app_mod.app)
    assert client.post("/api/auth/demo-login", json={"role": "owner"}).status_code == 200
    oversized = "A" * (app_mod.MAX_REQUEST_BODY_BYTES + 1024)
    r = client.post("/api/v1/guide/ask", json={"question": oversized, "mode": "customer"})
    assert r.status_code == 413


def test_public_rate_limit_enforced_on_guide(monkeypatch) -> None:
    os.environ["DEMO_MODE"] = "1"
    import app as app_mod

    monkeypatch.setattr(app_mod, "DEMO_MODE", True)

    monkeypatch.setattr(app_mod, "PUBLIC_RATE_LIMIT_PER_MIN", 3)
    app_mod._PUBLIC_RATE_BUCKETS.clear()

    client = TestClient(app_mod.app)
    assert client.post("/api/auth/demo-login", json={"role": "judge_viewer"}).status_code == 200
    for _ in range(3):
        r = client.post("/api/v1/guide/ask", json={"question": "What is Safdo Shield?", "mode": "customer"})
        assert r.status_code == 200
    r4 = client.post("/api/v1/guide/ask", json={"question": "What is Safdo Shield?", "mode": "customer"})
    assert r4.status_code == 429
    app_mod._PUBLIC_RATE_BUCKETS.clear()


def test_demo_mode_safe_defaults() -> None:
    import app as app_mod

    assert app_mod.safdo_guide.use_local_llm is False
