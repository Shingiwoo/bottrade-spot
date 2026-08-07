#!/usr/bin/env python3
from __future__ import annotations

"""Read-only v3.3.35 forward discovery/READY cohort audit."""

import argparse
import csv
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable

ROOT = Path(__file__).resolve().parents[1]
import sys
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from screener_v33.forward_high_mover import read_forward_rows, summarize_forward_rows


def _float(value: Any) -> float:
    try:
        return float(value or 0.0)
    except (TypeError, ValueError):
        return 0.0


def _flatten(row: dict[str, Any]) -> dict[str, Any]:
    result = dict(row)
    leader = result.pop("leader_rotation", None)
    leader = leader if isinstance(leader, dict) else {}
    result["leader_primary_source"] = leader.get("primary_source")
    result["leader_sources"] = "|".join(str(item) for item in (leader.get("sources") or []))
    result["leader_score"] = leader.get("leader_score")
    for key, value in list(result.items()):
        if isinstance(value, (dict, list, tuple)):
            result[key] = json.dumps(value, ensure_ascii=False, sort_keys=True)
    return result


def _write_csv(path: Path, rows: Iterable[dict[str, Any]]) -> None:
    prepared = [_flatten(dict(row)) for row in rows]
    path.parent.mkdir(parents=True, exist_ok=True)
    if not prepared:
        path.write_text("", encoding="utf-8")
        return
    fields: list[str] = []
    for row in prepared:
        for key in row:
            if key not in fields:
                fields.append(key)
    temp = path.with_suffix(path.suffix + ".tmp")
    with temp.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields)
        writer.writeheader()
        writer.writerows(prepared)
    temp.replace(path)


def _breakdown(rows: list[dict[str, Any]], field: str) -> list[dict[str, Any]]:
    groups: defaultdict[str, list[dict[str, Any]]] = defaultdict(list)
    for row in rows:
        if field == "leader_primary_source":
            leader = row.get("leader_rotation") if isinstance(row.get("leader_rotation"), dict) else {}
            value = leader.get("primary_source") or "NONE"
        else:
            value = row.get(field) or "UNKNOWN"
        groups[str(value)].append(row)
    output: list[dict[str, Any]] = []
    for value, group in sorted(groups.items()):
        high8 = [row for row in group if _float(row.get("max_forward_return_pct")) >= 8.0]
        high4 = [row for row in group if _float(row.get("max_forward_return_pct")) >= 4.0]
        ready_before4 = sum(
            1 for row in high8
            if str(row.get("classification")) == "READY_BEFORE_4PCT"
        )
        discovered = sum(
            1 for row in high8
            if str(row.get("classification")) in {
                "READY_BEFORE_4PCT", "ARMED_BEFORE_4PCT",
                "WATCH_BEFORE_4PCT", "DISCOVERED_BEFORE_4PCT",
            }
        )
        output.append({
            field: value,
            "observation_count": len(group),
            "mover_4pct_count": len(high4),
            "high_mover_8pct_count": len(high8),
            "discovered_before_4pct_count": discovered,
            "ready_before_4pct_count": ready_before4,
            "discovery_recall_pct": round(discovered / len(high8) * 100.0, 4) if high8 else None,
            "ready_recall_pct": round(ready_before4 / len(high8) * 100.0, 4) if high8 else None,
        })
    return output


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--state", type=Path,
        default=Path(".screener_state/forward_high_mover_v3335.json"),
    )
    parser.add_argument(
        "--output-dir", type=Path,
        default=Path("forward_high_mover_audit_v3335"),
    )
    parser.add_argument("--resolved-only", action="store_true")
    args = parser.parse_args()

    rows = read_forward_rows(
        state_path=args.state,
        include_active=not args.resolved_only,
    )
    report = summarize_forward_rows(rows)
    args.output_dir.mkdir(parents=True, exist_ok=True)

    high_movers = [row for row in rows if _float(row.get("max_forward_return_pct")) >= 8.0]
    missed = [row for row in high_movers if str(row.get("classification", "")) == "MISSED_HIGH_MOVER"]
    blocked_rallied = [
        row for row in rows
        if _float(row.get("max_forward_return_pct")) >= 4.0
        and (
            str(row.get("checkpoint_stage", "")) == "BLOCKED"
            or str(row.get("latest_stage", "")) == "BLOCKED"
            or bool(row.get("latest_primary_blocker"))
        )
    ]
    discovery = [row for row in rows if row.get("first_discovered_at")]
    watch = [row for row in rows if row.get("first_watch_at")]
    armed = [row for row in rows if row.get("first_armed_at")]
    ready = [row for row in rows if row.get("first_ready_at")]

    report.update({
        "resolved_only": bool(args.resolved_only),
        "resolved_observation_count": sum(1 for row in rows if row.get("status") == "RESOLVED"),
        "active_observation_count": sum(1 for row in rows if row.get("status") == "ACTIVE"),
        "blocked_but_rallied_count": len(blocked_rallied),
        "missed_high_mover_count": len(missed),
        "stage_counts": dict(Counter(str(row.get("latest_stage") or "UNKNOWN") for row in rows)),
    })
    report_path = args.output_dir / "report.json"
    report_path.write_text(
        json.dumps(report, indent=2, ensure_ascii=False, sort_keys=True) + "\n",
        encoding="utf-8",
    )

    _write_csv(args.output_dir / "all_forward_observations.csv", rows)
    _write_csv(args.output_dir / "high_mover_8pct.csv", high_movers)
    _write_csv(args.output_dir / "missed_high_movers.csv", missed)
    _write_csv(args.output_dir / "blocked_but_rallied.csv", blocked_rallied)
    _write_csv(args.output_dir / "discovery_episode_outcomes.csv", discovery)
    _write_csv(args.output_dir / "watch_episode_outcomes.csv", watch)
    _write_csv(args.output_dir / "armed_episode_outcomes.csv", armed)
    _write_csv(args.output_dir / "ready_episode_outcomes.csv", ready)
    _write_csv(args.output_dir / "coverage_by_mode.csv", _breakdown(rows, "latest_mode"))
    _write_csv(args.output_dir / "coverage_by_status.csv", _breakdown(rows, "latest_status"))
    _write_csv(args.output_dir / "coverage_by_source.csv", _breakdown(rows, "leader_primary_source"))

    print(f"SPOT_OUTCOME_COHORT_AUDIT={report_path}")
    print(f"ROW_COUNT={report['row_count']}")
    print(f"HIGH_MOVER_8PCT_COUNT={report['high_mover_8pct_count']}")
    print(f"MISSED_HIGH_MOVER_COUNT={len(missed)}")
    print(f"BLOCKED_BUT_RALLIED_COUNT={len(blocked_rallied)}")
    print(f"HIGH_MOVER_DISCOVERY_RECALL_PCT={report['high_mover_discovery_recall_pct']}")
    print(f"HIGH_MOVER_READY_RECALL_PCT={report['high_mover_ready_recall_pct']}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
