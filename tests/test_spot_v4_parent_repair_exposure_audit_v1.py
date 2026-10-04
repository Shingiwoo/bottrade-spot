import pytest

from research import spot_v4_parent_repair_exposure_audit_v1 as m


def test_audit_cohort_and_strata_are_frozen():
    assert len(m.FROZEN_AUDIT_SYMBOLS) == 48
    assert len(set(m.FROZEN_AUDIT_SYMBOLS)) == 48
    assert sum(int(x["sample"]) for x in m.STRATA.values()) == 48
    assert sum(int(x["population"]) for x in m.STRATA.values()) == 102


def test_outcome_metrics_are_explicitly_forbidden():
    for key in ("TP1_first", "SL_first", "MFE_24h", "MAE_24h", "first_event"):
        assert key in m.FORBIDDEN_OUTPUT_KEYS


def test_outcome_blind_guard_rejects_forbidden_payload():
    with pytest.raises(RuntimeError):
        m._assert_outcome_blind({"rows": [{"MFE_24h": 10.0}]})


def test_window_strata_contract():
    assert m._stratum(9.999) is None
    assert m._stratum(10) == "10_60"
    assert m._stratum(60) == "10_60"
    assert m._stratum(60.001) == "60_360"
    assert m._stratum(360.001) == "360_720"
    assert m._stratum(720.001) == "GT720"


def test_full_parent_repair_requires_complete_alignment():
    full = {
        "four_hour_formally_repaired": True,
        "setup_ready": True,
        "entry_ready": True,
        "execution_ready": True,
        "timeframes": {"12h": {"available": True, "adverse": True}},
    }
    assert m._full_parent_repair(full) is True
    incomplete = dict(full, setup_ready=False)
    assert m._full_parent_repair(incomplete) is False


def _synthetic_frame(start, periods, freq_minutes):
    import math
    import pandas as pd
    rows = []
    start_ts = pd.Timestamp(start, tz="UTC")
    for i in range(periods):
        open_time = start_ts + pd.Timedelta(freq_minutes * i, unit="m")
        close_time = open_time + pd.Timedelta(freq_minutes, unit="m") - pd.Timedelta(1, unit="ms")
        close = 100.0 + math.sin(i / 5.0) * 4.0 + i * 0.03
        rows.append({
            "open_time": open_time,
            "close_time": close_time,
            "open": close - 0.1,
            "high": close + 0.4,
            "low": close - 0.4,
            "close": close,
            "volume": 1000.0 + i,
        })
    return pd.DataFrame(rows)


def test_cached_mtf_stack_matches_original_v4_stack():
    from research import spot_v4_timing_advisor_v4 as v4

    frames = {
        "12h": _synthetic_frame("2026-01-01", 80, 720),
        "4h": _synthetic_frame("2026-01-01", 120, 240),
        "1h": _synthetic_frame("2026-01-01", 180, 60),
        "15m": _synthetic_frame("2026-01-01", 260, 15),
        "5m": _synthetic_frame("2026-01-01", 400, 5),
    }
    cache = m._TrendlineStackCache(frames)
    cutoffs = [
        frames["5m"].iloc[i]["close_time"]
        for i in (210, 240, 300, 360, 399)
    ]
    for cutoff in cutoffs:
        assert cache.stack(cutoff) == v4._mtf_stack(frames, cutoff)


def test_cached_canonical_snapshot_matches_original_snapshot():
    from types import SimpleNamespace
    from research import spot_v4_timing_advisor_v3 as v3

    frames = {
        "1d": _synthetic_frame("2026-01-01", 90, 1440),
        "12h": _synthetic_frame("2026-01-01", 120, 720),
        "4h": _synthetic_frame("2026-01-01", 160, 240),
        "1h": _synthetic_frame("2026-01-01", 220, 60),
        "15m": _synthetic_frame("2026-01-01", 320, 15),
        "5m": _synthetic_frame("2026-01-01", 500, 5),
    }
    item = SimpleNamespace(
        symbol="TESTUSDT",
        strategy="CONTINUATION_V4",
        lane="FAST",
    )
    cache = m._CanonicalSnapshotCache(frames)
    for i in (250, 300, 350, 400, 450, 499):
        cutoff = frames["5m"].iloc[i]["close_time"]
        assert cache.snapshot(item, cutoff) == v3._snapshot(item, frames, cutoff)


def test_row_checkpoint_roundtrip_and_provenance_guard(tmp_path):
    row = {
        "symbol": "TESTUSDT",
        "stable_plan_found": False,
        "first_full_parent_repair_state_at": None,
    }
    meta = {
        "frame_sha256": {
            "5m": "a",
            "15m": "b",
            "1h": "c",
            "4h": "d",
            "1d": "e",
            "12h": "f",
        }
    }

    m._save_row_checkpoint(tmp_path, "TESTUSDT", row, meta)
    loaded, status = m._load_row_checkpoint(
        tmp_path, "TESTUSDT", meta
    )
    assert status == "HIT"
    assert loaded == row

    changed = {
        "frame_sha256": {
            **meta["frame_sha256"],
            "5m": "DIFFERENT",
        }
    }
    loaded, status = m._load_row_checkpoint(
        tmp_path, "TESTUSDT", changed
    )
    assert loaded is None
    assert status == "FRAME_SHA_MISMATCH"


def test_row_checkpoint_rejects_tampered_row(tmp_path):
    import json

    row = {
        "symbol": "TESTUSDT",
        "stable_plan_found": True,
        "first_full_parent_repair_state_at": None,
    }
    meta = {"frame_sha256": {"5m": "abc"}}
    path = m._save_row_checkpoint(
        tmp_path, "TESTUSDT", row, meta
    )

    payload = json.loads(path.read_text())
    payload["row"]["stable_plan_found"] = False
    path.write_text(json.dumps(payload))

    loaded, status = m._load_row_checkpoint(
        tmp_path, "TESTUSDT", meta
    )
    assert loaded is None
    assert status == "ROW_SHA_MISMATCH"


def test_row_checkpoint_rejects_outcome_metric_even_with_valid_hash(tmp_path):
    import json

    row = {
        "symbol": "TESTUSDT",
        "stable_plan_found": False,
        "MFE_24h": 9.0,
    }
    meta = {"frame_sha256": {"5m": "abc"}}
    payload = {
        "schema_version": "1.0.0",
        "audit_definition_sha": m.AUDIT_DEFINITION_SHA,
        "checkpoint_semantics_version": m.CHECKPOINT_SEMANTICS_VERSION,
        "symbol": "TESTUSDT",
        "frame_sha256": m._checkpoint_frame_sha(meta),
        "row_sha256": m.base._json_hash(row),
        "row": row,
    }
    path = m._checkpoint_path(tmp_path, "TESTUSDT")
    path.write_text(json.dumps(payload))

    loaded, status = m._load_row_checkpoint(
        tmp_path, "TESTUSDT", meta
    )
    assert loaded is None
    assert status == "OUTCOME_BLIND_GUARD_FAIL"


def test_outcome_blind_guard_allows_policy_metadata_values():
    m._assert_outcome_blind({
        "forbidden_outcome_metrics": ["MFE_24h", "SL_first"],
        "note": "MFE_24h is forbidden",
        "rows": [{"symbol": "TESTUSDT"}],
    })
