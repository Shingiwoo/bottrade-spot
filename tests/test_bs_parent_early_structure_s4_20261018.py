from __future__ import annotations

from datetime import timedelta
import pandas as pd
import pytest

from research.bs_parent_early_structure_state_v1 import scan_early_structure, SAFETY

START = pd.Timestamp("2026-10-16T00:00:00Z")
GEN = "g-s4-immutable"


def _base(bullish=True):
    return {
        "kind": "LOW" if bullish else "HIGH",
        "price": 9.0 if bullish else 11.0,
        "thesis_invalidation": 8.5 if bullish else 11.5,
        "source_tf": "1h",
        "pivot_time": "2026-10-15T18:00:00Z",
        "available_at": "2026-10-15T23:59:59.999Z",
        "generation_id": GEN, "source_version": "PARENT_TEST_CONFIRMED_5X5",
        "right_bars": 5,
    }


def _bars(series, minutes):
    out = []
    for i, (h, l, c) in enumerate(series):
        t = START + timedelta(minutes=i * minutes)
        assert l <= c <= h
        out.append({
            "open_time": t, "close_time": t + timedelta(minutes=minutes) - timedelta(milliseconds=1),
            "open": c, "high": h, "low": l, "close": c,
            "volume": 1., "is_closed": True, "source_version": "S4_SYNTHETIC_CLOSED",
        "generation_id": GEN,
        })
    return pd.DataFrame(out)


def _frames(bullish=True):
    bar15 = [
        (10., 9.3, 9.8),
        (10.5, 9.7, 10.2),
        (10.4, 9.9, 10.0),
        (10.0, 9.6, 9.85),
        (10.05, 9.7, 9.95),
        (10.15, 9.8, 10.1),
        (10.2, 9.85, 10.0),
    ]
    micro = [(10.0, 9.75, 9.9) for _ in range(21)]
    if not bullish:
        # Mirror around price=10; candle high and low invert.
        bar15 = [(20-l, 20-h, 20-c) for h, l, c in bar15]
        micro = [(20-l, 20-h, 20-c) for h, l, c in micro]
    return _bars(bar15, 15), _bars(micro, 5)


def _receipt(frame5, index=12, event="RECLAIM", bullish=True, **changes):
    at = frame5.iloc[index]["close_time"]
    row = {
        "source_tf": "5m", "source_version": "S4_TEST_CLOSED_5M",
        "candle_close_at": at.isoformat(), "observed_at": at.isoformat(),
        "generation_id": GEN, "event": event,
        "level": 9.8 if bullish else 10.2,
        "reference_role": "SUPPORT" if bullish else "RESISTANCE",
    }
    row.update(changes)
    return row


def _run(*, bullish=True, event=None, time=None, frames=None, **kwargs):
    f15, f5 = frames if frames is not None else _frames(bullish)
    return scan_early_structure(
        symbol="GMXUSDT", generation_id=GEN,
        base=_base(bullish), child_15m=f15, micro_5m=f5,
        evidence=event if event is not None else [],
        decision_cutoff=time if time is not None else f15.iloc[-1]["close_time"],
        **kwargs,
    )


def test_parent_1h_provisional_high_then_child_reversal_supports_early_hl():
    f15, f5 = _frames()
    result = _run(event=[_receipt(f5)], frames=(f15, f5))
    states = [e["state"] for e in result["timeline"]]
    assert "PARENT_CONFIRMED_BASE" in states
    assert "PROVISIONAL_HIGH" in states
    assert "CORRECTION_DEVELOPING" in states
    assert "PROVISIONAL_HL" in states
    assert result["state"] == "EARLY_SUPPORTED"
    assert result["parent_thesis"] == "INTACT"
    assert result["execution_state"] == "EARLY_SUPPORTED_RECHECK_ONLY"
    assert result["candidate_swing"]["price"] == 9.6
    assert result["provisional_extreme"]["price"] == 10.5
    assert all(pd.Timestamp(e["observed_at"]) <= pd.Timestamp(result["decision_cutoff"])
               for e in result["timeline"])


def test_no_micro_receipt_means_not_early_supported():
    result = _run()
    assert result["state"] == "CORRECTION_DEVELOPING"
    assert result["execution_state"] == "PROVISIONAL_OBSERVATION_ONLY"


def test_no_future_event_peeking_before_5m_close():
    f15, f5 = _frames()
    receipt = _receipt(f5)
    cutoff = f5.iloc[11]["close_time"]
    result = _run(time=cutoff, event=[receipt], frames=(f15, f5))
    assert result["state"] != "EARLY_SUPPORTED"
    assert not any(e["source_version"] == receipt["source_version"]
                   for e in result["timeline"] if e["state"] == "EARLY_SUPPORTED")


def test_parent_high_revised_by_extension_and_previous_early_support_invalidated():
    f15, f5 = _frames()
    receipt = _receipt(f5)
    # A later confirmed 15m high exceeds 10.5 after support.
    f15.loc[6, "high"] = 10.9
    result = _run(event=[receipt], frames=(f15, f5))
    assert any(e["state"] == "REVISED_BY_EXTENSION" for e in result["timeline"])
    assert result["state"] == "PROVISIONAL_HIGH"
    assert result["candidate_swing"] is None
    assert result["provisional_extreme"]["price"] == 10.9


