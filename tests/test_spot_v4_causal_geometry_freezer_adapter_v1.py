from __future__ import annotations

from datetime import UTC, datetime, timedelta
import json
from pathlib import Path

import pandas as pd

from screener_v33.spot_v4.causal_geometry_freezer import (
    contains_forbidden_outcome_fields, freeze_cell_geometry, freeze_detection_geometry,
)
from scripts.spot_v4_causal_geometry_freezer_adapter_v1 import run


def _iso(value: datetime) -> str:
    return value.astimezone(UTC).isoformat().replace("+00:00", "Z")


def _early(detection_id: str, detected_at: datetime, *, symbol: str = "TESTUSDT") -> dict:
    return {
        "detection_id": detection_id,
        "symbol": symbol,
        "checkpoint_at": _iso(detected_at - timedelta(minutes=30)),
        "checkpoint_price": 100.0,
        "detection_executable_fill_at": _iso(detected_at),
        "detection_executable_fill_price": 101.0,
        "detection_fill_move_from_checkpoint_pct": 1.0,
        "first_discovered_at": _iso(detected_at - timedelta(seconds=30)),
        "observer_detection_age_min": 0.5,
        "observer_market_price": 101.0,
        "observer_registered_at": _iso(detected_at + timedelta(seconds=20)),
        "features_at_detection": {
            "closed_bar_cutoff_at": _iso(detected_at - timedelta(seconds=1)),
            "complete": True,
            "cp_dist_ema13_5m_pct": 0.25,
            "cp_vs_prev1h_high_pct": 0.5,
            "cp_vs_prev4h_high_pct": 0.5,
            "ema13_hold_15m_closed": 10,
            "ema13_hold_5m_closed": 10,
            "higher_low_5m_proxy": True,
            "latest_closed_5m_above_ema13": True,
        },
    }


def _macro(detection_id: str) -> dict:
    return {
        "detection_id": detection_id,
        "macro_regime": "BTC_NEUTRAL_USDTD_FALLING",
        "relative_strength": {
            "coin_ret_15m_pct": 1.0, "coin_ret_1h_pct": 4.0, "coin_ret_4h_pct": 8.0,
            "coin_vs_btc_15m_pct_points": 2.0, "coin_vs_btc_1h_pct_points": 4.0,
            "coin_vs_btc_4h_pct_points": 5.0,
        },
        "btc": {"btc_stress_state": "NEUTRAL"},
        "usdt_d": {"usdt_d_delta_1h_pct_points": -0.2, "usdt_d_delta_4h_pct_points": -0.4},
    }


def _frames(cutoff: datetime) -> dict[str, pd.DataFrame]:
    def frame(minutes: int) -> pd.DataFrame:
        close_time = pd.Timestamp(cutoff - timedelta(minutes=minutes))
        return pd.DataFrame([{
            "open_time": close_time - pd.Timedelta(int(minutes), unit="min"), "close_time": close_time,
            "open": 99.0, "high": 102.0, "low": 96.0, "close": 100.0,
            "volume": 1000.0, "quote_volume": 100000.0,
        }])
    return {"5m": frame(5), "15m": frame(15), "1h": frame(60), "4h": frame(240), "1d": frame(1440)}


def _snr_stub(frames, *, entry_reference):
    return {
        "available": True,
        "entry_reference": entry_reference,
        "nearest_support": {
            "direction": "SUPPORT", "bottom": 95.5, "top": 96.5, "base_price": 96.0,
            "timeframe": "15m", "strength_score": 20.0, "state": "ACTIVE", "maturity_pass": True,
        },
        "nearest_resistance": None,
        "nearest_resistance_room_pct": None,
        "room_gate_pass": True,
        "support_maturity_gate_pass": True,
        "structural_invalid": 95.0,
        "by_timeframe": {"15m": {"atr": 1.0, "zones": []}, "1h": {"atr": 1.5, "zones": []}, "4h": {"atr": 2.0, "zones": []}},
    }


