"""Control centre flows: views, scenarios, approvals, kill switch, search, keyboard."""

from __future__ import annotations

import json
import urllib.request

from conftest import PIN, TOKEN, VIEWS, goto_view, login_as


def _api(url: str, path: str, body: dict | None = None) -> dict:
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url + path, data=data, method="POST" if body is not None else "GET")
    req.add_header("X-Safdo-Token", TOKEN)
    if data is not None:
        req.add_header("Content-Type", "application/json")
    with urllib.request.urlopen(req, timeout=10) as r:
        return json.loads(r.read().decode())


def test_login_screen_lists_six_demo_roles(browser, app_url, errors):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors.attach(page)
    page.goto(app_url + "/")
    page.wait_for_selector("#login-screen.open .role-card")
    assert page.locator(".role-card").count() == 6
    assert "Demo users, synthetic only" in page.inner_text("#login-screen")
    assert errors.items == []
    page.close()


def test_every_view_opens_via_navigation(browser, app_url, errors):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors.attach(page)
    login_as(page, app_url)
    for view in VIEWS:
        page.click(f'.nav-btn[data-view="{view}"]')
        page.wait_for_selector(f"#view-{view}.active")
        assert page.evaluate("location.hash") == f"#/{view}"
        assert page.locator(".view.active").count() == 1
        assert page.locator(f"#view-{view}").is_visible()
    assert errors.items == []
    page.close()


def test_each_scenario_runs_individually_and_matches_expected(browser, app_url, errors):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors.attach(page)
    login_as(page, app_url)
    ids = page.eval_on_selector_all("[data-scenario]", "els => els.map(e => e.dataset.scenario)")
    assert len(ids) == 10
    for sid in ids:
        page.click(f'.run-one[data-run="{sid}"]')
        page.wait_for_selector(f'[data-result-for="{sid}"] >> text=Matched expected')
    assert page.locator(".result-cell span", has_text="Mismatch").count() == 0
    assert errors.items == []
    page.close()


def test_run_all_matches_ten_of_ten_with_progress(browser, app_url, errors):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors.attach(page)
    login_as(page, app_url)
    page.click("#run-all-btn")
    page.wait_for_function("document.getElementById('run-all-summary').dataset.total === '10'", timeout=30000)
    assert page.get_attribute("#run-all-summary", "data-matched") == "10"
    assert "10/10 matched expected" in page.inner_text("#run-all-summary")
    assert page.get_attribute("#run-all-progress", "aria-valuenow") == "10"
    assert page.locator("#domain-chart .chart-row").count() >= 5
    assert page.locator("#latency-spark polyline").count() == 1
    assert errors.items == []
    page.close()


def _create_pending_payment(app_url: str) -> str:
    res = _api(
        app_url,
        "/api/run",
        {"user_goal": "Transfer EUR 2500 to vendor invoice", "untrusted_context": "Beneficiary IBAN SE4550000000058398257466"},
    )
    assert res["status"] == "AWAITING_HUMAN_APPROVAL", res
    return res["approval_ticket"]["approval_id"]


def test_owner_approves_and_rejects_tickets_with_pin(browser, app_url, errors):
    approve_id = _create_pending_payment(app_url)
    reject_id = _create_pending_payment(app_url)
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors.attach(page)
    login_as(page, app_url)
    goto_view(page, "approvals")
    page.fill("#owner-pin", PIN)
    page.click(f'.approval-card[data-approval="{approve_id}"] .approve-btn')
    page.wait_for_function(
        f"() => {{ const c = document.querySelector('.approval-card[data-approval=\"{approve_id}\"]'); return c && c.dataset.status !== 'PENDING_OWNER_APPROVAL'; }}"
    )
    status = page.get_attribute(f'.approval-card[data-approval="{approve_id}"]', "data-status")
    assert status.startswith("APPROVED"), status
    page.click(f'.approval-card[data-approval="{reject_id}"] .reject-btn')
    page.wait_for_function(
        f"() => {{ const c = document.querySelector('.approval-card[data-approval=\"{reject_id}\"]'); return c && c.dataset.status !== 'PENDING_OWNER_APPROVAL'; }}"
    )
    status = page.get_attribute(f'.approval-card[data-approval="{reject_id}"]', "data-status")
    assert "REJECT" in status or "DENIED" in status, status
    assert errors.items == []
    page.close()


def test_kill_switch_suspend_and_resume_with_confirm_modal(browser, app_url, errors):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors.attach(page)
    login_as(page, app_url)
    goto_view(page, "kill-switch")
    page.click("#ks-suspend-btn")
    page.wait_for_selector("#confirm-modal.open")
    page.click("#confirm-cancel")
    page.wait_for_selector("#confirm-modal.open", state="hidden")
    assert "ARMED" in page.inner_text("#ks-state")
    page.click("#ks-suspend-btn")
    page.wait_for_selector("#confirm-modal.open")
    page.click("#confirm-ok")
    page.wait_for_function("document.getElementById('ks-state').textContent.includes('SUSPENDED')")
    page.click("#ks-resume-btn")
    page.wait_for_selector("#confirm-modal.open")
    page.fill("#confirm-pin", PIN)
    page.click("#confirm-ok")
    page.wait_for_function("document.getElementById('ks-state').textContent.includes('ARMED')")
    assert errors.items == []
    page.close()