def test_negative_reclaim_fails_child_not_parent_thesis():
    f15, f5 = _frames()
    result = _run(event=[_receipt(f5), _receipt(f5, 13, "FAILED_RECLAIM")], frames=(f15, f5))
    assert result["state"] == "EARLY_FAILED"
    assert result["parent_thesis"] == "INTACT"
    assert result["execution_state"] == "EXECUTION_FAILED_WAIT_REENTRY"


def test_bearish_parent_provisional_low_then_early_lh_symmetric():
    f15, f5 = _frames(False)
    result = _run(bullish=False, event=[_receipt(f5, bullish=False)], frames=(f15, f5))
    states = [e["state"] for e in result["timeline"]]
    assert "PROVISIONAL_LOW" in states
    assert "PROVISIONAL_LH" in states
    assert result["state"] == "EARLY_SUPPORTED"
    assert result["candidate_swing"]["price"] == 10.4
    assert result["provisional_extreme"]["price"] == 9.5


def test_bearish_failed_reclaim_keeps_parent_intact():
    f15, f5 = _frames(False)
    out = _run(bullish=False, event=[_receipt(f5, bullish=False),
                                   _receipt(f5, 13, "FAILED_RECLAIM", bullish=False)],
               frames=(f15, f5))
    assert out["state"] == "EARLY_FAILED"
    assert out["parent_thesis"] == "INTACT"


def test_micro_break_of_execution_candidate_is_not_parent_thesis_failure():
    f15, f5 = _frames()
    f5.loc[14, "low"] = 9.5
    out = _run(event=[_receipt(f5)], frames=(f15, f5))
    assert "EARLY_FAILED" in [x["state"] for x in out["timeline"]]
    assert out["parent_thesis"] == "INTACT"
    assert out["candidate_swing"]["price"] == 9.5


def test_parent_thesis_breach_is_separately_reported():
    f15, f5 = _frames()
    f5.loc[17, "low"] = 8.3
    out = _run(event=[_receipt(f5)], frames=(f15, f5))
    assert out["parent_thesis"] == "INVALIDATED_AS_OF_CLOSED_CHILD"
    assert any(e["reason"] == "PARENT_THESIS_INVALIDATION_LEVEL_BROKEN"
               for e in out["timeline"])


def test_generation_mismatch_rejected_and_1m_cannot_claim_structural_confirmation():
    f15, f5 = _frames()
    with pytest.raises(ValueError, match="EVENT_GENERATION_MISMATCH"):
        _run(event=[_receipt(f5, generation_id="other")])
    with pytest.raises(ValueError, match="EVENT_SOURCE_PROVENANCE_REQUIRED"):
        _run(event=[_receipt(f5, source_tf="1m")])


def test_stale_or_unclosed_15m_candle_cannot_create_new_extreme():
    f15, f5 = _frames()
    f15.loc[6, "high"] = 99.
    f15.loc[6, "is_closed"] = False
    out = _run(event=[_receipt(f5)], frames=(f15, f5))
    assert out["provisional_extreme"]["price"] == 10.5


def test_future_15m_candle_price_never_affects_earlier_cutoff():
    f15, f5 = _frames()
    cutoff = f15.iloc[5]["close_time"]
    old = _run(time=cutoff, frames=(f15, f5))
    f15.loc[6, "high"] = float("nan")
    new = _run(time=cutoff, frames=(f15, f5))
    assert old["timeline"] == new["timeline"]


def test_unbound_event_or_before_candle_close_rejected():
    f15, f5 = _frames()
    with pytest.raises(ValueError, match="EVENT_NOT_BOUND"):
        _run(event=[_receipt(f5, candle_close_at="2026-10-16T01:00:00Z",
                              observed_at="2026-10-16T01:00:00Z")])
    receipt = _receipt(f5)
    receipt["observed_at"] = "2026-10-16T00:00:00Z"
    with pytest.raises(ValueError, match="EVENT_OBSERVED_BEFORE_CLOSE"):
        _run(event=[receipt])


def test_parent_confirmation_not_auto_created_from_future_and_exact_gate():
    f15, f5 = _frames()
    receipt = _receipt(f5)
    conf = {
        "source_tf": "1h", "generation_id": GEN, "kind": "LOW", "price": 9.6,
        "pivot_time": "2026-10-16T00:00:00Z",
        "available_at": "2026-10-16T05:59:59.999Z", "right_bars": 5,
        "source_version": "PARENT_TEST_FINAL_CONFIRMATION",
    }
    before = _run(event=[receipt], time="2026-10-16T05:59:59.998Z",
                  frames=(f15, f5), parent_confirmation=conf)
    assert before["state"] == "EARLY_SUPPORTED"
    after = _run(event=[receipt], time="2026-10-16T05:59:59.999Z",
                 frames=(f15, f5), parent_confirmation=conf)
    assert after["state"] == "CONFIRMED_5X5"
    assert after["execution_state"] == "CONFIRMED_OBSERVATION_ONLY"
    with pytest.raises(ValueError, match="UNPROVEN_PARENT_FIVE_RIGHT"):
        _run(event=[receipt], time="2026-10-16T06:00:00Z",
             frames=(f15, f5), parent_confirmation={**conf, "right_bars": 4})


