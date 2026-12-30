"""End-to-end browser tests for the Safdo Shield AI UI (run with scripts/run_ui_e2e.sh)."""

from __future__ import annotations

import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path

import pytest

REPO_ROOT = Path(__file__).resolve().parents[1]
TOKEN = "safdo-synthetic-demo-token-2026"
PIN = "202699"
VIEWS = [
    "overview",
    "activity",
    "risk-queue",
    "approvals",
    "assets",
    "guardians", "domain-packs", "integrations",
    "policies",
    "audit",
    "incidents",
    "red-team",
    "kill-switch",
    "settings",
]


def _free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def _wait_http(url: str, proc: subprocess.Popen, timeout: float = 30.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        if proc.poll() is not None:
            raise RuntimeError(f"server exited early: {proc.stderr.read().decode()[-2000:] if proc.stderr else ''}")
        try:
            with urllib.request.urlopen(url, timeout=2):
                return
        except Exception:
            time.sleep(0.25)
    raise RuntimeError(f"server did not start: {url}")


@pytest.fixture(scope="session")
def app_url():
    port = _free_port()
    tmp = tempfile.mkdtemp(prefix="safdo_e2e_")
    env = dict(os.environ, DEMO_MODE="1", SAFDO_CSP_ALLOW_EVAL="1", SAFDO_DB_PATH=str(Path(tmp) / "e2e_audit.db"))
    proc = subprocess.Popen(
        [sys.executable, "-m", "uvicorn", "app:app", "--host", "127.0.0.1", "--port", str(port), "--log-level", "warning"],
        cwd=str(REPO_ROOT),
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    url = f"http://127.0.0.1:{port}"
    try:
        _wait_http(url + "/api/health", proc)
        yield url
    finally:
        proc.terminate()
        proc.wait(timeout=10)


@pytest.fixture(scope="session")
def judge_url():
    port = _free_port()
    proc = subprocess.Popen(
        [sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1", "--directory", str(REPO_ROOT / "docs")],
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )
    url = f"http://127.0.0.1:{port}"
    try:
        _wait_http(url + "/index.html", proc)
        yield url
    finally:
        proc.terminate()
        proc.wait(timeout=10)


@pytest.fixture(scope="session")
def playwright_instance():
    """One Playwright driver per session (a second sync driver in the same process fails)."""
    from playwright.sync_api import sync_playwright

    with sync_playwright() as pw:
        yield pw


@pytest.fixture(scope="session")
def browser(playwright_instance):
    b = playwright_instance.chromium.launch()
    yield b
    b.close()


class PageErrors:
    def __init__(self) -> None:
        self.items: list[str] = []

    def attach(self, page) -> None:
        page.on("console", lambda m: self.items.append(f"console {m.type}: {m.text}") if m.type == "error" else None)
        page.on("pageerror", lambda e: self.items.append(f"pageerror: {e}"))
        page.on("requestfailed", lambda r: self.items.append(f"requestfailed: {r.url} {r.failure}"))
        page.on("response", lambda r: self.items.append(f"http {r.status}: {r.url}") if r.status >= 400 else None)


@pytest.fixture()
def errors():
    return PageErrors()


def login_as(page, url: str, role: str = "owner") -> None:
    page.goto(url + "/")
    page.wait_for_selector("#login-screen.open")
    page.click(f'.login-btn[data-role="{role}"]')
    page.wait_for_selector("#login-screen.open", state="hidden")
    page.wait_for_selector("#kpi-grid .kpi-card")


def goto_view(page, view: str) -> None:
    page.evaluate(f"location.hash = '#/{view}'")
    page.wait_for_selector(f"#view-{view}.active")
