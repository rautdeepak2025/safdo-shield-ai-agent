"""Playwright E2E tests for Phase 2 views (Domain Packs, Integrations, Real-Incident Replays)."""

from __future__ import annotations

import pytest

VIEWPORTS = [(390, 844), (820, 1180), (1440, 900)]
ENGINES = ["chromium", "webkit"]


@pytest.mark.parametrize("engine_name", ENGINES)
@pytest.mark.parametrize("width,height", VIEWPORTS)
def test_phase2_views_render_and_scroll_stability(
    playwright_instance, app_url: str, engine_name: str, width: int, height: int
) -> None:
    browser = getattr(playwright_instance, engine_name).launch()
    try:
        ctx = browser.new_context(viewport={"width": width, "height": height}, has_touch=(width <= 820))
        page = ctx.new_page()
        page.goto(app_url, wait_until="networkidle")
        page.locator('[data-role="owner"].login-btn').click()
        page.wait_for_selector("#login-screen", state="hidden")
        page.wait_for_selector("#replays-table-wrap table")
        assert "The trust layer for every AI agent." in page.locator("#positioning-banner").inner_text()

        page.evaluate("location.hash = '#/domain-packs'")
        page.wait_for_selector("#view-domain-packs.active")
        page.wait_for_selector("#domain-packs-grid article")
        assert page.locator("#domain-packs-grid article").count() == 9
        page.evaluate("window.scrollTo({top: 320, behavior: 'instant'})")
        y0 = page.evaluate("window.scrollY")
        page.wait_for_timeout(1200)
        y1 = page.evaluate("window.scrollY")
        assert abs(y1 - y0) <= 5, f"Domain packs scroll jumped from {y0} to {y1}"

        page.evaluate("location.hash = '#/integrations'")
        page.wait_for_selector("#view-integrations.active")
        page.wait_for_selector("#integrations-matrix table tbody tr")
        assert page.locator("#integrations-matrix table tbody tr").count() == 10
        page.evaluate("window.scrollTo({top: 320, behavior: 'instant'})")
        y2 = page.evaluate("window.scrollY")
        page.wait_for_timeout(1200)
        y3 = page.evaluate("window.scrollY")
        assert abs(y3 - y2) <= 5, f"Integrations scroll jumped from {y2} to {y3}"
    finally:
        browser.close()


def test_phase2_interactive_playground_replays_and_judge_readonly(playwright_instance, app_url: str) -> None:
    browser = playwright_instance.chromium.launch()
    try:
        page = browser.new_page(viewport={"width": 1440, "height": 900})
        page.goto(app_url, wait_until="networkidle")
        page.locator('[data-role="owner"].login-btn').click()
        page.wait_for_selector("#login-screen", state="hidden")
        page.wait_for_selector("#replays-table-wrap table")

        page.locator("#run-all-replays-btn").click()
        page.wait_for_function("document.getElementById('replays-summary').textContent.includes('10/10')")

        page.evaluate("location.hash = '#/domain-packs'")
        page.wait_for_selector("#domain-packs-grid .pack-try-btn")
        page.locator("#domain-packs-grid .pack-try-btn").first.click()
        page.wait_for_selector("#pack-try-result:not([hidden])")

        page.evaluate("location.hash = '#/integrations'")
        page.wait_for_selector("#playground-run-btn")
        page.locator("#playground-run-btn").click()
        page.wait_for_selector("#playground-result .card")

        page.locator("#role-menu-btn").click()
        page.locator('#role-menu-pop [data-role="judge_viewer"]').click()
        page.wait_for_function("document.getElementById('playground-run-btn').disabled === true")
        page.evaluate("location.hash = '#/domain-packs'")
        page.wait_for_selector("#view-domain-packs.active")
        assert page.locator("#domain-packs-grid .pack-try-btn").count() == 0
    finally:
        browser.close()
