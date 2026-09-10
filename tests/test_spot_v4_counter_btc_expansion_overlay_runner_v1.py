from datetime import UTC, datetime, timedelta
import json
from pathlib import Path

import pytest

from scripts.spot_v4_counter_btc_expansion_overlay_v1 import run


def write(path: Path, payload: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload), encoding="utf-8")


def early(did: str, at: datetime, *, symbol: str = "TESTUSDT", eligible: bool = True) -> dict:
    return {
        "detection_id": did,
        "symbol": symbol,
        "detection_executable_fill_at": at.isoformat(),
        "detection_fill_move_from_checkpoint_pct": 0.8,
        "features_at_detection": {"cp_vs_prev1h_high_pct": -1.2},
        "lanes": {"FILTERED_EARLY_ENTRY": {"eligible": eligible}},
    }


def macro(did: str, at: datetime) -> dict:
    cutoff = (at - timedelta(minutes=1)).isoformat()
    return {
        "detection_id": did,
        "context_complete": True,
        "btc": {
            "btc_context_complete": True,
            "btc_closed_bar_cutoff_at": cutoff,
            "btc_ret_15m_pct": -0.2,
            "btc_ret_1h_pct": -0.2,
            "btc_stress_state": "NEUTRAL",
        },
        "relative_strength": {
            "relative_strength_complete": True,
            "coin_closed_bar_cutoff_at": cutoff,
            "coin_ret_1h_pct": 1.0,
            "coin_vs_btc_15m_pct_points": 0.8,
            "coin_vs_btc_1h_pct_points": 1.0,
            "coin_vs_btc_4h_pct_points": 1.5,
        },
        "usdt_d": {
            "usdt_d_sample_at": cutoff,
            "usdt_d_delta_1h_pct_points": -0.01,
        },
    }


def rise(did: str) -> dict:
    return {
        "detection_id": did,
        "model": "SPOT_V4_RISE_PROFILE_SHADOW_V3",
        "schema_version": "3.0.0",
        "decision_profile": {
            "primary_profile": "PULLBACK_EXPANSION",
            "profile_subtype": "V2_PRESERVED",
            "entry_model": "PENDING_PULLBACK_OR_RECLAIM",
            "matched_strategy_cells": ["FAST_PULLBACK"],
            "selection_uses_outcome": False,
        },
    }


def roots(tmp_path: Path):
    return (
        tmp_path / "early",
        tmp_path / "macro",
        tmp_path / "rise",
        tmp_path / "out",
    )


def test_activation_watermark_prevents_historical_backfill(tmp_path):
    er, mr, rr, out = roots(tmp_path)
    cutover = datetime(2026, 9, 10, 5, 0, tzinfo=UTC)
    old = cutover - timedelta(minutes=1)
    write(er / "registrations" / "OLD.json", early("OLD", old))
    write(mr / "registrations" / "OLD.json", macro("OLD", old))
    write(rr / "registrations" / "OLD.json", rise("OLD"))

    summary = run(early_root=er, macro_root=mr, rise_root=rr, output_root=out, source_sha="a" * 40, observed_at=cutover)

    assert summary["counts"]["pre_cutover_skipped"] == 1
    assert not (out / "registrations" / "OLD.json").exists()
    manifest = json.loads((out / "activation_manifest.json").read_text())
    assert manifest["historical_backfill"] is False
    assert manifest["source_sha"] == "a" * 40


