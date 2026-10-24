from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
import threading
import time
from unittest.mock import patch

import pandas as pd
import pytest

from screener_v33.spot_v4.final_qualification_evidence_v1 import (
    MODEL,
    build_qualification_evidence_registry,
    classify_evidence_changes,
)


AS_OF = "2026-09-22T11:50:00Z"


class FakeClient:
    def __init__(self, *, weak: bool = False, future_bar: bool = False):
        self.weak = weak
        self.future_bar = future_bar

    def get_klines(self, symbol, interval, limit, as_of=None):
        count = 100 if interval == "5m" else 60
        step = timedelta(minutes=5 if interval == "5m" else 15)
        boundary = pd.Timestamp(as_of).to_pydatetime() if as_of is not None else datetime.fromisoformat(AS_OF.replace("Z", "+00:00"))
        end = boundary - step
        if self.future_bar:
            end = boundary + step
        start = end - step * (count - 1)
        times = [start + step * i for i in range(count)]

        if self.weak:
            closes = [100.0 - i * 0.02 for i in range(count)]
        else:
            closes = [70.0 + i * (30.0 / max(count - 1, 1)) for i in range(count)]

        highs = [value * 1.01 for value in closes]
        lows = [value * 0.995 for value in closes]
        return pd.DataFrame({
            "close": closes,
            "high": highs,
            "low": lows,
            "close_time": pd.to_datetime(times, utc=True),
        })


class SlowConcurrentClient(FakeClient):
    def __init__(self, *, delay: float = 0.004):
        super().__init__()
        self.delay = delay
        self._lock = threading.Lock()
        self.active = 0
        self.max_active = 0

    def get_klines(self, symbol, interval, limit, as_of=None):
        with self._lock:
            self.active += 1
            self.max_active = max(self.max_active, self.active)
        try:
            time.sleep(self.delay)
            return super().get_klines(symbol, interval, limit, as_of=as_of)
        finally:
            with self._lock:
                self.active -= 1


def _multi_candidate_states(count: int):
    entry = _entry_state()
    market = _market_state()
    entry_template = entry["contexts"][0]
    market_template = market["contexts"][0]
    entry["contexts"] = []
    market["contexts"] = []
    for index in range(count):
        suffix = str(index + 1)
        entry_row = deepcopy(entry_template)
        entry_row["entry_policy_id"] = f"EP-{suffix}"
        entry_row["opportunity_id"] = f"UO-{suffix}"
        entry_row["generation_id"] = f"UG-{suffix}"
        entry_row["market_context_id"] = f"MC-{suffix}"
        entry_row["symbol"] = f"TEST{suffix}USDT"
        entry["contexts"].append(entry_row)

        market_row = deepcopy(market_template)
        market_row["opportunity_id"] = f"UO-{suffix}"
        market_row["market_context_id"] = f"MC-{suffix}"
        market_row["symbol"] = f"TEST{suffix}USDT"
        market["contexts"].append(market_row)
    return entry, market


def _entry_state():
    return {
        "model": "SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1",
        "schema_version": "1.0.0",
        "evaluated_at": "2026-09-22T11:49:50Z",
        "contexts": [{
            "entry_policy_id": "EP-1",
            "opportunity_id": "UO-1",
            "generation_id": "UG-1",
            "generation_seq": 1,
            "generation_started_at": "2026-09-22T11:20:00Z",
            "market_context_id": "MC-1",
            "symbol": "TESTUSDT",
            "side": "LONG",
            "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
            "entry_drift_pct_from_origin": 0.5,
            "candidate_entry_reference": 100.0,
            "candidate_invalidation": {
                "scope": "GENERATION",
                "anchor": {"price": 98.0, "timeframe": "5m"},
            },
            "generation_risk_pct": 2.0,
            "anti_chase": {"state": "CLEAR"},
        }],
    }