def test_safety_no_trade_mutations():
    for label in ("ready_mutation","paper_mutation","telegram_mutation",
                  "be_mutation","live_order_change","selection_uses_outcome"):
        assert SAFETY[label] is False



def test_failed_reclaim_cannot_be_reopened_without_new_candidate_version():
    f15, f5 = _frames()
    events = [
        _receipt(f5, 12, "RECLAIM"),
        _receipt(f5, 13, "FAILED_RECLAIM"),
        _receipt(f5, 14, "RECLAIM"),
    ]
    result = _run(event=events, frames=(f15, f5))
    assert result["state"] == "EARLY_FAILED"
    assert result["execution_state"] == "EXECUTION_FAILED_WAIT_REENTRY"
    assert any(e["reason"] == "FAILED_CANDIDATE_LOCKED_UNTIL_REVISION"
               for e in result["timeline"])


def test_future_mismatched_generation_receipt_is_ignored_before_its_observed_at():
    f15, f5 = _frames()
    event = _receipt(f5, 12, "RECLAIM", generation_id="wrong",
                     observed_at="2026-10-17T00:00:00Z")
    base = _run(frames=(f15, f5))
    with_future = _run(frames=(f15, f5), event=[event])
    assert with_future["timeline"] == base["timeline"]


def test_child_generation_mismatch_fails_closed():
    f15, f5 = _frames()
    f15.loc[3, "generation_id"] = "wrong"
    with pytest.raises(ValueError, match="CHILD_GENERATION_MISMATCH"):
        _run(frames=(f15, f5))


def test_each_event_has_causal_provenance_and_nonnegative_latencies():
    f15, f5 = _frames()
    result = _run(frames=(f15, f5), event=[_receipt(f5)])
    required = {"source_tf", "candle_close_at", "pivot_time",
                "available_at", "observed_at", "source_version",
                "generation_id"}
    for e in result["timeline"]:
        assert required <= set(e)
        assert pd.Timestamp(e["pivot_time"]) <= pd.Timestamp(e["available_at"])
        assert pd.Timestamp(e["available_at"]) <= pd.Timestamp(e["observed_at"])
        assert pd.Timestamp(e["observed_at"]) <= pd.Timestamp(result["decision_cutoff"])


def test_no_reapproval_after_parent_thesis_invalidated():
    f15, f5 = _frames()
    f5.loc[15, "low"] = 8.2
    events = [_receipt(f5, 12, "RECLAIM"),
              _receipt(f5, 17, "RECLAIM")]
    result = _run(frames=(f15, f5), event=events)
    assert result["parent_thesis"] == "INVALIDATED_AS_OF_CLOSED_CHILD"
    assert result["state"] == "EARLY_FAILED"



def test_parent_base_must_be_independently_confirmed_five_right_bars():
    f15, f5 = _frames()
    with pytest.raises(ValueError, match="PARENT_BASE_MUST_BE_CONFIRMED_5X5"):
        scan_early_structure(
            symbol="GMXUSDT", generation_id=GEN,
            base={**_base(), "right_bars": 2},
            child_15m=f15, micro_5m=f5, evidence=[],
            decision_cutoff=f15.iloc[-1]["close_time"],
        )


def test_parent_remains_invalid_after_subsequent_child_rebound():
    f15, f5 = _frames()
    f5.loc[15, "low"] = 8.2
    # Later higher 15m close above candidate high must not unlock a broken thesis.
    f15.loc[6, "high"] = 11.2
    out = _run(frames=(f15, f5), event=[_receipt(f5)])
    assert out["state"] == "EARLY_FAILED"
    assert out["parent_thesis"] == "INVALIDATED_AS_OF_CLOSED_CHILD"


def test_confirmation_requires_source_version():
    f15, f5 = _frames()
    conf = {
        "source_tf": "1h", "generation_id": GEN, "kind": "LOW", "price": 9.6,
        "pivot_time": "2026-10-16T00:00:00Z",
        "available_at": "2026-10-16T05:59:59.999Z", "right_bars": 5,
    }
    with pytest.raises(ValueError, match="CONFIRMATION_SOURCE_VERSION_REQUIRED"):
        _run(event=[_receipt(f5)], frames=(f15, f5),
             parent_confirmation=conf, time="2026-10-16T06:00:00Z")



def test_false_or_opposite_direction_reference_role_cannot_support_candidate():
    f15, f5 = _frames()
    with pytest.raises(ValueError, match="EVENT_REFERENCE_ROLE_REQUIRED"):
        _run(frames=(f15, f5), event=[_receipt(f5, reference_role="NO_LEVEL")])
    with pytest.raises(ValueError, match="EVENT_REFERENCE_ROLE_REQUIRED"):
        _run(frames=(f15, f5), event=[_receipt(f5, reference_role="RESISTANCE")])
