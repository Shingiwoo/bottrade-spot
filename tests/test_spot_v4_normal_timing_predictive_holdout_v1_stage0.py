from types import SimpleNamespace

import pandas as pd

from research import spot_v4_normal_timing_predictive_holdout_v1_stage0 as m


def _snap(fp, entry, zone=(9.0, 11.0), stop=8.0, tp1=12.0):
    return {
        "cutoff": None,
        "entry": float(entry),
        "fingerprint": tuple(fp),
        "geometry": {
            "entry_zone": [float(zone[0]), float(zone[1])],
            "invalid_below": float(stop),
            "tp1": float(tp1),
        },
    }


def _stack(*, one_hour=False):
    return {
        "timeframes": {
            "12h": {"available": False, "adverse": False, "supportive": False},
            "4h": {"available": True, "adverse": False, "supportive": True},
            "1h": {
                "available": True,
                "adverse": not one_hour,
                "supportive": one_hour,
            },
            "15m": {"available": True, "adverse": False, "supportive": True},
            "5m": {"available": True, "adverse": False, "supportive": True},
        }
    }


def test_direction_is_derived_from_frozen_geometry():
    assert m._direction_from_geometry(_snap(("x",), 10.0)) == "LONG"


def test_stage0_stabilizes_on_second_cutoff_and_stops_on_generation_break(monkeypatch):
    cutoffs = [
        pd.Timestamp("2026-01-01T00:00:00Z"),
        pd.Timestamp("2026-01-01T00:05:00Z"),
        pd.Timestamp("2026-01-01T00:10:00Z"),
        pd.Timestamp("2026-01-01T00:15:00Z"),
    ]
    snapshots = {
        cutoffs[0]: _snap(("A",), 10.0, zone=(9.0, 11.0), stop=8.0, tp1=12.0),
        cutoffs[1]: _snap(("A",), 10.1, zone=(9.5, 10.5), stop=8.5, tp1=12.5),
        cutoffs[2]: _snap(("A",), 10.2, zone=(9.7, 10.7), stop=8.7, tp1=12.7),
        cutoffs[3]: None,
    }

    class FakeSnapshotCache:
        def __init__(self, frames):
            pass

        def snapshot(self, item, cutoff):
            return snapshots[cutoff]

    class FakeStackCache:
        def __init__(self, frames):
            pass

        def stack(self, cutoff):
            return _stack(one_hour=False)

    monkeypatch.setattr(m.parent, "_CanonicalSnapshotCache", FakeSnapshotCache)
    monkeypatch.setattr(m.parent, "_TrendlineStackCache", FakeStackCache)
    monkeypatch.setattr(
        m.base,
        "_candidate_cutoffs",
        lambda frame, start, end: cutoffs,
    )

    item = SimpleNamespace(
        symbol="TESTUSDT",
        strategy="CONTINUATION_V4",
        lane="FAST",
        decision_anchor_at="2026-01-01T00:00:00Z",
        baseline_decision_at="2026-01-01T00:20:00Z",
    )
    row = m._scan_symbol(item, {"5m": object()})

    assert row["stable_confirmed_at"] == "2026-01-01T00:05:00+00:00"
    assert row["frozen_geometry"] == {
        "entry_zone": [9.5, 10.5],
        "invalid_below": 8.5,
        "tp1": 12.5,
    }
    assert row["frozen_plan_identity"]["direction"] == "LONG"
    assert row["policy_a_at"] == "2026-01-01T00:10:00+00:00"
    assert row["policy_b_at"] is None
    assert row["policy_b_comparison_source"] == "CANONICAL_BASELINE_FALLBACK"
    assert row["ltf_leading_at_policy_a"] is True
    assert row["generation_break_at"] == "2026-01-01T00:15:00+00:00"
    assert row["candidate_recall_preserved"] is True


def test_policy_b_can_equal_policy_a_when_1h_already_aligned(monkeypatch):
    cutoffs = [
        pd.Timestamp("2026-01-01T00:00:00Z"),
        pd.Timestamp("2026-01-01T00:05:00Z"),
        pd.Timestamp("2026-01-01T00:10:00Z"),
    ]
    snap = _snap(("A",), 10.0)

    class FakeSnapshotCache:
        def __init__(self, frames):
            pass

        def snapshot(self, item, cutoff):
            return snap

    class FakeStackCache:
        def __init__(self, frames):
            pass

        def stack(self, cutoff):
            return _stack(one_hour=True)

    monkeypatch.setattr(m.parent, "_CanonicalSnapshotCache", FakeSnapshotCache)
    monkeypatch.setattr(m.parent, "_TrendlineStackCache", FakeStackCache)
    monkeypatch.setattr(
        m.base,
        "_candidate_cutoffs",
        lambda frame, start, end: cutoffs,
    )

    item = SimpleNamespace(
        symbol="TESTUSDT",
        strategy="CONTINUATION_V4",
        lane="FAST",
        decision_anchor_at="2026-01-01T00:00:00Z",
        baseline_decision_at="2026-01-01T00:20:00Z",
    )
    row = m._scan_symbol(item, {"5m": object()})

    assert row["policy_a_at"] == "2026-01-01T00:10:00+00:00"
    assert row["policy_b_at"] == "2026-01-01T00:10:00+00:00"
    assert row["ltf_leading_at_policy_a"] is False


def test_stage0_summary_gate_requires_both_thresholds():
    rows = []
    for i in range(8):
        rows.append({
            "symbol": f"S{i}",
            "stable_plan_found": True,
            "policy_a_evaluable": True,
            "policy_b_early_evaluable": i >= 4,
            "policy_b_comparison_source": (
                "CANONICAL_BASELINE_FALLBACK" if i < 4 else "EARLY_1H_ALIGNED"
            ),
            "ltf_leading_at_policy_a": i < 4,
        })
    summary = m._summary(rows)
    assert summary["policy_a_evaluable_n"] == 8
    assert summary["ltf_leading_n"] == 4
    assert summary["outcome_open_gate"]["pass"] is True
    assert summary["candidate_recall_pct"] == 100.0


def test_stage0_checkpoint_rejects_frame_change(tmp_path):
    row = {
        "symbol": "TESTUSDT",
        "stable_plan_found": False,
        "outcome_inspected": False,
    }
    meta = {"frame_sha256": {"5m": "A"}}
    m._save_checkpoint(tmp_path, "TESTUSDT", row, meta)
    loaded, status = m._load_checkpoint(
        tmp_path, "TESTUSDT", {"frame_sha256": {"5m": "B"}}
    )
    assert loaded is None
    assert status == "FRAME_SHA_MISMATCH"