def _trade_stub(entry, base, df_1h, df_4h, df_1d, *, df_15m=None, breakout_level=None, mode, support_resistance=None):
    return {
        "entry_reference": entry,
        "invalid_below": 95.0,
        "invalid_source": "SNR_ZONE_15M+POINT_IN_TIME_ZONE+NOISE_FLOOR",
        "targets": [
            {"price": entry * 1.05, "source": "REQUIRED_4PCT_OR_2R"},
            {"price": entry * 1.10, "source": "STRUCTURAL_EXTENSION_3R"},
            {"price": entry * 1.15, "source": "STRUCTURAL_EXTENSION_4R"},
        ],
        "complete": True,
        "plan_blocker": None,
    }


def test_ready_geometry_is_immutable_and_outcome_free() -> None:
    detected = datetime(2026, 9, 3, 10, 0, tzinfo=UTC)
    geometry = freeze_cell_geometry(
        early_registration=_early("DET-A", detected), macro_registration=_macro("DET-A"),
        matrix_cell="FAST_BREAKOUT", frames=_frames(detected), frozen_at=detected + timedelta(minutes=2),
        support_resistance_fn=_snr_stub, trade_reference_fn=_trade_stub,
    )
    assert geometry["status"] == "READY_FOR_PLANNER"
    assert geometry["geometry_owner_mode"] == "BREAKOUT"
    assert geometry["immutable_snapshot"] is True
    assert geometry["selection_uses_outcome"] is False
    assert geometry["execution_invalid"] == 95.0
    assert len(geometry["targets"]) == 3
    assert geometry["snapshot_sha256"]
    assert contains_forbidden_outcome_fields(geometry) == []


def test_future_frame_is_blocked() -> None:
    detected = datetime(2026, 9, 3, 10, 0, tzinfo=UTC)
    frames = _frames(detected)
    frames["15m"].loc[0, "close_time"] = pd.Timestamp(detected + timedelta(minutes=1))
    geometry = freeze_cell_geometry(
        early_registration=_early("DET-B", detected), macro_registration=_macro("DET-B"),
        matrix_cell="FAST_BREAKOUT", frames=frames, frozen_at=detected + timedelta(minutes=2),
        support_resistance_fn=_snr_stub, trade_reference_fn=_trade_stub,
    )
    assert geometry["status"] == "EVIDENCE_MISSING"
    assert "LOOKAHEAD_BLOCKED:15m" in geometry["evidence_missing"]


def test_fast_momentum_uses_existing_initial_impulse_geometry_owner() -> None:
    detected = datetime(2026, 9, 3, 10, 0, tzinfo=UTC)
    modes: list[str] = []
    def trade(*args, **kwargs):
        modes.append(kwargs["mode"])
        return _trade_stub(*args, **kwargs)
    geometry = freeze_cell_geometry(
        early_registration=_early("DET-C", detected), macro_registration=_macro("DET-C"),
        matrix_cell="FAST_MOMENTUM", frames=_frames(detected), frozen_at=detected + timedelta(minutes=2),
        support_resistance_fn=_snr_stub, trade_reference_fn=trade,
    )
    assert geometry["status"] == "READY_FOR_PLANNER"
    assert modes == ["INITIAL_IMPULSE_15M"]
    assert geometry["geometry_owner_mapping_is_strategy_equivalence"] is False


def test_non_structural_fixed_percent_fallback_is_blocked() -> None:
    detected = datetime(2026, 9, 3, 10, 0, tzinfo=UTC)
    def trade(*args, **kwargs):
        value = _trade_stub(*args, **kwargs)
        value["invalid_source"] = "FIXED_PERCENT_FALLBACK+ATR_FLOOR"
        return value
    geometry = freeze_cell_geometry(
        early_registration=_early("DET-D", detected), macro_registration=_macro("DET-D"),
        matrix_cell="FAST_BREAKOUT", frames=_frames(detected), frozen_at=detected + timedelta(minutes=2),
        support_resistance_fn=_snr_stub, trade_reference_fn=trade,
    )
    assert geometry["status"] == "EVIDENCE_MISSING"
    assert "NON_STRUCTURAL_INVALIDATION_FALLBACK_BLOCKED" in geometry["evidence_missing"]