def _market_state(*, macro="BTC_NEUTRAL_USDTD_FALLING", rs1=4.0, rs4=3.5, room=8.0):
    return {
        "model": "SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",
        "schema_version": "1.0.0",
        "observed_at": AS_OF,
        "contexts": [{
            "opportunity_id": "UO-1",
            "market_context_id": "MC-1",
            "symbol": "TESTUSDT",
            "side": "LONG",
            "observed_at": AS_OF,
            "market_data_as_of": AS_OF,
            "context_complete": True,
            "causal_boundary_verified": True,
            "macro_regime": macro,
            "btc": {
                "btc_stress_state": "NEUTRAL",
            },
            "usdt_d": {
                "usdt_d_delta_1h_pct_points": -0.02,
                "usdt_d_delta_4h_pct_points": -0.05,
            },
            "coin_context": {
                "from_4h_high_pct": -room,
            },
            "relative_strength": {
                "coin_ret_15m_pct": 0.5,
                "coin_ret_1h_pct": 1.0,
                "coin_ret_4h_pct": 2.0,
                "coin_vs_btc_15m_pct_points": 1.0,
                "coin_vs_btc_1h_pct_points": rs1,
                "coin_vs_btc_4h_pct_points": rs4,
            },
        }],
    }


def _build(*, client=None, entry=None, market=None, now="2026-09-22T11:50:10Z"):
    return build_qualification_evidence_registry(
        entry_policy_state=entry or _entry_state(),
        market_context_state=market or _market_state(),
        client=client or FakeClient(),
        evaluated_at=now,
    )


def test_parallel_evidence_is_bounded_and_decision_equivalent():
    entry, market = _multi_candidate_states(6)

    sequential_client = SlowConcurrentClient()
    sequential = build_qualification_evidence_registry(
        entry_policy_state=deepcopy(entry),
        market_context_state=deepcopy(market),
        client=sequential_client,
        evaluated_at="2026-09-22T11:50:10Z",
        max_workers=1,
    )

    parallel_client = SlowConcurrentClient()
    parallel = build_qualification_evidence_registry(
        entry_policy_state=deepcopy(entry),
        market_context_state=deepcopy(market),
        client=parallel_client,
        evaluated_at="2026-09-22T11:50:10Z",
        max_workers=6,
    )

    assert parallel == sequential
    assert sequential_client.max_active == 1
    assert 2 <= parallel_client.max_active <= 6


@pytest.mark.parametrize("workers", [0, 9, True])
def test_parallel_evidence_worker_bound_fails_closed(workers):
    with pytest.raises(ValueError, match="PHASE6_EVIDENCE_MAX_WORKERS_OUT_OF_RANGE"):
        build_qualification_evidence_registry(
            entry_policy_state=_entry_state(),
            market_context_state=_market_state(),
            client=FakeClient(),
            evaluated_at="2026-09-22T11:50:10Z",
            max_workers=workers,
        )


def test_exact_generation_evidence_is_verified_without_symbol_join():
    state = _build()
    row = state["contexts"][0]
    assert state["model"] == MODEL
    assert state["identity_contract"] == "EXACT_OPPORTUNITY_ID_PLUS_GENERATION_ID_ONLY"
    assert state["symbol_only_join"] is False
    assert row["opportunity_id"] == "UO-1"
    assert row["generation_id"] == "UG-1"
    assert row["market_context_id"] == "MC-1"
    assert row["causal_identity_verified"] is True
    assert row["lane"] == "FAST"
    assert row["strategy_id"] == "MOMENTUM"
    assert row["profile_id"] not in (None, "", "NO_EDGE_UNCLASSIFIED", "DATA_INCOMPLETE")
    assert row["risk_max_pct"] == pytest.approx(2.5)
    assert row["room_pct"] == pytest.approx(8.0)
    assert row["market_context_compatible"] is True
    assert row["native_htf_structure"]["lane_decision_used"] is False
    assert state["native_htf_structure_policy"] == "CAUSAL_1H_4H_D1_STRUCTURE_EVIDENCE_ONLY_V1"
    assert state["native_htf_structure_decision_dependency"] == "MEDIUM_SWING_LANE_OWNER_GATE_ACTIVE_S3"


def test_usdtd_rising_marks_context_incompatible_but_preserves_identity():
    state = _build(market=_market_state(macro="BTC_NEUTRAL_USDTD_RISING"))
    row = state["contexts"][0]
    assert row["causal_identity_verified"] is True
    assert row["market_context_compatible"] is False
    assert "USDTD_RISING" in row["context_compatibility_reasons"]



