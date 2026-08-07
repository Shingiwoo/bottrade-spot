#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

REQUIRED = {
    "FAST_RELOAD",
    "PULLBACK",
    "CONTINUATION_RECLAIM",
    "PUMP_SQUEEZE",
    "INITIAL_IMPULSE_15M",
}


def load(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument(
        "--shadow-summary",
        type=Path,
        default=Path("shadow_acceptance_v3329/shadow_summary_v3329.json"),
    )
    parser.add_argument("--output", type=Path, default=Path("positive_mode_controls_v3329.json"))
    parser.add_argument(
        "--episode-controls",
        type=Path,
        default=Path("acceptance_v3329_EPISODE_CONTROLS/episode_controls_v3329.json"),
    )
    args = parser.parse_args()

    controls: dict[str, list[dict[str, Any]]] = {mode: [] for mode in REQUIRED}
    for path in args.root.glob("acceptance_v3329_*/hasil_historical_replay_v3_3.json"):
        for record in load(path, []):
            replay = record.get("historical_replay", {})
            outcome = (replay.get("replay_outcome") or {}).get("outcome")
            if replay.get("status") != "READY_SIGNAL" or outcome != "TARGET_FIRST":
                continue
            mode = str(record.get("best_mode") or record.get("watch_lane") or "UNKNOWN")
            if mode in controls:
                controls[mode].append({
                    "symbol": record.get("symbol"),
                    "ready_at": record.get("canonical_signal", {}).get("ready_at"),
                    "event_time": (replay.get("replay_outcome") or {}).get("event_time"),
                    "source": str(path),
                    "plan_generation_id": record.get("plan_generation_id"),
                })
    episode_controls = load(args.episode_controls, {})
    for item in episode_controls.get("results", []):
        if (
            item.get("lane") == "PUMP_SQUEEZE"
            and item.get("replay", {}).get("outcome") == "TARGET_FIRST"
        ):
            controls["PUMP_SQUEEZE"].append({
                "symbol": item.get("symbol"),
                "control_id": item.get("control_id"),
                "ready_at": item.get("trigger_closed_at"),
                "event_time": item.get("replay", {}).get("event_time"),
                "source": str(args.episode_controls),
                "episode_level": True,
            })
    shadow = load(args.shadow_summary, {})
    for mode, rows in shadow.get("positive_mode_controls", {}).items():
        if mode in controls:
            controls[mode].extend(rows)

    passed = sorted(mode for mode, rows in controls.items() if rows)
    missing = sorted(REQUIRED - set(passed))
    payload = {
        "schema_version": "1.0.0",
        "required_modes": sorted(REQUIRED),
        "passed_modes": passed,
        "missing_modes": missing,
        "controls": controls,
        "verdict": "PASS" if not missing else "PENDING_REAL_MARKET_POSITIVE_CONTROLS",
    }
    args.output.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"POSITIVE_CONTROL_PASS={len(passed)}/{len(REQUIRED)}")
    for mode in sorted(REQUIRED):
        print(f"POSITIVE_CONTROL={mode}:{'PASS' if controls[mode] else 'PENDING'}")
    print(f"POSITIVE_MODE_CONTROL_JSON={args.output}")
    if missing:
        print("PENDING_POSITIVE_MODES=" + ",".join(missing))
        return 3
    print("PASS_V3329_REAL_MARKET_POSITIVE_MODE_CONTROLS")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
