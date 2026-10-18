from __future__ import annotations

import pandas as pd
import pytest

from research.bs_tv_snr_tl20_comparator_s5 import (
    SAFETY, compare_snr_tl20,
)

GEN = "s5-synthetic-generation"
T0 = pd.Timestamp("2026-10-12T00:00:00Z")


def _bars(closes: list[float], mins=15):
    rows = []
    for i, c in enumerate(closes):
        t = T0 + pd.Timedelta(f'{i*mins}min')
        rows.append({
            "open_time": t, "close_time": t + pd.Timedelta(f'{mins}min') - pd.Timedelta('1ms'),
            "open": c, "high": c + 0.1, "low": c - 0.1,
             "close": c, "is_closed": True, "generation_id": GEN,
            "source_version": "S5_SYNTHETIC_CLOSED_OHLC",
        })
    return pd.DataFrame(rows)


def _pattern(anchors: list[tuple[int, float]]) -> pd.DataFrame:
    values = []
    for (a, v), (b, w) in zip(anchors, anchors[1:]):
        length = b - a
        values += [v + (w-v)*j/length for j in range(length)]
    values.append(anchors[-1][1])
    return _bars(values)


def _series():
    return _pattern([
        (0, 10), (30, 20), (60, 5), (90, 18), (120, 8),
        (150, 16), (180, 10), (210, 14), (240, 12), (270, 15)
    ])


def _invoke(df: pd.DataFrame, **kw):
    return compare_snr_tl20(
        df, decision_cutoff=df.iloc[-1]["close_time"],
        generation_id=GEN, tick_size="0.01", **kw,
    )


def test_right_twentieth_closed_bar_needed_for_raw_pivot():
    df = _series()
    before = compare_snr_tl20(
        df, decision_cutoff=df.iloc[49]["close_time"],
        generation_id=GEN, tick_size="0.01",
    )
    after = compare_snr_tl20(
        df, decision_cutoff=df.iloc[50]["close_time"],
        generation_id=GEN, tick_size="0.01",
    )
    assert not any(x["origin_index"] == 30 for x in before["swing_hilo20"]["raw_pivots"])
    assert any(x["origin_index"] == 30 and x["confirmed_index"] == 50
               for x in after["swing_hilo20"]["raw_pivots"])
    pivot = next(x for x in after["swing_hilo20"]["raw_pivots"]
                 if x["origin_index"] == 30)
    assert pivot["available_at"] == df.iloc[50]["close_time"].isoformat()
    assert pivot["pivot_time"] != pivot["available_at"]


def test_three_script_labels_most_recent_not_nearest():
    result = _invoke(_series())
    levels = result["levels"]
    assert levels["R1"]["raw_price"] == pytest.approx(14.1)
    assert levels["R2"]["raw_price"] == pytest.approx(16.1)
    assert levels["R3"]["raw_price"] == pytest.approx(18.1)
    assert levels["S1"]["raw_price"] == pytest.approx(11.9)
    assert levels["S2"]["raw_price"] == pytest.approx(9.9)
    assert levels["R1"]["label_as_script"] == "R1"
    assert result["swing_hilo20"]["levels_most_recent_first_not_nearest"] is True
    assert all(x["active_role"] == "REFERENCE_ONLY_ROLE_UNVERIFIED"
               for x in levels.values())


def test_unsupported_future_bar_does_not_leak_into_asof_report():
    df = _series()
    baseline = compare_snr_tl20(
        df.iloc[:251], decision_cutoff=df.iloc[250]["close_time"],
        generation_id=GEN, tick_size="0.01",
    )
    df.loc[260, "high"] = float("nan")
    replay = compare_snr_tl20(
        df, decision_cutoff=df.iloc[250]["close_time"],
        generation_id=GEN, tick_size="0.01",
    )
    assert replay["levels"] == baseline["levels"]
    assert replay["trendlines"] == baseline["trendlines"]


def test_current_open_candle_cannot_confirm_pivot():
    df = _series().iloc[:51].copy()
    df.loc[50, "is_closed"] = False
    result = _invoke(df)
    assert not any(x["origin_index"] == 30 for x in result["swing_hilo20"]["raw_pivots"])