def test_fast_strength_source_cannot_promote_medium_or_swing_owner():
    entry = _entry_state()
    entry["contexts"][0]["sources"] = ["FAST_STRENGTH"]
    with patch(
        "screener_v33.spot_v4.final_qualification_evidence_v1.evaluate_matrix",
        return_value={
            "FAST_BREAKOUT": {"matched": False},
            "FAST_PULLBACK": {"matched": False},
            "FAST_MOMENTUM": {"matched": False},
            "MEDIUM_MOMENTUM": {"matched": True},
            "SWING_MOMENTUM": {"matched": True},
        },
    ):
        row = _build(entry=entry)["contexts"][0]
    assert row["lane"] is None
    assert row["strategy_id"] is None
    assert row["reviewable_matches"] == []
    assert row["evidence_status"] == "WAIT_STRATEGY_PROFILE"
    assert "NO_REVIEWABLE_MATCH" in row["reason_codes"]

def test_no_promotable_strategy_fails_closed():
    state = _build(
        client=FakeClient(weak=True),
        market=_market_state(rs1=-1.0, rs4=-2.0),
    )
    row = state["contexts"][0]
    assert row["causal_identity_verified"] is False
    assert row["evidence_status"] == "WAIT_STRATEGY_PROFILE"
    assert "NO_REVIEWABLE_MATCH" in row["reason_codes"]


def test_resolved_medium_lane_survives_natural_unclassified_profile():
    with (
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1.evaluate_matrix",
            return_value={"MEDIUM_BREAKOUT": {"matched": True}},
        ),
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1.evaluate_lane_native_compatibility",
            return_value={"compatible": True, "status": "PASS", "reason_codes": []},
        ),
    ):
        row = _build()["contexts"][0]

    assert row["candidate_lane"] == "MEDIUM"
    assert row["lane"] == "MEDIUM"
    assert row["strategy_id"] == "BREAKOUT"
    assert row["profile_id"] == "NO_EDGE_UNCLASSIFIED"
    assert row["strategy_profile_status"] == "UNRESOLVED_RESEARCH"
    assert row["causal_identity_verified"] is True
    assert row["evidence_status"] == "IDENTITY_EVIDENCE_VERIFIED"
    assert "PROFILE_RESEARCH_UNRESOLVED_NON_BLOCKING" in row["reason_codes"]


@pytest.mark.parametrize(
    ("cell", "lane", "strategy"),
    [
        ("FAST_MOMENTUM", "FAST", "MOMENTUM"),
        ("MEDIUM_BREAKOUT", "MEDIUM", "BREAKOUT"),
        ("SWING_BREAKOUT", "SWING", "BREAKOUT"),
    ],
)
def test_resolved_lane_is_not_erased_by_unpromoted_profile(cell, lane, strategy):
    unresolved_profile = {
        "primary_profile": "NO_EDGE_UNCLASSIFIED",
        "profile_confidence": "NONE",
        "profile_support": [],
        "candidate_profiles": [],
        "selection_uses_outcome": False,
        "policy_basis": "POINT_IN_TIME_STRATEGY_MATRIX_PROFILE_HYPOTHESIS_V1",
    }
    with (
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1.evaluate_matrix",
            return_value={cell: {"matched": True}},
        ),
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1._classify_profile",
            return_value=unresolved_profile,
        ),
        patch(
            "screener_v33.spot_v4.final_qualification_evidence_v1.evaluate_lane_native_compatibility",
            return_value={"compatible": True, "status": "PASS", "reason_codes": []},
        ),
    ):
        row = _build()["contexts"][0]

    assert row["candidate_lane"] == lane
    assert row["lane"] == lane
    assert row["strategy_id"] == strategy
    assert row["profile_id"] == "NO_EDGE_UNCLASSIFIED"
    assert row["strategy_profile_status"] == "UNRESOLVED_RESEARCH"
    assert row["causal_identity_verified"] is True
    assert row["evidence_status"] == "IDENTITY_EVIDENCE_VERIFIED"


