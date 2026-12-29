"""12-View Control Centre HTML Template for Safdo Shield AI.

Views:
1. overview              2. activity (Live Agent Activity)   3. risk-queue (Risk Queue)
4. approvals             5. assets (Asset Registry)          6. guardians (9 Domain Guardians)
7. policies              8. audit (Audit Ledger & Checkpoints) 9. incidents
10. red-team             11. kill-switch                     12. settings

The markup, styles and vanilla JavaScript live in core/ui_control_centre.html and are
filled in here with the brand strings and the demo-mode flag.
"""

from __future__ import annotations

from pathlib import Path

from core.branding import PLATFORM_NAME, PLATFORM_SUBTITLE, PLATFORM_TAGLINE, PLATFORM_VERSION

TEMPLATE_PATH = Path(__file__).with_name("ui_control_centre.html")


def render_control_centre_html(demo_mode: bool = False) -> str:
    mode_badge = (
        '<span class="badge warn">DEMO MODE (SYNTHETIC ONLY)</span>'
        if demo_mode
        else '<span class="badge ok">LOCAL CONTROL PLANE (SYNTHETIC ONLY)</span>'
    )
    html = TEMPLATE_PATH.read_text(encoding="utf-8")
    replacements = {
        "__PLATFORM_NAME__": PLATFORM_NAME,
        "__PLATFORM_SUBTITLE__": PLATFORM_SUBTITLE,
        "__PLATFORM_TAGLINE__": PLATFORM_TAGLINE,
        "__PLATFORM_VERSION__": PLATFORM_VERSION,
        "__MODE_BADGE__": mode_badge,
        "__DEMO_MODE__": "true" if demo_mode else "false",
    }
    for key, value in replacements.items():
        html = html.replace(key, value)
    return html
