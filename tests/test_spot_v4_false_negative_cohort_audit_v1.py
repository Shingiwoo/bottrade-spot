from __future__ import annotations

import importlib.util
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
PATH = ROOT / "scripts" / "spot_v4_false_negative_cohort_audit_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_false_negative_cohort_audit_v1_testdep", PATH)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def row(
    symbol: str,
    *,
    max_return: float = 25.0,
    discovered: str | None = None,
    watch: str | None = None,
    armed: str | None = None,
    ready: str | None = None,
    first4: str = "2026-08-08T08:00:00+00:00",
    blocker: str = "",
    observation: str | None = None,
):
    return {
        "symbol": symbol,
        "observation_id": observation or f"{symbol}:obs",
        "checkpoint_at": "2026-08-08T06:00:00+00:00",
        "checkpoint_price": 1.0,
        "checkpoint_change_24h_pct": 5.0,
        "first_discovered_at": discovered,
        "first_watch_at": watch,
        "first_armed_at": armed,
        "first_ready_at": ready,
        "first_4pct_at": first4,
        "max_forward_return_pct": max_return,
        "latest_primary_blocker": blocker,
    }


def test_stage_priority_is_ready_then_armed_then_watch_then_discovery() -> None:
    rows = [
        row("ACTUSDT", discovered="2026-08-08T06:10:00+00:00", watch="2026-08-08T06:20:00+00:00", armed="2026-08-08T06:30:00+00:00", ready="2026-08-08T06:40:00+00:00"),
        row("TUTUSDT", discovered="2026-08-08T06:10:00+00:00", watch="2026-08-08T06:20:00+00:00", armed="2026-08-08T06:30:00+00:00"),
        row("NOMUSDT", discovered="2026-08-08T06:10:00+00:00", watch="2026-08-08T06:20:00+00:00"),
        row("PYRUSDT", discovered="2026-08-08T06:10:00+00:00"),
        row("LATEUSDT", discovered="2026-08-08T09:00:00+00:00"),
    ]
    report = MOD.build_report(rows)
    assert report["classification_counts"] == {
        MOD.ARMED_BEFORE_4: 1,
        MOD.DISCOVERY_BEFORE_4: 1,
        MOD.LATE_OR_MISSED: 1,
        MOD.READY_BEFORE_4: 1,
        MOD.WATCH_BEFORE_4: 1,
    }
    assert report["high_mover_symbol_count"] == 5
    assert report["ready_ever_symbol_count"] == 1
    assert report["no_ready_ever_symbol_count"] == 4


def test_unique_symbol_denominator_deduplicates_overlapping_observations() -> None:
    rows = [
        row("TUTUSDT", armed="2026-08-08T07:30:00+00:00", observation="TUT:1", max_return=25.0),
        row("TUTUSDT", armed="2026-08-08T06:30:00+00:00", observation="TUT:2", max_return=90.0),
        row("BICOUSDT", discovered="2026-08-08T06:30:00+00:00", max_return=27.0),
    ]
    report = MOD.build_report(rows)
    assert report["high_mover_observation_count"] == 3
    assert report["high_mover_symbol_count"] == 2
    symbols = {item["symbol"]: item for item in report["symbols"]}
    assert symbols["TUTUSDT"]["classification"] == MOD.ARMED_BEFORE_4
    assert symbols["TUTUSDT"]["representative_observation_id"] == "TUT:2"
    assert symbols["TUTUSDT"]["lead_minutes_before_4pct"] == 90.0


def test_high_mover_threshold_excludes_small_forward_moves() -> None:
    report = MOD.build_report([
        row("SMALLUSDT", max_return=19.999),
        row("BIGUSDT", max_return=20.0, discovered="2026-08-08T06:00:00+00:00"),
    ])
    assert report["high_mover_symbol_count"] == 1
    assert report["symbols"][0]["symbol"] == "BIGUSDT"


def test_latest_blocker_is_explicitly_labeled_mutable_snapshot_only() -> None:
    report = MOD.build_report([
        row(
            "PYRUSDT",
            discovered="2026-08-08T06:00:00+00:00",
            blocker="CHANGE_24H_BELOW_5",
        )
    ])
    item = report["symbols"][0]
    assert item["latest_primary_blocker_snapshot_only"] == "CHANGE_24H_BELOW_5"
    assert report["methodology"]["latest_primary_blocker_warning"] == "MUTABLE_SNAPSHOT_ONLY_NOT_HISTORICAL_BLOCKER_AT_STAGE"


def test_armed_miss_ranking_prefers_longer_pre_4pct_lead() -> None:
    report = MOD.build_report([
        row("DODOUSDT", armed="2026-08-08T07:30:00+00:00", max_return=80.0),
        row("HMSTRUSDT", armed="2026-08-08T06:00:00+00:00", max_return=21.0),
    ])
    top = report["top_armed_before_4_misses"]
    assert [item["symbol"] for item in top] == ["HMSTRUSDT", "DODOUSDT"]
    assert report["armed_before_4_missed_ready_count"] == 2
