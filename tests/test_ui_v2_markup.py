"""UI v2 checks: rendered control centre and judge demo markup."""

from __future__ import annotations

import re
from pathlib import Path

from core.ui_template import render_control_centre_html

REPO_ROOT = Path(__file__).resolve().parents[1]
VIEW_IDS = (
    "view-overview",
    "view-activity",
    "view-risk-queue",
    "view-approvals",
    "view-assets",
    "view-guardians",
    "view-domain-packs",
    "view-integrations",
    "view-policies",
    "view-audit",
    "view-incidents",
    "view-red-team",
    "view-kill-switch",
    "view-settings",
)
EXTERNAL_ASSET_RE = re.compile(r"<(?:script|link)\b[^>]*(?:src|href)\s*=\s*[\"']https?://", re.IGNORECASE)


def _judge_html() -> str:
    return (REPO_ROOT / "docs" / "index.html").read_text(encoding="utf-8")


def test_control_centre_has_all_twelve_views():
    html = render_control_centre_html(demo_mode=True)
    for view_id in VIEW_IDS:
        assert f'id="{view_id}"' in html, f"Missing view {view_id}"


def test_script_tags_are_closed_in_both_pages():
    for html in (render_control_centre_html(demo_mode=True), render_control_centre_html(demo_mode=False), _judge_html()):
        assert html.count("<script") == html.count("</script>")
        assert "<\\/script>" not in html


def test_no_external_scripts_or_stylesheets():
    for html in (render_control_centre_html(demo_mode=True), _judge_html()):
        assert not EXTERNAL_ASSET_RE.search(html)
        assert "@import" not in html
        assert "cdn" not in html.lower()


def test_no_browser_alert_dialogs():
    for html in (render_control_centre_html(demo_mode=True), _judge_html()):
        assert not re.search(r"\balert\s*\(", html)


def test_brand_strings_and_demo_banner_present():
    html = render_control_centre_html(demo_mode=True)
    assert "Safdo Shield AI" in html
    assert "Agentic Security &amp; Trust Guardian" in html or "Agentic Security & Trust Guardian" in html
    assert "The intelligence to act. The authority to protect." in html
    assert "Synthetic data only" in html
    judge = _judge_html()
    assert "Safdo Shield AI" in judge
    assert "The intelligence to act. The authority to protect." in judge
    assert "RECORDED REPLAY" in judge.upper()


def test_light_theme_and_professional_font_stack():
    for html in (render_control_centre_html(demo_mode=True), _judge_html()):
        assert "--bg:#F7F8FA" in html
        assert "--text:#0F172A" in html
        assert "--accent:#1D4ED8" in html
        assert 'Inter,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,Helvetica,Arial,sans-serif' in html
        assert "#070d1a" not in html and "#060c18" not in html


def test_dynamic_features_present_in_control_centre():
    html = render_control_centre_html(demo_mode=True)
    for marker in (
        'id="auto-refresh"',
        'id="last-updated"',
        'id="toasts"',
        'id="run-all-progress"',
        'id="domain-chart"',
        'id="latency-spark"',
        'id="scenario-search"',
        'id="audit-search"',
        'id="confirm-modal"',
        'id="ks-toggle"',
        'id="login-screen"',
        "hashchange",
        "Demo users, synthetic only",
    ):
        assert marker in html, f"Missing {marker}"


def test_judge_demo_has_role_switcher_and_replay():
    judge = _judge_html()
    assert 'id="role-tabs"' in judge
    assert "Recorded replay" in judge
    for role in ("owner", "family_approver", "security_analyst", "auditor", "agent_operator", "judge_viewer"):
        assert role in judge
