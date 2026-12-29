"""v0.5.0 Judge Demo (Recorded Replay) & Rebrand Verification Tests."""

from __future__ import annotations

import json
from pathlib import Path

from core.branding import PLATFORM_NAME, PLATFORM_SUBTITLE, PLATFORM_TAGLINE

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_branding_uses_safdo_shield_ai_and_official_tagline():
    assert PLATFORM_NAME == "Safdo Shield AI"
    assert PLATFORM_SUBTITLE == "Agentic Security & Trust Guardian"
    assert PLATFORM_TAGLINE == "The intelligence to act. The authority to protect."


def test_static_judge_demo_replay_is_generated_from_real_engine_and_clearly_labeled():
    replay_path = REPO_ROOT / "docs" / "recorded_demo_replay.json"
    assert replay_path.exists()
    data = json.loads(replay_path.read_text(encoding="utf-8"))
    assert data["recorded_replay"] is True
    assert data["scenarios"]["total"] == 10
    assert data["scenarios"]["matched_expected"] == 10
    assert data["audit_verification"]["valid"] is True
    assert data["red_team_benchmark"]["total_attacks"] == 45
    assert data["red_team_benchmark"]["false_positives"] == 0

    index_html = (REPO_ROOT / "docs" / "index.html").read_text(encoding="utf-8")
    assert "Safdo Shield AI" in index_html
    assert "The intelligence to act. The authority to protect." in index_html
    assert "RECORDED REPLAY" in index_html.upper()
    assert "S01_injected_invoice" in index_html


def test_pitch_deck_html_rebranded_and_free_of_false_20_of_20_claims():
    deck_html = (REPO_ROOT / "docs" / "pitch_deck.html").read_text(encoding="utf-8")
    assert "Safdo Shield AI" in deck_html
    assert "20/20" not in deck_html
    assert "SovereignPulse" not in deck_html
