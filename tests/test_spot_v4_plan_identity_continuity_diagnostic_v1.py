from types import SimpleNamespace

import pandas as pd

from research import spot_v4_plan_identity_continuity_diagnostic_v1 as m


def _snap(fp, entry=10.0, zone=(9.0, 11.0), stop=8.0, tp1=12.0):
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


def test_mask_drops_expected_components():
    identity = {
        "strategy": "CONTINUATION_V4",
        "lane": "FAST",
        "direction": "LONG",
        "zone_id": "Z1",
        "invalid_source": "S1",
        "support_tier": "T1",
        "target_source": "TP",
    }
    changed = dict(identity, zone_id="Z2", support_tier="T2")
    assert m._masked(identity, "FULL") != m._masked(changed, "FULL")
    assert m._masked(identity, "NO_ZONE") != m._masked(changed, "NO_ZONE")
    assert m._masked(identity, "SOURCE_CORE") == m._masked(changed, "SOURCE_CORE")
    assert m._masked(identity, "OWNER_ONLY") == m._masked(changed, "OWNER_ONLY")


def test_geometry_diag_is_descriptive():
    frozen = {
        "entry_zone": [9.0, 11.0],
        "invalid_below": 8.0,
        "tp1": 12.0,
    }
    current = {
        "entry_zone": [9.5, 11.5],
        "invalid_below": 8.08,
        "tp1": 12.12,
    }
    g = m._geometry_diag(frozen, current, 10.0)
    assert round(g["entry_zone_overlap_ratio"], 6) == 0.6
    assert round(g["entry_zone_midpoint_drift_pct"], 6) == 5.0
    assert round(g["invalid_below_drift_pct"], 6) == 1.0
    assert round(g["tp1_drift_pct"], 6) == 1.0
    assert g["current_entry_inside_frozen_zone"] is True


def test_valid_zone_only_break_preserves_source_core_and_owner(monkeypatch):
    cutoffs = [
        pd.Timestamp("2026-01-01T00:00:00Z"),
        pd.Timestamp("2026-01-01T00:05:00Z"),
        pd.Timestamp("2026-01-01T00:10:00Z"),
        pd.Timestamp("2026-01-01T00:15:00Z"),
    ]
    snaps = {
        cutoffs[0]: _snap(("CONTINUATION_V4","FAST","Z1","INV","T1","TP"), 10.0),
        cutoffs[1]: _snap(("CONTINUATION_V4","FAST","Z1","INV","T1","TP"), 10.0),
        cutoffs[2]: _snap(("CONTINUATION_V4","FAST","Z2","INV","T1","TP"), 10.1),
        cutoffs[3]: _snap(("CONTINUATION_V4","FAST","Z2","INV","T1","TP"), 10.2),
    }

    class FakeCache:
        def __init__(self, frames):
            pass
        def snapshot(self, item, cutoff):
            return snaps[cutoff]

    monkeypatch.setattr(m.parent, "_CanonicalSnapshotCache", FakeCache)
    monkeypatch.setattr(
        m.base, "_candidate_cutoffs", lambda frame, start, end: cutoffs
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
    assert row["breaks"]["FULL"]["at"] == "2026-01-01T00:10:00+00:00"
    assert row["breaks"]["NO_ZONE"]["at"] is None
    assert row["breaks"]["SOURCE_CORE"]["at"] is None
    assert row["breaks"]["OWNER_ONLY"]["at"] is None
    assert row["first_full_break"]["changed_components"] == ["zone_id"]


def test_invalid_snapshot_breaks_all_masks(monkeypatch):
    cutoffs = [
        pd.Timestamp("2026-01-01T00:00:00Z"),
        pd.Timestamp("2026-01-01T00:05:00Z"),
        pd.Timestamp("2026-01-01T00:10:00Z"),
    ]
    stable = _snap(("CONTINUATION_V4","FAST","Z1","INV","T1","TP"), 10.0)
    snaps = {cutoffs[0]: stable, cutoffs[1]: stable, cutoffs[2]: None}

    class FakeCache:
        def __init__(self, frames):
            pass
        def snapshot(self, item, cutoff):
            return snaps[cutoff]

    monkeypatch.setattr(m.parent, "_CanonicalSnapshotCache", FakeCache)
    monkeypatch.setattr(
        m.base, "_candidate_cutoffs", lambda frame, start, end: cutoffs
    )

    item = SimpleNamespace(
        symbol="TESTUSDT",
        strategy="CONTINUATION_V4",
        lane="FAST",
        decision_anchor_at="2026-01-01T00:00:00Z",
        baseline_decision_at="2026-01-01T00:20:00Z",
    )
    row = m._scan_symbol(item, {"5m": object()})
    for name in m.MASKS:
        assert row["breaks"][name]["reason"] == "SNAPSHOT_INVALID"
    assert row["first_full_break"]["snapshot_valid"] is False


def test_instability_signal_requires_full_low_owner_high():
    rows = []
    for i in range(8):
        rows.append({
            "symbol": f"S{i}",
            "stable_plan_found": True,
            "survive_to_baseline": {
                "FULL": i == 0,
                "NO_ZONE": i < 3,
                "SOURCE_CORE": i < 5,
                "OWNER_ONLY": i < 6,
            },
            "breaks": {
                "FULL": {"at": None if i == 0 else "x", "minutes_from_stable": None if i == 0 else 5},
                "NO_ZONE": {"at": None if i < 3 else "x", "minutes_from_stable": None if i < 3 else 10},
                "SOURCE_CORE": {"at": None if i < 5 else "x", "minutes_from_stable": None if i < 5 else 15},
                "OWNER_ONLY": {"at": None if i < 6 else "x", "minutes_from_stable": None if i < 6 else 20},
            },
            "first_full_break": None,
        })
    summary = m._summary(rows)
    assert summary["survive_to_baseline_pct_by_mask"]["FULL"] == 12.5
    assert summary["survive_to_baseline_pct_by_mask"]["OWNER_ONLY"] == 75.0
    assert summary["full_vs_owner_instability_signal"]["pass"] is True