def test_market_context_id_mismatch_fails_closed():
    market = _market_state()
    market["contexts"][0]["market_context_id"] = "MC-WRONG"
    row = _build(market=market)["contexts"][0]
    assert row["causal_identity_verified"] is False
    assert row["evidence_status"] == "WAIT_MARKET_CONTEXT"
    assert row["reason_codes"] == ["MARKET_CONTEXT_ID_MISMATCH"]


def test_future_closed_bar_is_rejected():
    row = _build(client=FakeClient(future_bar=True))["contexts"][0]
    assert row["causal_identity_verified"] is False
    assert row["evidence_status"] == "WAIT_INTEGRITY"
    assert row["reason_codes"] == ["FUTURE_CLOSED_BAR_SOURCE"]


def test_outcome_fields_are_not_part_of_evidence_contract():
    row = _build()["contexts"][0]
    rendered = repr(row)
    assert "peak_move_pct" not in rendered
    assert "mfe" not in rendered.lower()
    assert "mae" not in rendered.lower()
    assert row["future_source_read"] is False
    assert row["outcome_source_read"] is False
    assert row["retrospective_join"] is False


def test_same_state_does_not_emit_repeat_event_when_only_timestamp_changes():
    first = _build(now="2026-09-22T11:50:10Z")
    second = _build(now="2026-09-22T11:51:10Z")
    assert classify_evidence_changes(first, second) == []


def test_changed_room_gate_emits_state_change():
    first = _build(market=_market_state(room=8.0))
    second = _build(market=_market_state(room=2.0))
    events = classify_evidence_changes(first, second)
    assert len(events) == 1
    assert events[0]["event_type"] == "QUALIFICATION_EVIDENCE_STATE_CHANGED"


def test_stale_entry_state_fails_closed():
    entry = _entry_state()
    entry["evaluated_at"] = "2026-09-22T10:00:00Z"
    with pytest.raises(ValueError, match="PHASE6_EVIDENCE_ENTRY_STALE"):
        _build(entry=entry)


def test_all_mutation_guards_are_false():
    state = _build()
    for key in (
        "opportunity_mutation",
        "market_context_mutation",
        "strategy_mutation",
        "entry_mutation",
        "invalidation_mutation",
        "target_mutation",
        "ready_mutation",
        "paper_mutation",
        "telegram_mutation",
        "be_mutation",
        "live_order_change",
    ):
        assert state[key] is False
    assert state["execution_effect"] == "NONE"


def test_verified_strategy_profile_identity_is_frozen_per_generation():
    first = _build(client=FakeClient(), now="2026-09-22T11:50:10Z")
    before = first["contexts"][0]
    assert before["causal_identity_verified"] is True
    assert before["identity_frozen"] is True

    second = build_qualification_evidence_registry(
        entry_policy_state=_entry_state(),
        market_context_state=_market_state(rs1=-1.0, rs4=-2.0, room=6.0),
        client=FakeClient(weak=True),
        prior_state=first,
        evaluated_at="2026-09-22T11:51:10Z",
    )
    after = second["contexts"][0]

    assert after["causal_identity_verified"] is True
    assert after["evidence_status"] == "IDENTITY_EVIDENCE_VERIFIED"
    assert after["lane"] == before["lane"]
    assert after["strategy_id"] == before["strategy_id"]
    assert after["profile_id"] == before["profile_id"]
    assert after["primary_cell"] == before["primary_cell"]
    assert after["facts_snapshot"] == before["facts_snapshot"]
    assert after["identity_frozen_at"] == before["identity_frozen_at"]
    assert after["identity_source_market_context_id"] == before["identity_source_market_context_id"]
    assert after["room_pct"] == pytest.approx(6.0)
    assert classify_evidence_changes(first, second) == []