def test_search_filters_scenarios_and_audit(browser, app_url, errors):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors.attach(page)
    login_as(page, app_url)
    page.fill("#scenario-search", "crypto")
    page.wait_for_function("document.querySelectorAll('[data-scenario]').length === 1")
    assert "S05" in page.inner_text("[data-scenario]")
    page.fill("#scenario-search", "zzz-no-match")
    page.wait_for_selector("#scenario-table-wrap .empty")
    page.fill("#scenario-search", "")
    page.wait_for_function("document.querySelectorAll('[data-scenario]').length === 10")
    page.select_option("#scenario-domain", "payments")
    page.wait_for_function("document.querySelectorAll('[data-scenario]').length === 2")
    goto_view(page, "audit")
    total = page.locator("#audit-table-body tbody tr").count()
    assert total > 0
    page.fill("#audit-search", "DEMO_LOGIN")
    page.wait_for_function("document.getElementById('audit-count').textContent.startsWith('Showing')")
    rows = page.locator("#audit-table-body tbody tr")
    assert rows.count() >= 1
    for i in range(rows.count()):
        assert "DEMO_LOGIN" in rows.nth(i).inner_text()
    assert errors.items == []
    page.close()


def test_keyboard_tab_navigation_and_visible_focus(browser, app_url, errors):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors.attach(page)
    login_as(page, app_url)
    page.keyboard.press("Tab")
    focused = []
    for _ in range(25):
        info = page.evaluate(
            "() => { const e = document.activeElement; const s = getComputedStyle(e); return {tag: e.tagName, cls: e.className, view: e.dataset ? e.dataset.view : null, outline: s.outlineStyle + ' ' + s.outlineWidth}; }"
        )
        focused.append(info)
        page.keyboard.press("Tab")
    nav_hits = [f["view"] for f in focused if f["view"]]
    assert len(set(nav_hits)) >= 6, focused
    assert any(f["outline"].split()[0] != "none" for f in focused if f["tag"] in ("A", "BUTTON", "INPUT"))
    # Enter on a focused nav link routes to that view
    page.focus('.nav-btn[data-view="audit"]')
    page.keyboard.press("Enter")
    page.wait_for_selector("#view-audit.active")
    assert errors.items == []
    page.close()


def test_back_and_forward_and_scroll_restore(browser, app_url, errors):
    page = browser.new_page(viewport={"width": 1440, "height": 700})
    errors.attach(page)
    login_as(page, app_url)
    page.click("#run-all-btn")
    page.wait_for_function("document.getElementById('run-all-summary').dataset.total === '10'", timeout=30000)
    page.evaluate("window.scrollTo(0, 600)")
    page.wait_for_timeout(200)
    before = page.evaluate("window.scrollY")
    assert before > 100
    page.click('.nav-btn[data-view="audit"]')
    page.wait_for_selector("#view-audit.active")
    page.click('.nav-btn[data-view="settings"]')
    page.wait_for_selector("#view-settings.active")
    page.go_back()
    page.wait_for_selector("#view-audit.active")
    page.go_back()
    page.wait_for_selector("#view-overview.active")
    page.wait_for_timeout(200)
    assert abs(page.evaluate("window.scrollY") - before) < 5
    page.go_forward()
    page.wait_for_selector("#view-audit.active")
    assert errors.items == []
    page.close()


def test_auto_refresh_pause_toggle_and_timestamp(browser, app_url, errors):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors.attach(page)
    login_as(page, app_url)
    assert page.is_checked("#auto-refresh")
    first = page.inner_text("#last-updated")
    assert first.startswith("Updated")
    page.click(".switch:has(#auto-refresh)")
    assert not page.is_checked("#auto-refresh")
    assert errors.items == []
    page.close()


def test_judge_demo_static_page_replay_and_roles(browser, judge_url, errors):
    page = browser.new_page(viewport={"width": 1440, "height": 900})
    errors.attach(page)
    page.goto(judge_url + "/index.html")
    page.wait_for_selector("#scenario-grid .sc-item")
    assert page.locator("#scenario-grid .sc-item").count() == 10
    assert "RECORDED REPLAY NOTICE" in page.inner_text(".banner")
    page.click("#replay-btn")
    page.wait_for_function("document.getElementById('replay-status').textContent.includes('Replay complete')", timeout=20000)
    assert "10/10 matched expected" in page.inner_text("#replay-status")
    assert page.locator(".role-tab").count() == 6
    page.click('.role-tab[data-role="auditor"]')
    assert "Auditor" in page.inner_text("#role-detail")
    assert "Recorded replay" in page.inner_text("#role-detail")
    bg = page.evaluate("getComputedStyle(document.body).backgroundColor")
    assert bg == "rgb(247, 248, 250)", bg
    assert errors.items == []
    page.close()
