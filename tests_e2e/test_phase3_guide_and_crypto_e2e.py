"""Playwright E2E tests for Phase 3 Safdo Guide drawer, scroll stability, and Crypto Safety Tools."""

from __future__ import annotations

from pathlib import Path

import pytest

from tests_e2e.conftest import goto_view, login_as

SCREENSHOT_DIR = Path("/Users/deepakraut/Documents/Personal_AI_Competitions_Hub/dubai_create_ai_agents_championship/context/2026-12-30/screenshots")


@pytest.mark.parametrize("engine_name", ["chromium", "webkit"])
@pytest.mark.parametrize("width,height", [(1440, 900), (390, 844)])
def test_safdo_guide_drawer_and_scroll_stability(
    playwright_instance, app_url, errors, engine_name, width, height
) -> None:
    engine = getattr(playwright_instance, engine_name)
    browser = engine.launch()
    try:
        ctx = browser.new_context(viewport={"width": width, "height": height})
        page = ctx.new_page()
        errors.attach(page)
        login_as(page, app_url, role="judge_viewer")
        goto_view(page, "domain-packs")
        page.wait_for_selector("#domain-packs-grid .card")

        # Scroll down first to verify opening/asking/closing the drawer preserves scrollY
        page.evaluate("window.scrollTo(0, 320)")
        page.wait_for_timeout(150)
        y_before = page.evaluate("window.scrollY")

        # Open Safdo Guide drawer
        page.click("#guide-open-btn")
        page.wait_for_selector("#safdo-guide-drawer:not([hidden])")

        # Switch to developer mode and ask a question
        page.click('.guide-mode-btn[data-guide-mode="developer"]')
        page.fill("#guide-question", "How do I integrate Safdo Shield with LangGraph?")
        page.click("#guide-ask-btn")
        page.wait_for_selector("#guide-output .guide-citations")
        out_text = page.locator("#guide-output").inner_text()
        assert "Developer" in out_text
        assert "Sources:" in out_text

        # Capture required screenshots in Chromium at 1440 and 390
        if engine_name == "chromium":
            SCREENSHOT_DIR.mkdir(parents=True, exist_ok=True)
            page.screenshot(path=str(SCREENSHOT_DIR / f"phase3_safdo_guide_{width}.png"))

        # Close drawer and verify scroll position remained stable
        page.click("#guide-close-btn")
        page.wait_for_selector("#safdo-guide-drawer", state="hidden")
        y_after = page.evaluate("window.scrollY")
        assert abs(y_after - y_before) <= 25, f"Scroll jumped from {y_before} to {y_after}"
        assert errors.items == [], f"Console/HTTP errors: {errors.items}"
        ctx.close()
    finally:
        browser.close()


def test_crypto_safety_tools_in_domain_packs(browser, app_url, errors) -> None:
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    errors.attach(page)
    login_as(page, app_url, role="owner")
    goto_view(page, "domain-packs")
    page.wait_for_selector("#crypto-safety-tools-card")

    # 1. Token Authenticity Checker (default preset is lookalike_usdt -> BLOCK)
    page.click("#crypto-token-check-btn")
    page.wait_for_selector("#crypto-token-result")
    tok_text = page.locator("#crypto-token-result").inner_text()
    assert "BLOCK" in tok_text and "CRITICAL" in tok_text

    # 2. Wallet Allowance Scanner + Propose Revoke
    page.click("#crypto-allowance-scan-btn")
    page.wait_for_selector("#crypto-allowance-result .propose-revoke-btn")
    page.locator("#crypto-allowance-result .propose-revoke-btn").first.click()
    page.wait_for_selector("#toasts .toast.ok")

    # 3. Explain-this-decision from Approvals card opens Safdo Guide
    goto_view(page, "approvals")
    page.wait_for_selector("#approvals-body .explain-btn")
    page.locator("#approvals-body .explain-btn").first.click()
    page.wait_for_selector("#safdo-guide-drawer:not([hidden])")
    page.wait_for_selector("#guide-output .guide-citations")
    assert errors.items == [], f"Console/HTTP errors: {errors.items}"
    ctx.close()
