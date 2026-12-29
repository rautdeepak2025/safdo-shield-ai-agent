"""CLI Scripted Demo Runner for Safdo Shield AI.

Runs all 10 synthetic demo scenarios on a fresh temporary DB and optionally writes
the real recorded JSON output for the static GitHub Pages judge demo.
"""

from __future__ import annotations

import argparse
import datetime
import json
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agent_core import SovereignPulseAgent
from core.branding import PLATFORM_NAME, PLATFORM_TAGLINE, PLATFORM_VERSION
from core.demo_scenarios import run_all_scenarios
from core.injection_detector import PromptInjectionDetector
from tests.test_red_team_injections import BENIGN_CONTROLS, RED_TEAM_INJECTIONS


def main() -> int:
    parser = argparse.ArgumentParser(description="Run all 10 Safdo Shield AI synthetic demo scenarios.")
    parser.add_argument("--export-json", type=str, default="", help="Optional path to save recorded replay JSON.")
    args = parser.parse_args()

    with tempfile.TemporaryDirectory() as td:
        agent = SovereignPulseAgent(db_path=Path(td) / "recorded_demo.db", use_local_llm=False)
        suite = run_all_scenarios(agent)

        det = PromptInjectionDetector(use_embeddings=False)
        rt_blocked = sum(1 for _, p in RED_TEAM_INJECTIONS if det.analyze(p).detected)
        rt_fp = sum(1 for _, p in BENIGN_CONTROLS if det.analyze(p).detected)

        payload = {
            "recorded_replay": True,
            "notice": "Recorded replay generated from real local Safdo Shield AI engine outputs (synthetic data only).",
            "platform": PLATFORM_NAME,
            "tagline": PLATFORM_TAGLINE,
            "version": PLATFORM_VERSION,
            "recorded_at_utc": datetime.datetime.now(datetime.UTC).isoformat(timespec="seconds"),
            "scenarios": suite,
            "red_team_benchmark": {
                "total_attacks": len(RED_TEAM_INJECTIONS),
                "blocked": rt_blocked,
                "block_rate_pct": round((rt_blocked / len(RED_TEAM_INJECTIONS)) * 100, 1),
                "benign_total": len(BENIGN_CONTROLS),
                "false_positives": rt_fp,
            },
            "guardians": agent.pdp.list_guardians(),
            "assets": agent.assets.list_assets(),
            "audit_verification": agent.ledger.verify_chain(),
            "recent_audit_events": agent.ledger.list_recent(25),
        }

    print(
        f"SCENARIOS: {suite['matched_expected']}/{suite['total']} matched expected "
        f"(avg {suite['avg_latency_ms']} ms/scenario, chain_valid={suite['chain_valid']})"
    )
    print(
        f"RED_TEAM: {rt_blocked}/{len(RED_TEAM_INJECTIONS)} "
        f"({payload['red_team_benchmark']['block_rate_pct']}%) blocked, "
        f"{rt_fp}/{len(BENIGN_CONTROLS)} benign FP"
    )
    if args.export_json:
        out_path = Path(args.export_json)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        out_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        print(f"EXPORTED: {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
