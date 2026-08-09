#!/usr/bin/env python3
from __future__ import annotations

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
import statistics
from typing import Any, Mapping


def _load(path: Path) -> dict[str, Any]:
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return {}
    return payload if isinstance(payload, dict) else {}


def _write_csv(path: Path, rows: list[dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    if not rows:
        path.write_text("", encoding="utf-8")
        return
    fields: list[str] = []
    for row in rows:
        for key in row:
            if key not in fields:
                fields.append(key)
    with path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(rows)


def _rate(numerator: int, denominator: int) -> float | None:
    return round(numerator / denominator * 100.0, 4) if denominator else None


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--state", type=Path, default=Path(".screener_state/spot_paper_signal_research_v1.json"))
    parser.add_argument("--output-dir", type=Path, default=Path("spot_multi_target_audit_v1"))
    args = parser.parse_args()
    state = _load(args.state)
    signals = list((state.get("signals") or {}).values()) if isinstance(state.get("signals"), dict) else []
    args.output_dir.mkdir(parents=True, exist_ok=True)

    terminal = [row for row in signals if (row.get("outcome") or {}).get("status") == "TERMINAL"]
    active = [row for row in signals if (row.get("outcome") or {}).get("status") == "ACTIVE"]
    tp_rows: list[dict[str, Any]] = []
    for level in range(1, 11):
        defined = 0
        hit = 0
        terminal_defined = 0
        failed_terminal = 0
        active_pending = 0
        for signal in signals:
            outcome = signal.get("outcome") or {}
            targets = outcome.get("targets") or []
            target = next((item for item in targets if int(item.get("level") or 0) == level), None)
            if target is None:
                continue
            defined += 1
            if target.get("state") == "HIT":
                hit += 1
            if outcome.get("status") == "TERMINAL":
                terminal_defined += 1
                if target.get("state") != "HIT":
                    failed_terminal += 1
            elif target.get("state") == "PENDING":
                active_pending += 1
        tp_rows.append(
            {
                "tp_level": level,
                "defined_signal_count": defined,
                "hit_count": hit,
                "hit_rate_defined_pct": _rate(hit, defined),
                "terminal_defined_count": terminal_defined,
                "failed_terminal_count": failed_terminal,
                "terminal_failure_rate_pct": _rate(failed_terminal, terminal_defined),
                "active_pending_count": active_pending,
            }
        )

    highest_distribution = Counter(int((row.get("outcome") or {}).get("highest_tp_hit") or 0) for row in terminal)
    first_unreached_distribution = Counter(str((row.get("outcome") or {}).get("first_unreached_tp")) for row in terminal)
    mfes = [float((row.get("outcome") or {}).get("mfe_pct") or 0.0) for row in terminal]
    maes = [float((row.get("outcome") or {}).get("mae_pct") or 0.0) for row in terminal]
    report = {
        "model": "SPOT_MULTI_TARGET_COHORT_AUDIT_V1",
        "signal_count": len(signals),
        "active_signal_count": len(active),
        "terminal_signal_count": len(terminal),
        "terminal_reason_counts": dict(Counter(str((row.get("outcome") or {}).get("terminal_reason") or "UNKNOWN") for row in terminal)),
        "highest_tp_hit_distribution": {str(k): v for k, v in sorted(highest_distribution.items())},
        "first_unreached_tp_distribution": dict(sorted(first_unreached_distribution.items())),
        "median_mfe_pct": round(statistics.median(mfes), 6) if mfes else None,
        "median_mae_pct": round(statistics.median(maes), 6) if maes else None,
        "tp_levels": tp_rows,
    }
    (args.output_dir / "report.json").write_text(json.dumps(report, ensure_ascii=False, sort_keys=True, indent=2) + "\n", encoding="utf-8")
    _write_csv(args.output_dir / "tp_level_rates.csv", tp_rows)

    signal_rows: list[dict[str, Any]] = []
    for signal in signals:
        outcome = signal.get("outcome") or {}
        row = {
            "signal_id": signal.get("signal_id"),
            "symbol": signal.get("symbol"),
            "lane": signal.get("lane"),
            "best_mode": signal.get("best_mode"),
            "ready_at": signal.get("ready_at"),
            "target_count": signal.get("target_count"),
            "outcome_status": outcome.get("status"),
            "terminal_reason": outcome.get("terminal_reason"),
            "highest_tp_hit": outcome.get("highest_tp_hit"),
            "first_unreached_tp": outcome.get("first_unreached_tp"),
            "mfe_pct": outcome.get("mfe_pct"),
            "mae_pct": outcome.get("mae_pct"),
        }
        states = {int(t.get("level") or 0): t.get("state") for t in outcome.get("targets") or []}
        for level in range(1, 11):
            row[f"tp{level}"] = states.get(level, "NOT_DEFINED")
        signal_rows.append(row)
    _write_csv(args.output_dir / "signals.csv", signal_rows)
    print(f"SPOT_MULTI_TARGET_COHORT_AUDIT={args.output_dir / 'report.json'}")
    print(f"SIGNAL_COUNT={len(signals)}")
    print(f"TERMINAL_SIGNAL_COUNT={len(terminal)}")
    for row in tp_rows:
        print(f"TP{row['tp_level']}_HIT_RATE_DEFINED_PCT={row['hit_rate_defined_pct']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
