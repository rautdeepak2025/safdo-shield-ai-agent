"""Scroll stability: auto-refresh must never move the page or a scrolled table.

Covers all 12 views at iPhone (390x844, touch), tablet (820x1180) and laptop
(1440x900) sizes, in Chromium and WebKit, plus the static judge demo replay.
"""

from __future__ import annotations

import os

import pytest

from conftest import VIEWS, goto_view, login_as

SIZES = {
    "iphone-390x844": {"width": 390, "height": 844},
    "tablet-820x1180": {"width": 820, "height": 1180},
    "laptop-1440x900": {"width": 1440, "height": 900},
}
ENGINES = ["chromium", "webkit"]
FAST_REFRESH_MS = 1000


def _webkit_available(pw) -> bool:
    try:
        b = pw.webkit.launch()
        b.close()
        return True
    except Exception:
        return False


def open_page(engine: str, size: str, pw):
    if engine == "webkit" and not _webkit_available(pw):
        pytest.skip("Playwright WebKit is not installed")
    browser = getattr(pw, engine).launch()
    vp = SIZES[size]
    mobile = vp["width"] < 1024
    kwargs = {"viewport": vp, "has_touch": mobile}
    if mobile and engine == "chromium":
        kwargs["is_mobile"] = True
        kwargs["device_scale_factor"] = 3
    if mobile and engine == "webkit":
        kwargs["device_scale_factor"] = 3
    ctx = browser.new_context(**kwargs)
    page = ctx.new_page()

    def close():
        ctx.close()
        browser.close()

    return page, close


def scrollers(page):
    return page.evaluate(
        """() => Array.from(document.querySelectorAll('.view.active .table-wrap, .view.active pre'))
        .filter(e => e.scrollWidth > e.clientWidth + 2)
        .map((e, i) => { e.dataset.scrollIdx = String(i); return i; })"""
    )


def read_scrollers(page):
    return page.evaluate(
        """() => Array.from(document.querySelectorAll('.view.active [data-scroll-idx]')).map(e => e.scrollLeft)"""
    )


def refreshed_count_setup(page):
    page.evaluate(
        """() => {
          window.__refreshCount = 0;
          const el = document.getElementById('last-updated');
          new MutationObserver(() => { window.__refreshCount += 1; }).observe(el, {childList: true, characterData: true, subtree: true});
          window.SafdoUI.setRefreshInterval(%d);
        }"""
        % FAST_REFRESH_MS
    )


def wait_refreshes(page, n: int = 3, timeout_ms: int = 15000):
    page.wait_for_function(f"window.__refreshCount >= {n}", timeout=timeout_ms)


def touch_swipe(page, engine: str, x: float, y: float, dx: float, dy: float):
    """Real touch gesture in Chromium via CDP; touch events elsewhere."""
    if engine == "chromium":
        cdp = page.context.new_cdp_session(page)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchStart", "touchPoints": [{"x": x, "y": y}]})
        steps = 8
        for i in range(1, steps + 1):
            cdp.send(
                "Input.dispatchTouchEvent",
                {"type": "touchMove", "touchPoints": [{"x": x + dx * i / steps, "y": y + dy * i / steps}]},
            )
            page.wait_for_timeout(16)
        cdp.send("Input.dispatchTouchEvent", {"type": "touchEnd", "touchPoints": []})
        cdp.detach()
    else:
        page.evaluate(
            """([x, y, dx, dy]) => {
              const t = document.elementFromPoint(x, y) || document.body;
              const mk = (type, cx, cy) => {
                try {
                  const touch = new Touch({identifier: 1, target: t, clientX: cx, clientY: cy});
                  t.dispatchEvent(new TouchEvent(type, {bubbles: true, cancelable: true, touches: type === 'touchend' ? [] : [touch], changedTouches: [touch]}));
                } catch (e) { /* Touch constructor unsupported */ }
              };
              mk('touchstart', x, y);
              for (let i = 1; i <= 6; i++) mk('touchmove', x + dx * i / 6, y + dy * i / 6);
              mk('touchend', x + dx, y + dy);
            }""",
            [x, y, dx, dy],
        )


