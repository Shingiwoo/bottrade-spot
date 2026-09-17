from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "spot_v4_fair_admission_acceptance_evaluator_v1.py"
spec = importlib.util.spec_from_file_location("fair_acceptance_v1", SCRIPT)
assert spec and spec.loader
MOD = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = MOD
spec.loader.exec_module(MOD)


def write_jsonl(path: Path, rows: list[dict]) -> None:
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def fair_cycle(ts: str, current: list[str], fair: list[str]) -> dict:
    return {
        "observed_at": ts,
        "eligible_pool_count": 3,
        "current_selected_count": len(current),
        "fair_selected_count": len(fair),
        "selection_overlap_count": len(set(current) & set(fair)),
        "fairness_slots": 1,
        "priority_slots": max(0, len(fair) - 1),
        "target_coverage_minutes": 75.0,
        "projected_fair_full_coverage_minutes": 15.0,
        "current_selected_symbols": current,
        "fair_selected_symbols": fair,
        "market_data_requests_added": 0,
        "ready_created": 0,
        "paper_state_mutated": False,
        "strategy_change": "NO",
        "live_order_change": "NO",
        "production_gate_change": "NO",
    }


def sched_cycle(ts: str, peaks: dict[str, float], selected: list[str]) -> dict:
    rows = []
    for symbol, peak in peaks.items():
        rows.append(
            {
                "symbol": symbol,
                "peak_move_pct": peak,
                "selected": symbol in selected,
                "watch_rank": 2 if symbol == "AUSDT" else 0,
            }
        )
    return {
        "observed_at": ts,
        "eligible_count": len(rows),
        "selected_count": len(selected),
        "candidates": rows,
    }


def test_fair_rescues_pre4_mover_without_losing_priority(tmp_path: Path) -> None:
    fair_path = tmp_path / "fair.jsonl"
    sched_path = tmp_path / "sched.jsonl"
    write_jsonl(
        fair_path,
        [
            fair_cycle("2026-09-17T00:00:00Z", ["AUSDT", "CUSDT"], ["AUSDT", "BUSDT"]),
            fair_cycle("2026-09-17T00:05:00Z", ["AUSDT", "CUSDT"], ["AUSDT", "BUSDT"]),
            fair_cycle("2026-09-17T00:10:00Z", ["AUSDT", "CUSDT"], ["AUSDT", "BUSDT"]),
        ],
    )
    write_jsonl(
        sched_path,
        [
            sched_cycle("2026-09-17T00:00:20Z", {"AUSDT": 1.0, "BUSDT": 1.0, "CUSDT": 0.0}, ["AUSDT", "CUSDT"]),
            sched_cycle("2026-09-17T00:05:20Z", {"AUSDT": 1.2, "BUSDT": 3.0, "CUSDT": 0.1}, ["AUSDT", "CUSDT"]),
            sched_cycle("2026-09-17T00:10:20Z", {"AUSDT": 1.5, "BUSDT": 5.0, "CUSDT": 0.2}, ["AUSDT", "CUSDT"]),
        ],
    )
    report = MOD.evaluate(MOD._load_fair_cycles(fair_path), sched_path)
    m4 = report["mover_coverage"]["4.0"]
    assert m4["observable_pre_threshold_symbol_count"] == 1
    assert m4["current_selected_before_threshold_count"] == 0
    assert m4["fair_selected_before_threshold_count"] == 1
    assert m4["fair_only_rescue_count"] == 1
    assert m4["fair_only_rescue_symbols"] == ["BUSDT"]
    assert m4["fair_median_lead_minutes"] == 10.333333
    assert report["selection_retention"]["watch_rank2_retention_rate"] == 1.0
    assert report["safety_integrity"] == "PASS"


