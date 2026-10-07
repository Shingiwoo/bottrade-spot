from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
import hashlib
import json

import pytest

from screener_v33.spot_v4.capital_rotation_v1 import DailySeries
from screener_v33.spot_v4.global_taxonomy_v2_t8 import freeze_t6_primary_taxonomy
from screener_v33.spot_v4.global_taxonomy_v2_t9 import (
    run_t9_negative_controls,
    validate_t8_gate,
)

DAY_MS = 24 * 60 * 60 * 1000


def _series(start: datetime, days: int, start_close: float, step: float) -> DailySeries:
    rows = []
    for idx in range(days):
        open_at = start + timedelta(days=idx)
        open_ms = int(open_at.timestamp() * 1000)
        rows.append({
            "open_time_ms": open_ms,
            "close_time_ms": open_ms + DAY_MS - 1,
            "close": start_close + idx * step,
        })
    return DailySeries(rows)


def _t6():
    primary = {
        "model": "TEST_PRIMARY",
        "schema_version": "1",
        "taxonomy_version": "GLOBAL_V2_TEST",
        "taxonomy_mode": "CANONICAL_PRIMARY_ONLY",
        "status": "T6_SOURCE_VALIDATED_PREVIEW",
        "source_document": "TEST",
        "source_policy": "PRIMARY_ONLY_BREADTH_SECONDARY_CONTEXT_ONLY",
        "exhaustive": False,
        "coverage_complete": True,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "membership_policy": "PRIMARY_ONLY",
        "secondary_membership_effect": "CONTEXT_ONLY_NO_BREADTH_DENOMINATOR",
        "excluded_symbols": ["XXXUSDT"],
        "active_anchor_only_symbols": [],
        "external_anchor_symbols": ["BTCUSDT"],
        "sectors": {
            "DEFI": {"label": "DeFi", "symbols": ["AAAUSDT", "DDDUSDT"]},
            "PAYMENTS": {"label": "Payments", "symbols": ["BBBUSDT"]},
            "GAMING_METAVERSE": {"label": "Gaming", "symbols": ["CCCUSDT"]},
        },
    }
    raw = json.dumps(primary, sort_keys=True, separators=(",", ":")).encode()
    return {
        "model": "SPOT_V4_GLOBAL_TAXONOMY_V2_T6_BREADTH",
        "schema_version": "1.0.0",
        "taxonomy_version": "GLOBAL_V2_TEST",
        "snapshot_at": "2026-10-05T23:59:59.999000Z",
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "runtime_mutation": False,
        "taxonomy_exhaustive": False,
        "breadth_policy": "PRIMARY_ONLY",
        "secondary_membership_effect": "CONTEXT_ONLY",
        "leader_density_denominator_policy": "PRIMARY_ONLY",
        "audits": {
            "primary_double_count_count": 0,
            "excluded_overlap_primary": [],
            "active_anchor_overlap_primary": [],
            "external_anchor_overlap_primary": [],
            "secondary_used_in_breadth_denominator": False,
            "other_bucket_present": False,
        },
        "secondary_context": {"STAKING_RESTAKING": ["AAAUSDT", "BBBUSD"]},
        "primary_breadth_taxonomy": primary,
        "primary_breadth_taxonomy_sha256": hashlib.sha256(raw).hexdigest(),
    }


def _t8_gate(t6):
    frozen = freeze_t6_primary_taxonomy(t6)
    return {
        "t8_status": "PASS",
        "history_manifest_audit_pass": True,
        "taxonomy_frozen_single_version": True,
        "historical_market_no_lookahead_all": True,
        "future_outcome_read_any": False,
        "historical_unclassified_max": 0,
        "taxonomy_exhaustive": False,
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "taxonomy_hashes": [frozen["taxonomy_sha256"]],
        "sector_replay_sha256": "T8-TEST-REPLAY",
    }


def _series_map():
    start = datetime(2025, 9, 1, tzinfo=UTC)
    return {
        "BTCUSDT": _series(start, 300, 1000, 1.0),
        "AAAUSDT": _series(start, 300, 10, 0.10),
        "BBBUSDT": _series(start, 300, 20, 0.15),
        "CCCUSDT": _series(start, 300, 30, 0.20),
        "XXXUSDT": _series(start, 300, 5, 0.05),
        "DDDUSDT": _series(datetime(2026, 3, 1, tzinfo=UTC), 120, 15, 0.30),
    }


def test_t8_gate_rejects_premature_or_noncausal_input():
    good = _t8_gate(_t6())
    validate_t8_gate(good)

    bad = dict(good)
    bad["historical_market_no_lookahead_all"] = False
    with pytest.raises(ValueError, match="T8_NO_LOOKAHEAD_NOT_PASS"):
        validate_t8_gate(bad)

    bad = dict(good)
    bad["taxonomy_exhaustive"] = True
    with pytest.raises(ValueError, match="T8_PREMATURE_EXHAUSTIVE_TRUE"):
        validate_t8_gate(bad)


def test_realistic_negative_controls_all_pass():
    t6 = _t6()
    out = run_t9_negative_controls(
        evaluation_day=date(2026, 5, 1),
        prelisting_day=date(2026, 2, 1),
        series_by_symbol=_series_map(),
        t6=t6,
        t8_gate=_t8_gate(t6),
    )
    assert out["t9_status"] == "PASS"
    assert out["negative_control_count"] == 5
    assert out["negative_control_pass_count"] == 5
    assert out["negative_controls_all_pass"] is True
    assert out["taxonomy_exhaustive"] is False
    assert out["decision_authority"] == "NONE"
    assert out["execution_effect"] == "NONE"

    controls = out["controls"]
    assert controls["secondary_context_no_breadth_effect"]["pass"] is True
    assert controls["duplicate_primary_rejected"]["pass"] is True
    assert controls["excluded_primary_rejected"]["pass"] is True
    assert controls["cross_sector_relabel_detected"]["pass"] is True
    assert controls["prelisting_relabel_no_historical_effect"]["pass"] is True


def test_t9_rejects_t8_taxonomy_hash_mismatch():
    t6 = _t6()
    gate = _t8_gate(t6)
    gate["taxonomy_hashes"] = ["wrong"]
    with pytest.raises(ValueError, match="T8_T9_TAXONOMY_HASH_MISMATCH"):
        run_t9_negative_controls(
            evaluation_day=date(2026, 5, 1),
            prelisting_day=date(2026, 2, 1),
            series_by_symbol=_series_map(),
            t6=t6,
            t8_gate=gate,
        )