COMBOS = [(e, s) for e in ENGINES for s in SIZES]


def _ids(c):
    return f"{c[0]}-{c[1]}"


@pytest.mark.parametrize("engine,size", COMBOS, ids=[_ids(c) for c in COMBOS])
@pytest.mark.parametrize("view", VIEWS)
def test_scroll_positions_survive_auto_refresh(playwright_instance, app_url, errors, engine, size, view):
    page, close = open_page(engine, size, playwright_instance)
    try:
        errors.attach(page)
        login_as(page, app_url)
        goto_view(page, view)
        page.wait_for_timeout(300)

        # Filters and search (live on the overview and audit views, kept in the DOM everywhere).
        page.evaluate(
            """() => {
              const set = (id, v) => { const el = document.getElementById(id); el.value = v; el.dispatchEvent(new Event('input', {bubbles: true})); el.dispatchEvent(new Event('change', {bubbles: true})); };
              set('scenario-search', 'invoice');
              const dom = document.getElementById('scenario-domain');
              if (dom.options.length > 1) set('scenario-domain', dom.options[1].value);
              set('audit-search', 'DEMO');
              set('audit-risk', 'HIGH');
              if (document.activeElement && document.activeElement.blur) document.activeElement.blur();
            }"""
        )
        filters_before = page.evaluate(
            "['scenario-search','scenario-domain','scenario-result','audit-search','audit-risk'].map(id => document.getElementById(id).value)"
        )
        rows_before = page.evaluate("document.querySelectorAll('[data-scenario]').length")

        # Page scroll down.
        page.evaluate("window.scrollTo({top: 99999, behavior: 'instant'})")
        page.wait_for_timeout(200)
        max_y = page.evaluate("window.scrollY")
        target_y = max_y if max_y < 400 else max_y - 150
        page.evaluate(f"window.scrollTo({{top: {target_y}, behavior: 'instant'}})")
        page.wait_for_timeout(200)

        # Every horizontally scrollable container in this view, scrolled right.
        idx = scrollers(page)
        page.evaluate(
            """() => Array.from(document.querySelectorAll('.view.active [data-scroll-idx]')).forEach(e => { e.scrollLeft = Math.min(160, e.scrollWidth - e.clientWidth); })"""
        )
        page.wait_for_timeout(300)
        y_before = page.evaluate("window.scrollY")
        h_before = read_scrollers(page)
        if idx:
            assert all(v > 0 for v in h_before), (view, h_before)

        refreshed_count_setup(page)
        wait_refreshes(page, 3)
        page.wait_for_timeout(300)

        y_after = page.evaluate("window.scrollY")
        h_after = read_scrollers(page)
        filters_after = page.evaluate(
            "['scenario-search','scenario-domain','scenario-result','audit-search','audit-risk'].map(id => document.getElementById(id).value)"
        )
        rows_after = page.evaluate("document.querySelectorAll('[data-scenario]').length")
        assert abs(y_after - y_before) <= 2, f"{engine} {size} {view}: page scroll moved {y_before} -> {y_after}"
        assert len(h_after) == len(h_before) and all(abs(a - b) <= 1 for a, b in zip(h_after, h_before)), (
            f"{engine} {size} {view}: table scroll moved {h_before} -> {h_after}"
        )
        assert filters_after == filters_before, (filters_before, filters_after)
        assert rows_after == rows_before
        assert errors.items == [], errors.items
    finally:
        page.close()
        close()