def test_close_body_trendline_uses_two_declining_highs_and_rising_lows():
    result = _invoke(_series())
    upper = result["trendlines"]["upper"]
    lower = result["trendlines"]["lower"]
    assert upper is not None and lower is not None
    assert upper["anchor_2"]["price"] < upper["anchor_1"]["price"]
    assert lower["anchor_2"]["price"] > lower["anchor_1"]["price"]
    assert upper["slope_price_per_millisecond"] < 0
    assert lower["slope_price_per_millisecond"] > 0
    assert upper["available_at"] <= result["decision_cutoff"]
    assert lower["available_at"] <= result["decision_cutoff"]


def test_crossed_trendlines_not_reported_as_valid_channel():
    result = _invoke(_series())
    assert result["trendlines"]["geometry"] in {
        "CROSSED_OR_EQUAL_REFERENCE_ONLY",
        "UPPER_ABOVE_LOWER_REFERENCE_ONLY",
    }
    assert "CHANNEL_VALID" not in result["trendlines"]["geometry"]
    assert result["trendlines"]["line_authority"] == "REFERENCE_ONLY"


def test_descending_close_highs_must_not_use_raw_wick_peaks():
    frame = _series()
    frame.loc[90, "high"] += 10
    result = _invoke(frame)
    upper = result["trendlines"]["upper"]
    assert upper is not None
    assert upper["anchor_2"]["price"] == pytest.approx(14.0) or (
        upper["anchor_2"]["price"] == pytest.approx(16.0)
    )


def test_missing_latest20_confirmation_does_not_fabricate_s1():
    df = _bars([10.0] * 15)
    result = _invoke(df)
    assert result["levels"] == {}
    assert result["trendlines"]["upper"] is None
    assert result["trendlines"]["lower"] is None


def test_consecutive_high_pivots_build_intervening_synthetic_low_only_when_known():
    frame = _bars([10.] * 145)
    for index, high in ((25,20.), (70,19.), (115,18.)):
        frame.loc[index, "high"] = high
    result = _invoke(frame)
    raw_high = [p for p in result["swing_hilo20"]["raw_pivots"] if p["kind"] == "HIGH"]
    synth = [p for p in result["swing_hilo20"]["fixed_pivots"] if p["synthetic"]]
    assert len(raw_high) == 3
    assert len(synth) == 2
    assert all(s["kind"] == "LOW" for s in synth)
    assert synth[0]["available_at"] == frame.iloc[90]["close_time"].isoformat()
    assert result["levels"]["S1"]["synthetic"] is True
    assert result["levels"]["R1"]["raw_price"] == 18.0


def test_plateau_ties_flagged_ambiguous_not_claimed_tv_parity():
    frame = _bars([10.] * 100)
    frame.loc[25, "high"] = 20.0
    frame.loc[26, "high"] = 20.0
    out = _invoke(frame)
    assert any(p["reason"] == "EQUAL_PIVOT_TIE_PINE_RUNTIME_NOT_CERTIFIED"
               for p in out["swing_hilo20"]["ambiguous_plateaus"])


def test_missing_atr_zone_reported_not_invented():
    out = _invoke(_series())
    assert out["comparison"]["status"] == "BS_ATR_ZONE_UNAVAILABLE"
    assert out["comparison"]["bs_owner_preserved"] is True


def test_synthetic_bs_supplied_zones_are_read_only_compared_not_promoted():
    frame = _series()
    receipt = {
        "generation_id": GEN, "source_version": "SYNTHETIC_BS_ZONE_RECEIPT",
        "observed_at": frame.iloc[-1]["close_time"],
        "nearest_support": {"top": 12.0, "bottom": 11.7, "maturity_pass": True},
        "nearest_resistance": {"bottom": 15.9, "top": 16.2},
    }
    out = _invoke(frame, bs_atr_zone=receipt)
    assert out["comparison"]["status"] == "OBSERVATIONAL_ONLY"
    assert out["comparison"]["bs_nearest_support"] == receipt["nearest_support"]
    assert "S1_vs_BS_distance_pct" in out["comparison"]
    assert out["safety"]["canonical_snr_replacement"] is False


def test_zone_generation_mismatch_and_future_evidence_fail_closed():
    frame = _series()
    data = {"generation_id": "other", "source_version": "BS_SOURCE",
            "observed_at": frame.iloc[-1]["close_time"]}
    with pytest.raises(ValueError, match="BS_ATR_ZONE_PROVENANCE_MISMATCH"):
        _invoke(frame, bs_atr_zone=data)
    data["generation_id"] = GEN
    data["observed_at"] = frame.iloc[-1]["close_time"] + pd.Timedelta('1h')
    with pytest.raises(ValueError, match="FUTURE_BS_ATR_ZONE_EVIDENCE"):
        _invoke(frame, bs_atr_zone=data)


