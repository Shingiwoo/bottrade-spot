#!/usr/bin/env python3
from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any


def read_json(path: Path, default: Any) -> Any:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return default


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--shadow-root", type=Path, default=Path("shadow_acceptance_v3332"))
    parser.add_argument("--output", type=Path, default=Path("smc_shadow_report_v3332.json"))
    args = parser.parse_args()

    states = read_json(args.shadow_root / "ready_state.json", {})
    outcomes_by_score: defaultdict[str, Counter[str]] = defaultdict(Counter)
    outcomes_by_mode: defaultdict[str, Counter[str]] = defaultdict(Counter)
    tag_outcomes: defaultdict[str, Counter[str]] = defaultdict(Counter)
    rows: list[dict[str, Any]] = []

    for key, state in states.items():
        if not isinstance(state, dict):
            continue
        smc = state.get("smc_confluence") or {}
        score = int(smc.get("score", 0) or 0)
        mode = str(state.get("mode", "UNKNOWN"))
        outcome = str((state.get("outcome") or {}).get("outcome", "PENDING"))
        outcomes_by_score[str(score)][outcome] += 1
        outcomes_by_mode[mode][outcome] += 1
        for tag in smc.get("positives", []) or []:
            tag_outcomes[str(tag)][outcome] += 1
        rows.append({
            "state_key": key,
            "symbol": state.get("symbol"),
            "mode": mode,
            "ready_at": (state.get("plan") or {}).get("ready_at"),
            "outcome": outcome,
            "event_time": (state.get("outcome") or {}).get("event_time"),
            "smc_score": score,
            "smc_pass": bool(smc.get("production_confluence", False)),
            "smc_positives": list(smc.get("positives", []) or []),
            "smc_warnings": list(smc.get("warnings", []) or []),
        })

    payload = {
        "schema_version": "1.0.0",
        "source": str(args.shadow_root),
        "ready_total": len(rows),
        "outcomes_by_smc_score": {key: dict(value) for key, value in sorted(outcomes_by_score.items(), key=lambda item: int(item[0]))},
        "outcomes_by_mode": {key: dict(value) for key, value in sorted(outcomes_by_mode.items())},
        "tag_outcomes": {key: dict(value) for key, value in sorted(tag_outcomes.items())},
        "records": rows,
        "interpretation": "SMC is shadow-only; report measures separation, not production eligibility.",
    }
    args.output.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"SMC_SHADOW_REPORT={args.output}")
    print(f"SMC_READY_TOTAL={len(rows)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