@pytest.mark.parametrize("engine", ENGINES)
def test_table_scroll_kept_when_table_content_changes(playwright_instance, app_url, errors, engine):
    """Force a real re-render (scenario result changes) while the table is scrolled right."""
    page, close = open_page(engine, "iphone-390x844", playwright_instance)
    try:
        errors.attach(page)
        login_as(page, app_url)
        page.evaluate("document.getElementById('auto-refresh').checked = false")
        wrap = "document.querySelector('#scenario-table-wrap .table-wrap')"
        page.evaluate(f"{wrap}.scrollLeft = 150")
        page.evaluate("window.scrollTo({top: 500, behavior: 'instant'})")
        page.wait_for_timeout(300)
        before = page.evaluate(f"[{wrap}.scrollLeft, window.scrollY]")
        assert before[0] > 100
        page.evaluate("window.SafdoUI.refresh()")
        sid = page.evaluate("document.querySelector('[data-scenario]').dataset.scenario")
        # Run through the table's own Run button: scenario results are kept by the page
        # (recordResult), so a bare fetch would leave the row at "Not run" and nothing
        # in the table would change. The button is activated from script so the
        # browser does not scroll it into view and disturb the scroll positions.
        page.evaluate("(sid) => document.querySelector(`.run-one[data-run='" + sid + "']`).click()", sid)
        page.wait_for_function(
            "(sid) => { const c = document.querySelector(`[data-result-for='" + sid + "']`); return c && c.innerText.indexOf('Not run') < 0; }",
            arg=sid,
            timeout=10000,
        )
        page.evaluate("window.SafdoUI.refresh()")
        page.wait_for_timeout(800)
        changed = page.evaluate(f"document.querySelector('[data-result-for=\"' + '{sid}' + '\"]').innerText")
        assert "Not run" not in changed
        after = page.evaluate(f"[{wrap}.scrollLeft, window.scrollY]")
        assert abs(after[0] - before[0]) <= 1, (before, after)
        assert abs(after[1] - before[1]) <= 2, (before, after)
        assert errors.items == [], errors.items
    finally:
        page.close()
        close()


@pytest.mark.parametrize("engine", ENGINES)
def test_real_time_refresh_iphone_scenarios_over_11s(playwright_instance, app_url, errors, engine):
    """Default 5 s interval, real clock: more than two refresh cycles."""
    page, close = open_page(engine, "iphone-390x844", playwright_instance)
    try:
        errors.attach(page)
        login_as(page, app_url)
        wrap = "document.querySelector('#scenario-table-wrap .table-wrap')"
        page.evaluate(f"{wrap}.scrollLeft = 150")
        page.evaluate("window.scrollTo({top: 600, behavior: 'instant'})")
        page.wait_for_timeout(400)
        before = page.evaluate(f"[{wrap}.scrollLeft, window.scrollY]")
        stamp = page.evaluate("document.getElementById('last-updated').textContent")
        seen = set()
        for _ in range(24):
            page.wait_for_timeout(500)
            seen.add(page.evaluate("document.getElementById('last-updated').textContent"))
        assert len(seen - {stamp}) >= 2, seen
        after = page.evaluate(f"[{wrap}.scrollLeft, window.scrollY]")
        assert abs(after[0] - before[0]) <= 1, (before, after)
        assert abs(after[1] - before[1]) <= 2, (before, after)
        assert errors.items == [], errors.items
    finally:
        page.close()
        close()


@pytest.mark.parametrize("engine", ENGINES)
def test_touch_scroll_then_refresh_keeps_position(playwright_instance, app_url, errors, engine):
    page, close = open_page(engine, "iphone-390x844", playwright_instance)
    try:
        errors.attach(page)
        login_as(page, app_url)
        wrap = "document.querySelector('#scenario-table-wrap .table-wrap')"
        # Bring the scenario table on screen first: on the overview it starts below the
        # iPhone viewport, so a swipe at its unscrolled position would land on another card.
        page.locator("#scenario-table-wrap .table-wrap").scroll_into_view_if_needed()
        page.wait_for_timeout(300)
        box = page.locator("#scenario-table-wrap .table-wrap").bounding_box()
        y = min(box["y"] + box["height"] / 2, 800)
        touch_swipe(page, engine, 320, y, -200, 0)
        page.wait_for_timeout(1200)
        h = page.evaluate(f"{wrap}.scrollLeft")
        if engine == "chromium":
            assert h > 0, "touch swipe should scroll the table sideways"
        if h == 0:
            page.evaluate(f"{wrap}.scrollLeft = 150")
            h = 150
        # Vertical touch swipe on the page.
        touch_swipe(page, engine, 200, 600, 0, -300)
        page.wait_for_timeout(1500)
        y_before = page.evaluate("window.scrollY")
        h_before = page.evaluate(f"{wrap}.scrollLeft")
        refreshed_count_setup(page)
        wait_refreshes(page, 3)
        page.wait_for_timeout(300)
        assert abs(page.evaluate(f"{wrap}.scrollLeft") - h_before) <= 1
        assert abs(page.evaluate("window.scrollY") - y_before) <= 2
        assert errors.items == [], errors.items
    finally:
        page.close()
        close()