def test_intrabar_open_flag_discontinuous_fails_closed():
    frame = _series()
    frame.loc[30, "is_closed"] = False
    with pytest.raises(ValueError, match="INTERIOR_UNCLOSED_BAR"):
        _invoke(frame)


def test_invalid_times_or_ohlc_generation_fail_closed():
    frame = _series()
    frame.loc[50, "generation_id"] = "wrong"
    with pytest.raises(ValueError, match="CANDLE_GENERATION_MISMATCH"):
        _invoke(frame)
    frame = _series()
    frame.loc[40, "high"] = 0
    with pytest.raises(ValueError, match="INVALID_OHLC"):
        _invoke(frame)
    with pytest.raises(ValueError, match="UTC_AWARE_TIME_REQUIRED"):
        compare_snr_tl20(frame, decision_cutoff="2026-10-16 00:00:00",
                         generation_id=GEN, tick_size="0.01")


def test_parameter_contract_no_silent_10_period_or_invalid_tick():
    frame = _series()
    with pytest.raises(ValueError, match="S5_ONLY_PINE_DEFAULT_PERIOD_20"):
        _invoke(frame, period=10)
    with pytest.raises(ValueError, match="TICK_SIZE_REQUIRED"):
        compare_snr_tl20(frame, decision_cutoff=frame.iloc[-1]["close_time"],
                         generation_id=GEN, tick_size="foo")


def test_reference_safety_never_writes_ready_or_executes():
    for k in ("ready_mutation", "paper_mutation", "telegram_mutation",
              "be_mutation", "live_order_change", "canonical_snr_replacement"):
        assert SAFETY[k] is False
    assert _invoke(_series())["authority"] == "RESEARCH_ONLY"




def test_close_body_source_break_upper_never_backdated():
    frame = _pattern([
        (0, 10), (30, 20), (60, 6), (90, 18), (120, 10),
        (150, 16), (180, 11), (210, 23), (250, 24)
    ])
    full = _invoke(frame)
    events = [e for e in full["trendlines"]["all_break_events"]
              if e["event"] == "BREAK_UPPER"]
    assert events
    br = events[0]
    assert br["bar_index"] == 190
    assert br["available_at"] == frame.iloc[190]["close_time"].isoformat()
    before = compare_snr_tl20(
        frame, decision_cutoff=frame.iloc[189]["close_time"],
        generation_id=GEN, tick_size="0.01",
    )
    assert not any(e["event"] == "BREAK_UPPER"
                   for e in before["trendlines"]["all_break_events"])


def test_break_lower_from_close_only_after_parent_line_available():
    frame = _pattern([
        (0, 10), (30, 20), (60, 6), (90, 18), (120, 10),
        (150, 16), (180, 11), (210, 23), (250, 24)
    ])
    out = _invoke(frame)
    events = [e for e in out["trendlines"]["all_break_events"]
              if e["event"] == "BREAK_LOWER"]
    assert events
    assert events[0]["bar_index"] == 168
    assert events[0]["available_at"] == frame.iloc[168]["close_time"].isoformat()


def test_missing_source_version_or_external_source_is_not_invented():
    frame = _series()
    with pytest.raises(ValueError, match="CLOSED_OHLCV_WITH_EXPLICIT_TIMES"):
        _invoke(frame.drop(columns=["source_version"]))
    out = _invoke(frame)
    assert out["input_source_versions"] == ["S5_SYNTHETIC_CLOSED_OHLC"]


def test_role_is_relative_and_not_script_label_authority():
    out = _invoke(_series())
    for label, item in out["levels"].items():
        assert label in {"S1","S2","S3","R1","R2","R3"}
        assert item["active_role"] == "REFERENCE_ONLY_ROLE_UNVERIFIED"
        if item["raw_price"] < out["last_close"]:
            assert item["price_relation"] == "BELOW_LAST_CLOSE"


def test_multiple_source_versions_are_visible_not_collapsed():
    frame = _series()
    frame.loc[90, "source_version"] = "DIFFERENT_TEST_SOURCE"
    result = _invoke(frame)
    assert len(result["input_source_versions"]) == 2