def test_detection_snapshot_is_cell_specific() -> None:
    detected = datetime(2026, 9, 3, 10, 0, tzinfo=UTC)
    snapshot = freeze_detection_geometry(
        early_registration=_early("DET-E", detected), macro_registration=_macro("DET-E"),
        matched_cells=["FAST_BREAKOUT", "FAST_MOMENTUM"], frames=_frames(detected),
        frozen_at=detected + timedelta(minutes=2), support_resistance_fn=_snr_stub, trade_reference_fn=_trade_stub,
    )
    assert set(snapshot["by_matrix_cell"]) == {"FAST_BREAKOUT", "FAST_MOMENTUM"}
    assert snapshot["immutable_snapshot"] is True
    assert snapshot["snapshot_sha256"]
    assert contains_forbidden_outcome_fields(snapshot) == []


def _write(path: Path, value: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value), encoding="utf-8")


def test_runner_activation_watermark_never_backfills(tmp_path: Path) -> None:
    early_root = tmp_path / "early"
    macro_root = tmp_path / "macro"
    output_root = tmp_path / "geometry"
    t0 = datetime(2026, 9, 3, 10, 0, tzinfo=UTC)
    _write(early_root / "registrations" / "DET-OLD.json", _early("DET-OLD", t0 - timedelta(minutes=1)))
    _write(macro_root / "registrations" / "DET-OLD.json", _macro("DET-OLD"))
    first = run(early_root=early_root, macro_root=macro_root, output_root=output_root, observed_at=t0)
    assert first["status"] == "ACTIVATED_NO_BACKFILL"
    assert not (output_root / "snapshots").exists()

    new = _early("DET-NO-MATCH", t0 + timedelta(minutes=1))
    new["features_at_detection"]["latest_closed_5m_above_ema13"] = False
    new["features_at_detection"]["ema13_hold_5m_closed"] = 0
    new["features_at_detection"]["ema13_hold_15m_closed"] = 0
    _write(early_root / "registrations" / "DET-NO-MATCH.json", new)
    second = run(early_root=early_root, macro_root=macro_root, output_root=output_root, observed_at=t0 + timedelta(minutes=2))
    assert second["counts"]["source_after_watermark"] == 1
    assert second["counts"]["frozen_snapshot_count"] == 0
    assert not (output_root / "snapshots").exists()


def test_planner_accepts_only_ready_immutable_cell_geometry() -> None:
    from scripts.spot_v4_entry_planner_persistent_episode_shadow_v1 import _cell_geometry

    ready = {
        "immutable_snapshot": True,
        "observed_at": "2026-09-03T10:02:00Z",
        "by_matrix_cell": {
            "FAST_BREAKOUT": {
                "status": "READY_FOR_PLANNER",
                "execution_invalid": 95.0,
                "targets": [{"price": 110.0}],
            },
            "FAST_MOMENTUM": {
                "status": "EVIDENCE_MISSING",
                "execution_invalid": 95.0,
                "targets": [{"price": 110.0}],
            },
        },
    }
    accepted = _cell_geometry(ready, "FAST_BREAKOUT")
    assert accepted["execution_invalid"] == 95.0
    assert accepted["immutable_snapshot"] is True
    assert accepted["observed_at"] == "2026-09-03T10:02:00Z"
    assert _cell_geometry(ready, "FAST_MOMENTUM") == {}
    assert _cell_geometry({**ready, "immutable_snapshot": False}, "FAST_BREAKOUT") == {}