def test_frozen_identity_binding_mismatch_fails_closed():
    first = _build()
    changed = _entry_state()
    changed["contexts"][0]["entry_policy_id"] = "EP-CHANGED"
    second = build_qualification_evidence_registry(
        entry_policy_state=changed,
        market_context_state=_market_state(),
        client=FakeClient(),
        prior_state=first,
        evaluated_at="2026-09-22T11:51:10Z",
    )
    row = second["contexts"][0]
    assert row["causal_identity_verified"] is False
    assert row["evidence_status"] == "WAIT_INTEGRITY"
    assert row["reason_codes"] == ["FROZEN_IDENTITY_BINDING_MISMATCH"]


def _resume(prior, *, entry=None, market=None, client=None):
    return build_qualification_evidence_registry(
        entry_policy_state=entry or _entry_state(),
        market_context_state=market or _market_state(),
        client=client or FakeClient(),
        prior_state=prior,
        evaluated_at="2026-09-22T11:52:10Z",
    )


def test_identity_survives_wait_retest_without_qualifying_waiting_generation():
    first = _build()
    entry = _entry_state()
    entry["contexts"][0]["entry_policy_status"] = "WAIT_RETEST"
    waiting = _resume(first, entry=entry)
    assert waiting["contexts"] == []
    assert waiting["counts"]["identity_evidence_verified"] == 0
    resumed = _resume(waiting, client=FakeClient(weak=True),
                      market=_market_state(rs1=-1.0, rs4=-2.0, room=2.0))
    row = resumed["contexts"][0]
    assert row["causal_identity_verified"] is True
    assert row["strategy_id"] == first["contexts"][0]["strategy_id"]
    assert row["identity_frozen_at"] == first["contexts"][0]["identity_frozen_at"]
    assert row["room_pct"] == pytest.approx(2.0)
    assert row["room_policy"]["room_gate_pass"] is False


@pytest.mark.parametrize("failure", ["future_bar", "missing_context"])
def test_identity_survives_transient_feature_failure_without_bypassing_it(failure):
    first = _build()
    if failure == "future_bar":
        failed = _resume(first, client=FakeClient(future_bar=True))
    else:
        market = _market_state()
        market["contexts"] = []
        failed = _resume(first, market=market)
    assert failed["contexts"][0]["causal_identity_verified"] is False
    resumed = _resume(failed, client=FakeClient(weak=True),
                      market=_market_state(rs1=-1.0, rs4=-2.0))
    assert resumed["contexts"][0]["strategy_id"] == first["contexts"][0]["strategy_id"]
    assert resumed["contexts"][0]["identity_frozen_at"] == first["contexts"][0]["identity_frozen_at"]


def test_binding_mismatch_stays_failed_across_repeated_cycles():
    first = _build()
    entry = _entry_state()
    entry["contexts"][0]["entry_policy_id"] = "EP-CHANGED"
    failed = _resume(first, entry=entry)
    repeated = _resume(failed, entry=entry)
    for state in (failed, repeated):
        row = state["contexts"][0]
        assert row["causal_identity_verified"] is False
        assert row["reason_codes"] == ["FROZEN_IDENTITY_BINDING_MISMATCH"]
    restored = _resume(repeated, client=FakeClient(weak=True),
                       market=_market_state(rs1=-1.0, rs4=-2.0))
    assert restored["contexts"][0]["strategy_id"] == first["contexts"][0]["strategy_id"]


def test_identity_archive_is_bounded_by_current_exact_generations():
    first = _resume(_build())
    entry = _entry_state()
    entry["contexts"][0]["generation_id"] = "UG-NEW"
    changed = _resume(first, entry=entry, client=FakeClient(weak=True),
                      market=_market_state(rs1=-1.0, rs4=-2.0))
    assert changed["contexts"][0]["causal_identity_verified"] is False
    assert changed["frozen_identities"] == []
    entry["contexts"] = []
    removed = _resume(first, entry=entry)
    assert removed["frozen_identities"] == []
    assert removed["contexts"] == []


def test_duplicate_current_identity_fails_closed_even_while_waiting():
    entry = _entry_state()
    entry["contexts"].append(deepcopy(entry["contexts"][0]))
    entry["contexts"][1]["entry_policy_status"] = "WAIT_RETEST"
    with pytest.raises(ValueError, match="PHASE6_EVIDENCE_ENTRY_EXACT_IDENTITY_DUPLICATE"):
        _resume(_build(), entry=entry)