def test_post_cutover_registration_is_outcome_free_and_preserves_owners(tmp_path):
    er, mr, rr, out = roots(tmp_path)
    cutover = datetime(2026, 9, 10, 5, 0, tzinfo=UTC)
    run(early_root=er, macro_root=mr, rise_root=rr, output_root=out, source_sha="b" * 40, observed_at=cutover)
    at = cutover + timedelta(minutes=1)
    did = "NEW"
    write(er / "registrations" / f"{did}.json", early(did, at))
    write(mr / "registrations" / f"{did}.json", macro(did, at))
    write(rr / "registrations" / f"{did}.json", rise(did))

    run(early_root=er, macro_root=mr, rise_root=rr, output_root=out, source_sha="b" * 40, observed_at=at + timedelta(minutes=1))
    frozen = json.loads((out / "registrations" / f"{did}.json").read_text())

    assert frozen["signal_plane"] == "RESEARCH"
    assert frozen["execution_mode_eligibility"] == ["SIMULATE"]
    assert frozen["canonical_execution_eligible"] is False
    assert frozen["source_rise_profile"]["primary_profile"] == "PULLBACK_EXPANSION"
    assert frozen["source_strategy_matrix"]["matched_strategy_cells"] == ["FAST_PULLBACK"]
    assert frozen["overlay_decision"]["counter_btc_subtype"] == "ACTIVE_COUNTER_BTC_LEADER"
    assert frozen["primary_profile_mutation"] is False
    assert frozen["strategy_mutation"] is False
    text = json.dumps(frozen).lower()
    for forbidden in ("mfe_pct", "mae_pct", "terminal_reason", "highest_tp_hit", "forward_max_pct"):
        assert forbidden not in text


def test_registration_is_immutable_after_freeze(tmp_path):
    er, mr, rr, out = roots(tmp_path)
    cutover = datetime(2026, 9, 10, 5, 0, tzinfo=UTC)
    run(early_root=er, macro_root=mr, rise_root=rr, output_root=out, source_sha="c" * 40, observed_at=cutover)
    at = cutover + timedelta(minutes=1)
    did = "IMM"
    write(er / "registrations" / f"{did}.json", early(did, at))
    write(mr / "registrations" / f"{did}.json", macro(did, at))
    write(rr / "registrations" / f"{did}.json", rise(did))
    run(early_root=er, macro_root=mr, rise_root=rr, output_root=out, source_sha="c" * 40, observed_at=at + timedelta(minutes=1))
    path = out / "registrations" / f"{did}.json"
    first = path.read_bytes()

    changed = early(did, at)
    changed["detection_fill_move_from_checkpoint_pct"] = 9.0
    write(er / "registrations" / f"{did}.json", changed)
    run(early_root=er, macro_root=mr, rise_root=rr, output_root=out, source_sha="c" * 40, observed_at=at + timedelta(minutes=2))
    assert path.read_bytes() == first


def test_noncausal_macro_waits_and_is_not_frozen(tmp_path):
    er, mr, rr, out = roots(tmp_path)
    cutover = datetime(2026, 9, 10, 5, 0, tzinfo=UTC)
    run(early_root=er, macro_root=mr, rise_root=rr, output_root=out, source_sha="d" * 40, observed_at=cutover)
    at = cutover + timedelta(minutes=1)
    did = "LOOKAHEAD"
    e = early(did, at)
    m = macro(did, at)
    m["btc"]["btc_closed_bar_cutoff_at"] = (at + timedelta(minutes=1)).isoformat()
    write(er / "registrations" / f"{did}.json", e)
    write(mr / "registrations" / f"{did}.json", m)
    write(rr / "registrations" / f"{did}.json", rise(did))

    summary = run(early_root=er, macro_root=mr, rise_root=rr, output_root=out, source_sha="d" * 40, observed_at=at + timedelta(minutes=2))
    assert summary["counts"]["context_pending"] == 1
    assert not (out / "registrations" / f"{did}.json").exists()


def test_source_sha_drift_fails_closed(tmp_path):
    er, mr, rr, out = roots(tmp_path)
    now = datetime(2026, 9, 10, 5, 0, tzinfo=UTC)
    run(early_root=er, macro_root=mr, rise_root=rr, output_root=out, source_sha="e" * 40, observed_at=now)
    with pytest.raises(RuntimeError, match="SOURCE_SHA_DRIFT"):
        run(early_root=er, macro_root=mr, rise_root=rr, output_root=out, source_sha="f" * 40, observed_at=now)
