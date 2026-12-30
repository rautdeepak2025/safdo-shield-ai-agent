# Deploying Safdo Shield AI (100% Free Hosting Options Only)

Safdo Shield AI is designed to run **local-first** with zero paid cloud dependencies and zero credit cards required. All recommended options below are **100% free**.

> **Important:** In any hosted demo, set `DEMO_MODE=1`. This seeds synthetic data only, enforces rate limiting, keeps the system read-only except for simulated scenarios, and never accepts real credentials, banking accounts, or crypto keys.

---

## 1. Localhost (Recommended — Mac Mini or Any Laptop)
- **Cost:** Free (100% local, zero data leaves your device)
- **Run command:**
  ```bash
  .venv/bin/uvicorn app:app --host 127.0.0.1 --port 8791
  ```
- **Open:** `http://127.0.0.1:8791`
- **Synthetic demo token:** `safdo-synthetic-demo-token-2026` (override via `SAFDO_API_TOKEN`).

## 2. GitHub Pages — Zero-Install Static Judge Demo (Recommended for Judges)
- **Cost:** Free
- **Live URL:** `https://rautdeepak2025.github.io/safdo-shield-ai-agent/`
- **Source:** `docs/` folder on `main` (`docs/index.html` client-side replay of the 10 scenarios recorded from real local engine outputs, clearly labeled as a recorded replay, plus `docs/pitch_deck.html`).

## 3. Hugging Face Spaces — Free Live Docker Backend
- **Cost:** Free (CPU basic tier, no credit card required)
- **Setup:**
  1. Create a new Space on Hugging Face with SDK = **Docker** (CPU basic — free).
  2. Push this repository (includes `Dockerfile` listening on port `7860` with `DEMO_MODE=1`).
  3. The full 12-view Control Centre UI and simulated scenario API run live in `DEMO_MODE`.

## 4. Render Free Tier (Fallback Only)
- **Cost:** Free web service (no card required for free tier)
- **Caveat:** Render's free tier **sleeps after inactivity** and incurs cold-start latency on the first request. Use Hugging Face Spaces or localhost for live judging demos.
- **Start command:** Uses `Procfile` (`uvicorn app:app --host 0.0.0.0 --port $PORT`) with env `DEMO_MODE=1`.

*(Note: Paid platforms such as Railway are intentionally excluded — Safdo Shield AI requires no paid hosting plan.)*


---

## Production Hardening (v1.1.0)

- **Health & Version:** `GET /api/health` returns `{"ok": true, "version": "1.1.0", "demo_mode": true, "chain_valid": true}`.
- **Security Headers:** Every response sets `X-Content-Type-Options: nosniff`, `Referrer-Policy: no-referrer`, `X-Frame-Options: DENY`, `Permissions-Policy: camera=(), microphone=(), geolocation=()`, and a `Content-Security-Policy` with `default-src 'self'; frame-ancestors 'none'` (inline scripts/styles allowed to support the single-file Control Centre UI without external CDN dependencies).
- **Request-Size Limit:** Controlled via `SAFDO_MAX_REQUEST_BYTES` (default `262144` bytes / 256 KB); oversized requests receive HTTP `413`.
- **Rate Limiting:** Per-IP sliding-window rate limiting on `/api/v1/guard/decide`, `/api/v1/guide/*`, and `/api/v1/crypto/*` via `SAFDO_RATE_LIMIT_PER_MIN` (default `60` in `DEMO_MODE=1`, `120` otherwise; returns HTTP `429`).
- **Safe Demo Defaults (`DEMO_MODE=1`):** Synthetic data only, local Ollama rewrite forcibly disabled (`use_local_llm=False`), read-only enforcement for Judge and Auditor roles, and synthetic demo token `safdo-synthetic-demo-token-2026` documented as synthetic only.
- **Lean Dependencies:** Main runtime uses only `requirements.txt` (5 packages, verified in a clean Python 3.11 virtualenv); optional framework adapters are isolated in `requirements-adapters.txt`.
