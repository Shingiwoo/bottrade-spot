from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path
import sys

import pytest

ROOT = Path(__file__).resolve().parents[1]
RUNNER_PATH = ROOT / "scripts" / "spot_v4_causal_feature_snapshot_v1.py"
spec = importlib.util.spec_from_file_location("f1_collector_runner", RUNNER_PATH)
assert spec and spec.loader
runner = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = runner
spec.loader.exec_module(runner)


def bars(
    decision: datetime,
    count: int = 90,
    minutes: int = 5,
    start_price: float = 100.0,
):
    start = decision - timedelta(minutes=minutes * count)
    out = []
    for i in range(count):
        open_at = start + timedelta(minutes=minutes * i)
        close_at = open_at + timedelta(minutes=minutes) - timedelta(milliseconds=1)
        price = start_price * (1 + i * 0.0005)
        out.append(
            {
                "open_time": int(open_at.timestamp() * 1000),
                "open": price,
                "high": price * 1.002,
                "low": price * 0.998,
                "close": price * 1.001,
                "base_volume": 100 + i,
                "close_time": int(close_at.timestamp() * 1000),
                "quote_volume": 10000 + i * 100,
                "trade_count": 100,
                "taker_buy_base": 55,
                "taker_buy_quote": 5500 + i * 50,
            }
        )
    return out


def fixture(signal: str = "BSP-test", generation: str = "UG-test"):
    decision = datetime(2026, 10, 5, 13, 20, tzinfo=UTC)
    anchor = {
        "signal_id": signal,
        "opportunity_id": "UO-test",
        "generation_id": generation,
        "plan_hash": "abc",
        "symbol": "TESTUSDT",
        "decision_at": decision.isoformat().replace("+00:00", "Z"),
        "lane": "FAST",
        "entry_reference": 103.0,
    }
    plan = {
        "strategy": None,
        "profile": None,
        "market_context": {
            "observed_at": "2026-10-05T13:19:30Z",
            "source_cutoffs": {
                "coin_closed_bar_cutoff_at": "2026-10-05T13:19:00Z"
            },
        },
        "qualification": {
            "liquidity": {
                "observed_at": "2026-10-05T13:19:40Z",
                "spread_pct": 0.1,
            }
        },
        "source_provenance": {
            "first_seen_at": "2026-10-05T13:00:00Z",
            "sources": ["FRESH_ROTATION"],
            "source_class": "FRESH_ROTATION_ONLY",
        },
        "contract_versions": {"entry_contract": "x"},
    }
    coin = {
        tf: bars(
            decision,
            90,
            5 if tf == "5M" else 15 if tf == "15M" else 60,
            100,
        )
        for tf in runner.MODEL.TF_ORDER
    }
    btc = {
        tf: bars(decision, 90, 15 if tf == "15M" else 60, 100000)
        for tf in ("4H", "1H", "15M")
    }
    snapshot = runner.MODEL.build_feature_snapshot(
        anchor=anchor,
        plan=plan,
        coin_bars=coin,
        btc_bars=btc,
    )
    runner.MODEL.validate_feature_snapshot(snapshot)
    return decision, anchor, plan, snapshot


def test_incremental_missing_then_already_collected():
    decision, anchor, plan, snapshot = fixture()

    missing, preserved, exclusions = runner.prepare_incremental_candidates(
        [(anchor, plan)],
        [],
        activation_at=decision - timedelta(minutes=1),
    )
    assert len(missing) == 1
    assert preserved == []
    assert exclusions == {}

    missing2, preserved2, exclusions2 = runner.prepare_incremental_candidates(
        [(anchor, plan)],
        [snapshot],
        activation_at=decision - timedelta(minutes=1),
    )
    assert missing2 == []
    assert len(preserved2) == 1
    assert exclusions2["ALREADY_COLLECTED"] == 1


def test_incremental_activation_cutoff_excludes_old_anchor():
    decision, anchor, plan, _ = fixture()
    missing, preserved, exclusions = runner.prepare_incremental_candidates(
        [(anchor, plan)],
        [],
        activation_at=decision + timedelta(seconds=1),
    )
    assert missing == []
    assert preserved == []
    assert exclusions["PRE_ACTIVATION"] == 1


def test_incremental_identity_drift_fails_closed():
    decision, anchor, plan, snapshot = fixture()
    drift = dict(anchor)
    drift["generation_id"] = "UG-different"

    with pytest.raises(ValueError, match="F1_INCREMENTAL_IDENTITY_DRIFT"):
        runner.prepare_incremental_candidates(
            [(drift, plan)],
            [snapshot],
            activation_at=decision - timedelta(minutes=1),
        )


def test_incremental_existing_signal_collision_fails_closed():
    _, anchor, plan, snapshot = fixture()
    bad = dict(snapshot)
    bad["identity"] = dict(snapshot["identity"])
    bad["identity"]["generation_id"] = "UG-other"

    with pytest.raises(
        ValueError,
        match="F1_INCREMENTAL_EXISTING_SIGNAL_COLLISION",
    ):
        runner.prepare_incremental_candidates(
            [(anchor, plan)],
            [snapshot, bad],
            activation_at=None,
        )


def test_merge_preserves_and_sorts_exact_snapshots():
    decision, anchor, plan, old = fixture("BSP-old", "UG-old")
    newer_anchor = dict(anchor)
    newer_anchor["signal_id"] = "BSP-new"
    newer_anchor["opportunity_id"] = "UO-new"
    newer_anchor["generation_id"] = "UG-new"
    newer_anchor["plan_hash"] = "new-hash"
    newer_anchor["decision_at"] = (
        decision + timedelta(minutes=5)
    ).isoformat().replace("+00:00", "Z")

    coin = {
        tf: bars(
            decision + timedelta(minutes=5),
            90,
            5 if tf == "5M" else 15 if tf == "15M" else 60,
            100,
        )
        for tf in runner.MODEL.TF_ORDER
    }
    btc = {
        tf: bars(
            decision + timedelta(minutes=5),
            90,
            15 if tf == "15M" else 60,
            100000,
        )
        for tf in ("4H", "1H", "15M")
    }
    newer = runner.MODEL.build_feature_snapshot(
        anchor=newer_anchor,
        plan=plan,
        coin_bars=coin,
        btc_bars=btc,
    )
    runner.MODEL.validate_feature_snapshot(newer)

    merged = runner.merge_snapshots([old], [newer])
    assert [row["identity"]["signal_id"] for row in merged] == [
        "BSP-old",
        "BSP-new",
    ]


def test_merge_duplicate_exact_identity_fails_closed():
    _, _, _, snapshot = fixture()
    with pytest.raises(
        ValueError,
        match="F1_INCREMENTAL_DUPLICATE_MERGED_IDENTITY",
    ):
        runner.merge_snapshots([snapshot], [snapshot])
