from __future__ import annotations

from datetime import datetime
import importlib.util
from pathlib import Path
import sys
from zoneinfo import ZoneInfo

from screener_v33.spot_v4.signal_performance_report_v1 import aggregate, render_report_telegram

WIB = ZoneInfo("Asia/Jakarta")


def decision(signal_id: str):
    return {
        "identity": {
            "signal_id": signal_id,
            "symbol": "TESTUSDT",
            "decision_at": "2026-09-19T12:00:00Z",
        },
        "state": {"lane": "FAST", "strategy": "TEST", "profile": "TEST"},
        "price": {"entry_reference": 100.0},
        "risk": {"invalidation": 95.0},
        "targets": [
            {"level": 1, "label": "TP1", "price": 104.0, "return_pct": 4.0},
            {"level": 2, "label": "TP2", "price": 110.0, "return_pct": 10.0},
            {"level": 3, "label": "TP3", "price": 120.0, "return_pct": 20.0},
        ],
    }


def update(*, highest: int, invalid: bool, state: str):
    return {
        "monitoring": {
            "highest_tp_hit": highest,
            "invalidated": invalid,
            "state": state,
        }
    }


def test_closed_outcome_buckets_and_invalid_loss_do_not_double_count():
    pairs = [
        (decision("TP"), update(highest=3, invalid=False, state="TARGETS_REACHED")),
        (decision("SL"), update(highest=0, invalid=True, state="INVALID")),
        (decision("AFTER"), update(highest=2, invalid=True, state="INVALID")),
        (decision("OTHER"), update(highest=0, invalid=False, state="CLOSED")),
    ]
    report = aggregate(pairs, cadence="DAILY")
    counts = report["counts"]
    assert counts["closed"] == 4
    assert counts["tp_outcome"] == 1
    assert counts["sl_before_tp1"] == 1
    assert counts["closed_after_tp"] == 1
    assert counts["other_closed"] == 1
    assert report["invariants"]["closed_outcome_buckets_reconcile"] is True
    assert report["invariants"]["invalid_loss_counts_sl_before_tp1_only"] is True

    # +20 (TP3) -5 (SL before TP1) +10 (closed after TP2), OTHER contributes 0.
    assert report["performance"]["net_signal_performance_pct"] == 25.0
    assert report["performance"]["invalid_loss_pct"] == -5.0
    assert report["performance"]["contribution_count"] == 3

    text = render_report_telegram(report)
    assert "TP outcome: 1" in text
    assert "SL before TP1: 1" in text
    assert "Closed after TP: 1" in text
    assert "Other closed: 1" in text


def _load_dispatcher():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_signal_performance_report_v1.py"
    spec = importlib.util.spec_from_file_location("report_dispatcher_test", path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    return module


def test_dispatcher_daily_due_and_idempotent():
    mod = _load_dispatcher()
    now = datetime(2026, 9, 20, 14, 0, tzinfo=WIB)
    due = mod.due_periods(now=now, state={})
    assert [row[0] for row in due] == ["DAILY"]
    end = due[0][2]
    due2 = mod.due_periods(
        now=now,
        state={"last_daily_period_end": mod._iso(end)},
    )
    assert due2 == []


def test_dispatcher_weekly_and_monthly_boundaries():
    mod = _load_dispatcher()

    monday = datetime(2026, 9, 21, 0, 10, tzinfo=WIB)
    assert [row[0] for row in mod.due_periods(now=monday, state={})] == [
        "DAILY",
        "WEEKLY",
    ]

    first_monday = datetime(2026, 6, 1, 0, 10, tzinfo=WIB)
    assert [row[0] for row in mod.due_periods(now=first_monday, state={})] == [
        "DAILY",
        "WEEKLY",
        "MONTHLY",
    ]


def test_dispatcher_dry_run_is_read_only(tmp_path):
    mod = _load_dispatcher()
    now = datetime(2026, 9, 20, 14, 0, tzinfo=WIB)
    summary = mod.run_once(
        tmp_path,
        now=now,
        dry_run=True,
        run_major_mover_internal=True,
    )
    assert summary["major_mover_internal"]["status"] == "SKIPPED_DRY_RUN"
    assert summary["due_count"] == 1
    assert summary["deliveries"][0]["delivery"]["action"] == "DRY_RUN"
    assert not (tmp_path / "research/spot_v4_signal_performance_report_v1").exists()


def test_report_includes_period_and_signal_id_coverage_in_decision_order():
    pairs = [
        (
            {
                **decision("MSP-LATE"),
                "identity": {
                    "signal_id": "MSP-LATE",
                    "symbol": "TESTUSDT",
                    "decision_at": "2026-09-20T16:30:00Z",
                },
            },
            update(highest=0, invalid=True, state="INVALID"),
        ),
        (
            {
                **decision("MSP-EARLY"),
                "identity": {
                    "signal_id": "MSP-EARLY",
                    "symbol": "TESTUSDT",
                    "decision_at": "2026-09-19T17:15:00Z",
                },
            },
            update(highest=1, invalid=False, state="TARGETS_REACHED"),
        ),
    ]
    report = aggregate(
        pairs,
        cadence="DAILY",
        period_start="2026-09-19T17:00:00Z",
        period_end="2026-09-20T17:00:00Z",
    )
    assert report["schema_version"] == "1.2.0"
    assert report["coverage"]["first_signal_id"] == "MSP-EARLY"
    assert report["coverage"]["last_signal_id"] == "MSP-LATE"
    assert report["coverage"]["signal_count"] == 2
    text = render_report_telegram(report)
    assert "Periode: 20 Sep 2026 (WIB)" in text
    assert "Signal ID: MSP-EARLY → MSP-LATE" in text


def test_weekly_period_label_is_inclusive_wib_calendar_range():
    report = aggregate(
        [],
        cadence="WEEKLY",
        period_start="2026-09-13T17:00:00Z",
        period_end="2026-09-20T17:00:00Z",
    )
    text = render_report_telegram(report)
    assert "Periode: 14–20 Sep 2026 (WIB)" in text
    assert "Signal ID: - (tidak ada signal)" in text


def test_report_prefers_public_short_ids_when_available():
    pairs = [
        (
            {
                **decision("MSP-FIRST"),
                "identity": {
                    "signal_id": "MSP-FIRST",
                    "symbol": "TESTUSDT",
                    "decision_at": "2026-09-19T17:15:00Z",
                },
            },
            update(highest=1, invalid=False, state="TARGETS_REACHED"),
        ),
        (
            {
                **decision("MSP-LAST"),
                "identity": {
                    "signal_id": "MSP-LAST",
                    "symbol": "TESTUSDT",
                    "decision_at": "2026-09-20T16:30:00Z",
                },
            },
            update(highest=0, invalid=True, state="INVALID"),
        ),
    ]
    report = aggregate(
        pairs,
        cadence="DAILY",
        period_start="2026-09-19T17:00:00Z",
        period_end="2026-09-20T17:00:00Z",
        public_signal_ids={
            "MSP-FIRST": "BS#400101",
            "MSP-LAST": "BS#400129",
        },
    )
    assert report["coverage"]["first_signal_id"] == "MSP-FIRST"
    assert report["coverage"]["last_signal_id"] == "MSP-LAST"
    assert report["coverage"]["first_public_signal_id"] == "BS#400101"
    assert report["coverage"]["last_public_signal_id"] == "BS#400129"
    text = render_report_telegram(report)
    assert "Signal ID: BS#400101 → BS#400129" in text
    assert "MSP-FIRST" not in text