@pytest.mark.parametrize("engine", ENGINES)
def test_auto_refresh_waits_while_user_is_touching(playwright_instance, app_url, engine):
    page, close = open_page(engine, "iphone-390x844", playwright_instance)
    try:
        login_as(page, app_url)
        page.evaluate(
            """() => {
              window.__refreshCount = 0;
              const el = document.getElementById('last-updated');
              new MutationObserver(() => { window.__refreshCount += 1; }).observe(el, {childList: true, characterData: true, subtree: true});
              window.SafdoUI.setRefreshInterval(500);
            }"""
        )
        page.evaluate(
            """() => {
              const t = document.body;
              try {
                const touch = new Touch({identifier: 1, target: t, clientX: 100, clientY: 300});
                t.dispatchEvent(new TouchEvent('touchstart', {bubbles: true, touches: [touch], changedTouches: [touch]}));
              } catch (e) {
                t.dispatchEvent(new Event('touchstart', {bubbles: true}));
              }
            }"""
        )
        page.wait_for_timeout(2500)
        during = page.evaluate("window.__refreshCount")
        assert during == 0, f"refresh ran {during} times while the finger was down"
        page.evaluate(
            """() => {
              const t = document.body;
              try {
                const touch = new Touch({identifier: 1, target: t, clientX: 100, clientY: 300});
                t.dispatchEvent(new TouchEvent('touchend', {bubbles: true, touches: [], changedTouches: [touch]}));
              } catch (e) {
                t.dispatchEvent(new Event('touchend', {bubbles: true}));
              }
            }"""
        )
        page.wait_for_function("window.__refreshCount >= 1", timeout=8000)
    finally:
        page.close()
        close()


@pytest.mark.parametrize("engine,size", COMBOS, ids=[_ids(c) for c in COMBOS])
def test_judge_demo_replay_does_not_move_scroll(playwright_instance, judge_url, errors, engine, size):
    page, close = open_page(engine, size, playwright_instance)
    try:
        errors.attach(page)
        page.goto(judge_url + "/index.html")
        page.wait_for_selector("#sc-0")
        page.evaluate("window.scrollTo({top: 1200, behavior: 'instant'})")
        page.wait_for_timeout(300)
        before = page.evaluate("window.scrollY")
        assert before > 100
        page.click("#replay-btn")
        samples = []
        for _ in range(16):
            page.wait_for_timeout(500)
            samples.append(page.evaluate("window.scrollY"))
        page.wait_for_function("document.getElementById('replay-status').textContent.startsWith('Replay complete')", timeout=15000)
        samples.append(page.evaluate("window.scrollY"))
        assert all(abs(s - before) <= 2 for s in samples), (engine, size, before, samples)
        # Activate the tab from script: on phone/tablet the role tabs sit far below the
        # scroll position, and Playwright's click would first scroll them into view.
        page.evaluate("document.querySelector('.role-tab[data-role=auditor]').click()")
        page.wait_for_timeout(300)
        assert abs(page.evaluate("window.scrollY") - before) <= 2
        assert errors.items == [], errors.items
    finally:
        page.close()
        close()


# Optional: run the same checks against a deployed URL instead of a local server.
if os.environ.get("SAFDO_E2E_NOTE"):
    pass
