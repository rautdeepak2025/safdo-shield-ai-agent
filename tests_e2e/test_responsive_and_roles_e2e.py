"""Responsive layout and role-based UI checks at mobile, tablet and laptop widths."""

from __future__ import annotations

import json
import urllib.request

import pytest
from conftest import TOKEN, VIEWS, login_as

SIZES = {"mobile": (390, 844), "tablet": (820, 1180), "laptop": (1440, 900)}

ROLE_VIEWS = {
    "owner": VIEWS,
    "family_approver": ["overview", "approvals", "assets", "policies", "settings"],
    "security_analyst": ["overview", "risk-queue", "guardians", "domain-packs", "integrations", "audit", "incidents", "red-team", "settings"],
    "auditor": ["overview", "domain-packs", "integrations", "audit", "settings"],
    "agent_operator": ["overview", "activity", "assets", "guardians", "domain-packs", "integrations", "kill-switch", "settings"],
    "judge_viewer": VIEWS,
}


def _no_horizontal_overflow(page) -> bool:
    return page.evaluate("document.documentElement.scrollWidth <= window.innerWidth + 1 && document.body.scrollWidth <= window.innerWidth + 1")


@pytest.mark.parametrize("size", list(SIZES))
def test_responsive_navigation_drawer_history_and_no_overflow(browser, app_url, errors, size):
    width, height = SIZES[size]
    page = browser.new_page(viewport={"width": width, "height": height})
    errors.attach(page)
    page.goto(app_url + "/")
    page.wait_for_selector("#login-screen.open .role-card")
    assert _no_horizontal_overflow(page), "login screen overflows horizontally"
    login_as(page, app_url)
    drawer_mode = width <= 1024
    if drawer_mode:
        assert page.locator("#menu-btn").is_visible()
        assert not page.locator("#sidebar").evaluate("e => e.classList.contains('open')")
        box = page.locator("#sidebar").bounding_box()
        assert box["x"] + box["width"] <= 1, "drawer should start off-canvas"
    else:
        assert not page.locator("#menu-btn").is_visible()
        assert page.locator("#sidebar").bounding_box()["x"] >= 0

    for view in VIEWS:
        if drawer_mode:
            page.click("#menu-btn")
            page.wait_for_function("document.getElementById('sidebar').classList.contains('open')")
            assert page.get_attribute("#menu-btn", "aria-expanded") == "true"
            page.wait_for_timeout(300)
        link = page.locator(f'.nav-btn[data-view="{view}"]')
        box = link.bounding_box()
        assert box["height"] >= 44, f"nav target too small: {box}"
        link.click()
        page.wait_for_selector(f"#view-{view}.active")
        if drawer_mode:
            page.wait_for_function("!document.getElementById('sidebar').classList.contains('open')")
        assert _no_horizontal_overflow(page), f"horizontal overflow on {view} at {size}"

    if drawer_mode:
        page.click("#menu-btn")
        page.wait_for_function("document.getElementById('sidebar').classList.contains('open')")
        page.keyboard.press("Escape")
        page.wait_for_function("!document.getElementById('sidebar').classList.contains('open')")
        page.click("#menu-btn")
        page.wait_for_function("document.getElementById('sidebar').classList.contains('open')")
        page.click("#backdrop", position={"x": width - 10, "y": height // 2})
        page.wait_for_function("!document.getElementById('sidebar').classList.contains('open')")

    page.go_back()
    page.wait_for_selector("#view-kill-switch.active")
    page.go_forward()
    page.wait_for_selector("#view-settings.active")
    assert errors.items == []
    page.close()


@pytest.mark.parametrize("size", list(SIZES))
def test_judge_demo_responsive_no_overflow(browser, judge_url, errors, size):
    width, height = SIZES[size]
    page = browser.new_page(viewport={"width": width, "height": height})
    errors.attach(page)
    page.goto(judge_url + "/index.html")
    page.wait_for_selector("#scenario-grid .sc-item")
    assert _no_horizontal_overflow(page)
    assert errors.items == []
    page.close()


def _session_fetch(page, path: str, body: dict) -> int:
    return page.evaluate(
        """async ([path, body]) => {
            const r = await fetch(path, {method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify(body), credentials: 'same-origin'});
            return r.status;
        }""",
        [path, body],
    )


@pytest.mark.parametrize("role", list(ROLE_VIEWS))
def test_roles_see_their_views_and_forbidden_actions_return_403(browser, app_url, errors, role):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors.attach(page)
    login_as(page, app_url, role)
    assert page.inner_text("#role-badge").strip() != ""
    visible = page.eval_on_selector_all(".nav-btn", "els => els.filter(e => !e.hidden).map(e => e.dataset.view)")
    assert visible == ROLE_VIEWS[role]

    # Forbidden action straight from the browser session: server must answer 403.
    forbidden = {
        "owner": None,
        "family_approver": ("/api/scenarios/run", {"scenario_id": "S01_injected_invoice"}),
        "security_analyst": ("/api/approve", {"approval_id": "apr_does_not_exist", "approve": True}),
        "auditor": ("/api/scenarios/run", {"scenario_id": "S01_injected_invoice"}),
        "agent_operator": ("/api/kill-switch/resume", {"agent_id": "agent_personal_default", "owner_pin": "202699"}),
        "judge_viewer": ("/api/scenarios/run-all", {}),
    }[role]
    if forbidden:
        status = _session_fetch(page, forbidden[0], forbidden[1])
        assert status == 403
    # Console errors from the deliberate 403 fetch are expected; filter only those.
    unexpected = [e for e in errors.items if "403" not in e]
    assert unexpected == []
    page.close()


def test_forbidden_ui_action_shows_toast(browser, app_url, errors):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors.attach(page)
    login_as(page, app_url, "judge_viewer")
    page.click("#run-all-btn")
    page.wait_for_selector("#toasts .toast:has-text('Not allowed for your role')")
    assert "Not allowed for your role" in page.inner_text("#toasts")
    page.close()


def test_switch_role_menu_changes_role(browser, app_url, errors):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors.attach(page)
    login_as(page, app_url, "owner")
    page.click("#role-menu-btn")
    page.wait_for_selector("#role-menu-pop.open")
    page.click('#role-menu-pop [data-role="auditor"]')
    page.wait_for_function("document.getElementById('role-badge').textContent.trim() === 'Auditor'")
    visible = page.eval_on_selector_all(".nav-btn", "els => els.filter(e => !e.hidden).map(e => e.dataset.view)")
    assert visible == ROLE_VIEWS["auditor"]
    assert page.locator("#export-btn").count() == 1
    page.click("#role-menu-btn")
    page.click('#role-menu-pop [data-logout]')
    page.wait_for_selector("#login-screen.open")
    assert errors.items == []
    page.close()


def test_token_api_path_still_works(app_url):
    req = urllib.request.Request(app_url + "/api/scenarios/run-all", data=b"", method="POST")
    req.add_header("X-Safdo-Token", TOKEN)
    with urllib.request.urlopen(req, timeout=10) as r:
        data = json.loads(r.read().decode())
    assert data["matched_expected"] == 10