def test_left_censored_mover_is_not_counted_as_prethreshold_evidence(tmp_path: Path) -> None:
    fair_path = tmp_path / "fair.jsonl"
    sched_path = tmp_path / "sched.jsonl"
    write_jsonl(
        fair_path,
        [fair_cycle("2026-09-17T00:00:00Z", ["AUSDT"], ["AUSDT"])]
    )
    write_jsonl(
        sched_path,
        [sched_cycle("2026-09-17T00:00:10Z", {"AUSDT": 20.0}, ["AUSDT"])]
    )
    report = MOD.evaluate(MOD._load_fair_cycles(fair_path), sched_path)
    assert report["mover_coverage"]["4.0"]["observable_pre_threshold_symbol_count"] == 0
    assert report["mover_coverage"]["12.0"]["observable_pre_threshold_symbol_count"] == 0
    assert report["mover_coverage"]["20.0"]["observable_pre_threshold_symbol_count"] == 0


def test_pair_tolerance_rejects_distant_cycles(tmp_path: Path) -> None:
    fair_path = tmp_path / "fair.jsonl"
    sched_path = tmp_path / "sched.jsonl"
    write_jsonl(fair_path, [fair_cycle("2026-09-17T00:00:00Z", ["AUSDT"], ["AUSDT"])])
    write_jsonl(sched_path, [sched_cycle("2026-09-17T00:10:00Z", {"AUSDT": 1.0}, ["AUSDT"])])
    report = MOD.evaluate(
        MOD._load_fair_cycles(fair_path), sched_path, pair_tolerance_seconds=180.0
    )
    assert report["paired_cycle_count"] == 0
    assert report["pair_rate_vs_scheduler"] == 0.0


def test_excluded_bstock_is_integrity_failure_and_not_mover_evidence(tmp_path: Path) -> None:
    fair_path = tmp_path / "fair.jsonl"
    sched_path = tmp_path / "sched.jsonl"
    write_jsonl(
        fair_path,
        [
            fair_cycle(
                "2026-09-17T03:00:00Z",
                ["AUSDT"],
                ["AAPLBUSDT"],
            ),
            fair_cycle(
                "2026-09-17T03:05:00Z",
                ["AUSDT"],
                ["AAPLBUSDT"],
            ),
        ],
    )
    write_jsonl(
        sched_path,
        [
            sched_cycle(
                "2026-09-17T03:00:10Z",
                {"AUSDT": 1.0, "AAPLBUSDT": 1.0},
                ["AUSDT"],
            ),
            sched_cycle(
                "2026-09-17T03:05:10Z",
                {"AUSDT": 1.0, "AAPLBUSDT": 10.0},
                ["AUSDT"],
            ),
        ],
    )
    report = MOD.evaluate(MOD._load_fair_cycles(fair_path), sched_path)
    assert report["crypto_only_integrity"] == "FAIL"
    assert report["crypto_only_excluded_symbols"] == ["AAPLBUSDT"]
    assert report["mover_coverage"]["4.0"]["observable_pre_threshold_symbol_count"] == 0


def test_scheduler_denominator_respects_not_before(tmp_path: Path) -> None:
    fair_path = tmp_path / "fair.jsonl"
    sched_path = tmp_path / "sched.jsonl"
    write_jsonl(
        fair_path,
        [fair_cycle("2026-09-17T03:00:00Z", ["AUSDT"], ["AUSDT"])],
    )
    write_jsonl(
        sched_path,
        [
            sched_cycle("2026-09-17T02:00:00Z", {"AUSDT": 1.0}, ["AUSDT"]),
            sched_cycle("2026-09-17T03:00:10Z", {"AUSDT": 1.0}, ["AUSDT"]),
        ],
    )
    cutoff = MOD._ts("2026-09-17T02:26:01Z")
    report = MOD.evaluate(
        MOD._load_fair_cycles(fair_path, not_before=cutoff),
        sched_path,
        not_before=cutoff,
    )
    assert report["scheduler_cycle_count"] == 1
    assert report["paired_cycle_count"] == 1
    assert report["pair_rate_vs_scheduler"] == 1.0
