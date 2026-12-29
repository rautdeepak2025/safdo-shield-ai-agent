from pathlib import Path

from core.ui_template import render_control_centre_html


def _assert_scripts_closed(html: str) -> None:
    assert "<\\/script>" not in html
    assert html.count("<script") == html.count("</script>")


def test_control_centre_script_tag_is_closed():
    _assert_scripts_closed(render_control_centre_html(demo_mode=True))


def test_judge_demo_script_tag_is_closed():
    html = (Path(__file__).resolve().parents[1] / "docs" / "index.html").read_text(encoding="utf-8")
    _assert_scripts_closed(html)
