from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime

from scripts.spot_v4_final_qualification_v1 import (
    build_conditional_swing_1w_shadow,
)


NOW = "2026-10-27T12:00:00Z"


def states(*, lane="SWING"):
    p = {
        "symbol": "TREEUSDT", "opportunity_id": "UO-TREE",
        "generation_id": "UG-TREE", "market_context_id": "MC-TREE",
        "entry_policy_id": "P-TREE", "generation_seq": 2, "side": "LONG",
        "entry_policy_status": "ENTRYABLE_RESEARCH_CANDIDATE",
        "evaluated_at": NOW,
    }
    q = {
        **p, "lane": lane, "qualification_id": "Q-TREE",
        "qualification_status": "WAIT_EXECUTION_READINESS", "qualification_pass": False,
    }
    return (
        {"model":"SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1", "evaluated_at": NOW,
         "execution_effect": "NONE", "ready_mutation": False, "contexts":[p]},
        {"model":"SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1", "evaluated_at": NOW,
         "execution_effect": "NONE", "ready_mutation": False, "contexts":[q]},
    )


def owner_weekly(*, failed=False):
    return {
        "model":"SPOT_V4_NATIVE_WEEKLY_STRUCTURE_V1", "timeframe":"1w",
        "status": "WAIT_WEEKLY_STALE_CLOSED_BAR" if failed else "PASS",
        "available": not failed, "causal_boundary_verified": not failed,
        "closed_bar_cutoff":"2026-10-25T23:59:59Z",
        "structure": {
            "latest_high_label":"HH", "latest_low_label":"HL", "bias":"BULLISH",
            "last_event":{"kind":"BOS", "direction":"BULLISH", "level":1.05}
        },
        "structure_continuation": {
            "available": True,
            "latest_swing_kind": "HIGH",
            "latest_confirmed_high_broken_after": False,
            "latest_confirmed_low_broken_after": False,
            "upside_extension_active": False,
            "downside_extension_active": False,
        },
        "latest_closed_bar": {
            "open": 1.0, "high": 1.1, "low": 0.99, "close": 1.08,
            "close_time": "2026-10-25T23:59:59Z",
        },
        "previous_closed_bar": {
            "open": 1.0, "high": 1.05, "low": 0.98, "close": 1.01,
            "close_time": "2026-10-18T23:59:59Z",
        },
        "support_demand":{"available":True,"causal_boundary_verified":True},
    }


def test_post_m19_swing_is_exact_and_observation_only(monkeypatch):
    import scripts.spot_v4_final_qualification_v1 as mod
    calls=[]
    def owner(*, client, symbol, as_of):
        calls.append((symbol, as_of))
        return owner_weekly()
    monkeypatch.setattr(mod, "build_native_weekly_structure_v1", owner)
    p,q=states()
    prior=deepcopy((p,q))
    result=build_conditional_swing_1w_shadow(
        entry_policy_state=p, qualification_state=q, client=object(), evaluated_at=NOW,
    )
    assert result["status"]=="PASS_OBSERVATION_ONLY"
    assert result["fetch_count"]==1 and len(calls)==1
    assert result["contexts"][0]["available"] is True
    assert result["contexts"][0]["status"]=="EXACT_1W_OBSERVATION"
    assert result["contexts"][0]["event_id"].startswith("SW1-")
    assert result["contexts"][0]["qualification_pass"] is False
    assert result["ready_mutation"] is False and result["m21_ready_mutated"] is False
    assert (p,q)==prior


def test_wrong_lane_wrong_generation_and_future_state_never_fetch(monkeypatch):
    import scripts.spot_v4_final_qualification_v1 as mod
    def forbidden(**kwargs):
        raise AssertionError("SHOULD_NOT_FETCH")
    monkeypatch.setattr(mod, "build_native_weekly_structure_v1", forbidden)
    for modifier in (
        lambda p,q:q["contexts"][0].update(lane="FAST"),
        lambda p,q:q["contexts"][0].update(generation_id="UG-OLD"),
        lambda p,q:q.update(evaluated_at="2026-10-27T11:50:00Z"),
        lambda p,q:p["contexts"][0].update(entry_policy_id="P-OLD"),
    ):
        p,q=states()
        modifier(p,q)
        result=build_conditional_swing_1w_shadow(
            entry_policy_state=p, qualification_state=q, client=object(), evaluated_at=NOW,
        )
        assert result["fetch_count"]==0
        assert result["ready_mutation"] is False


def test_weekly_unavailable_never_fabricates_structure(monkeypatch):
    import scripts.spot_v4_final_qualification_v1 as mod
    monkeypatch.setattr(mod, "build_native_weekly_structure_v1", lambda **kw:owner_weekly(failed=True))
    p,q=states()
    r=build_conditional_swing_1w_shadow(
        entry_policy_state=p,qualification_state=q,client=object(),evaluated_at=NOW,
    )
    assert r["fetch_count"]==1
    assert r["contexts"][0]["available"] is False
    assert r["contexts"][0]["structure"] is None
    assert r["contexts"][0]["event_id"] is None


def test_swing_symbol_dedup_and_one_request_cap(monkeypatch):
    import scripts.spot_v4_final_qualification_v1 as mod
    calls=[]
    monkeypatch.setattr(mod, "build_native_weekly_structure_v1",
                        lambda **kw: calls.append(kw["symbol"]) or owner_weekly())
    p,q=states()
    for n in range(2,6):
        pp=deepcopy(p["contexts"][0])
        qq=deepcopy(q["contexts"][0])
        pp.update(symbol=f"C{n}USDT",opportunity_id=f"UO-{n}",generation_id=f"UG-{n}",
                  market_context_id=f"MC-{n}",entry_policy_id=f"P-{n}")
        qq.update(symbol=f"C{n}USDT",opportunity_id=f"UO-{n}",generation_id=f"UG-{n}",
                  market_context_id=f"MC-{n}",entry_policy_id=f"P-{n}")
        p["contexts"].append(pp)
        q["contexts"].append(qq)
    r=build_conditional_swing_1w_shadow(
        entry_policy_state=p,qualification_state=q,client=object(),evaluated_at=NOW,
    )
    assert len(calls)==1 and r["fetch_count"]==1
    assert r["skip_reasons"]["CAP_NOT_FETCHED"]==4


def test_native_weekly_closed_bar_positive_structure_is_causal():
    from datetime import timedelta
    import pandas as pd
    from screener_v33.spot_v4.native_htf_structure_v1 import (
        build_native_weekly_structure_v1,
    )

    class ClosedWeekly:
        def get_klines(self, symbol, interval, limit, as_of=None):
            assert symbol == "TREEUSDT" and interval == "1w" and limit == 160
            end = datetime(2026, 10, 25, 23, 59, 59, tzinfo=UTC)
            count = 90
            times = [end - timedelta(days=7*(count-1-i)) for i in range(count)]
            wave = [0.0,0.1,0.23,0.1,-0.09,-0.22,-0.07,0.06]
            close = [1 + 0.003*(i//8) + wave[i%8] for i in range(count)]
            return pd.DataFrame({
                "close_time":pd.to_datetime(times,utc=True),
                "open":[c-0.01 for c in close],
                "high":[c+0.025 for c in close],
                "low":[c-0.025 for c in close],
                "close":close,
                "volume":[1000.0+i for i in range(count)],
            })

    obs=build_native_weekly_structure_v1(
        client=ClosedWeekly(),symbol="TREEUSDT",as_of=NOW,
    )
    assert obs["status"]=="PASS"
    assert obs["available"] is True
    assert obs["causal_boundary_verified"] is True
    assert obs["closed_bar_cutoff"]=="2026-10-25T23:59:59Z"
    assert obs["structure"]["latest_high_label"] in {"HH","LH"}
    assert obs["structure"]["latest_low_label"] in {"HL","LL"}
    assert obs["decision_authority"]=="NONE"
    assert obs["ready_mutation"] is False


def test_weekly_broker_429_fails_closed_per_candidate_without_m19_effect(monkeypatch):
    import scripts.spot_v4_final_qualification_v1 as mod

    def blocked(**kwargs):
        raise RuntimeError("BROKER_429_RETRY_AFTER")

    monkeypatch.setattr(mod, "build_native_weekly_structure_v1", blocked)
    p, q = states()
    result = build_conditional_swing_1w_shadow(
        entry_policy_state=p, qualification_state=q,
        client=object(), evaluated_at=NOW,
    )
    assert result["status"] == "PASS_OBSERVATION_ONLY"
    assert result["fetch_count"] == 1
    observed = result["contexts"][0]
    assert observed["status"] == "WAIT_WEEKLY_BROKER_FAILURE"
    assert observed["available"] is False
    assert observed["structure"] is None
    assert observed["causal_boundary_verified"] is False
    assert observed["event_id"] is None
    assert observed["ready_mutation"] is False
    assert result["m19_qualification_recalculated"] is False
    assert result["m21_ready_mutated"] is False


def test_swing_observer_persists_exact_weekly_packet_in_existing_m19_journal(
    monkeypatch, tmp_path,
):
    import json
    import scripts.spot_v4_final_qualification_v1 as mod

    monkeypatch.setattr(
        mod, "build_native_weekly_structure_v1",
        lambda **kwargs: owner_weekly(),
    )
    entry, qualification = states()
    prior = deepcopy((entry, qualification))
    packet = mod.build_conditional_swing_1w_shadow(
        entry_policy_state=entry, qualification_state=qualification,
        client=object(), evaluated_at=NOW,
    )
    archived = mod._swing_1w_observation_events(packet)
    assert len(archived) == 1
    row = archived[0]
    assert row["event"] == "SWING_1W_SHADOW_OBSERVATION"
    assert (row["opportunity_id"], row["generation_id"], row["market_context_id"]) == (
        "UO-TREE", "UG-TREE", "MC-TREE",
    )
    assert row["entry_policy_id"] == "P-TREE"
    assert row["closed_bar_cutoff"] == "2026-10-25T23:59:59Z"
    assert row["event_id"].startswith("SW1-")
    assert row["structure"]["bias"] == "BULLISH"
    assert row["qualification_pass"] is False
    assert row["decision_authority"] == "NONE"
    for key in ("ready_mutation", "paper_mutation", "be_mutation",
                "telegram_mutation", "live_order_change"):
        assert row[key] is False
    assert (entry, qualification) == prior

    # Reuse the existing M19 events journal and preserve normal events unchanged.
    existing = {"event": "FINAL_QUALIFICATION_STATE_CHANGED", "status": "WAIT"}
    path = tmp_path / "events.jsonl"
    mod._append_events(path, [existing] + archived)
    assert [json.loads(line)["event"] for line in path.read_text().splitlines()] == [
        "FINAL_QUALIFICATION_STATE_CHANGED", "SWING_1W_SHADOW_OBSERVATION",
    ]


def test_swing_observer_negative_weekly_packet_is_archived_as_wait(monkeypatch):
    import scripts.spot_v4_final_qualification_v1 as mod

    monkeypatch.setattr(
        mod, "build_native_weekly_structure_v1",
        lambda **kwargs: owner_weekly(failed=True),
    )
    entry, qualification = states()
    packet = mod.build_conditional_swing_1w_shadow(
        entry_policy_state=entry, qualification_state=qualification,
        client=object(), evaluated_at=NOW,
    )
    archived = mod._swing_1w_observation_events(packet)
    assert len(archived) == 1
    assert archived[0]["status"] == "WAIT_WEEKLY_STALE_CLOSED_BAR"
    assert archived[0]["structure"] is None
    assert archived[0]["event_id"] is None
    assert archived[0]["causal_boundary_verified"] is False


def test_swing_observer_rejects_future_cutoff_and_missing_identity(monkeypatch):
    import scripts.spot_v4_final_qualification_v1 as mod

    monkeypatch.setattr(
        mod, "build_native_weekly_structure_v1",
        lambda **kwargs: owner_weekly(),
    )
    entry, qualification = states()
    packet = mod.build_conditional_swing_1w_shadow(
        entry_policy_state=entry, qualification_state=qualification,
        client=object(), evaluated_at=NOW,
    )
    future = deepcopy(packet)
    future["contexts"][0]["closed_bar_cutoff"] = "2026-10-28T12:01:00Z"
    events = mod._swing_1w_observation_events(future)
    assert len(events) == 1
    assert events[0]["status"] == "WAIT_OBSERVATION_INTEGRITY"
    assert events[0]["event_id"] is None
    assert events[0]["structure"] is None

    missing = deepcopy(packet)
    missing["contexts"][0]["generation_id"] = None
    assert mod._swing_1w_observation_events(missing) == []

    wrong_tf = deepcopy(packet)
    wrong_tf["contexts"][0]["timeframe"] = "4h"
    assert mod._swing_1w_observation_events(wrong_tf) == []


def test_swing_observer_disabled_empty_or_mutating_packet_never_appends(monkeypatch):
    import scripts.spot_v4_final_qualification_v1 as mod

    assert mod._swing_1w_observation_events(None) == []
    monkeypatch.setattr(
        mod, "build_native_weekly_structure_v1",
        lambda **kwargs: owner_weekly(),
    )
    entry, qualification = states()
    qualification["contexts"][0]["lane"] = "MEDIUM"
    empty = mod.build_conditional_swing_1w_shadow(
        entry_policy_state=entry, qualification_state=qualification,
        client=object(), evaluated_at=NOW,
    )
    assert empty["status"] == "WAIT_NO_EXACT_SWING"
    assert mod._swing_1w_observation_events(empty) == []

    qualification["contexts"][0]["lane"] = "SWING"
    packet = mod.build_conditional_swing_1w_shadow(
        entry_policy_state=entry, qualification_state=qualification,
        client=object(), evaluated_at=NOW,
    )
    mutating = deepcopy(packet)
    mutating["ready_mutation"] = True
    assert mod._swing_1w_observation_events(mutating) == []
    mutating = deepcopy(packet)
    mutating["decision_authority"] = "CANONICAL_READY"
    assert mod._swing_1w_observation_events(mutating) == []


def test_swing_observer_archive_wired_after_m19_qualification_without_count_change():
    # Static source guard: this is the only writer of M19's existing event journal.
    import inspect
    import scripts.spot_v4_final_qualification_v1 as mod
    source = inspect.getsource(mod._run_once)
    assert "events = classify_qualification_changes(prior, current)" in source
    assert 'conditional_timeframe_observations.get("swing_1w")' in source
    assert "_append_events(events_path, events + swing_observation_events)" in source
    assert '"events_emitted": len(events)' in source

def _qin_weekly_shadow_fixture(monkeypatch, *, extra=0, bad_weekly=False):
    import screener_v33.spot_v4.final_qualification_evidence_v1 as qin
    entry, qualification = states()
    entry["contexts"][0]["side"] = "LONG"
    for n in range(extra):
        x = deepcopy(entry["contexts"][0])
        x.update(symbol=f"T{n}USDT", opportunity_id=f"UO-T{n}",
                 generation_id=f"UG-T{n}", market_context_id=f"MC-T{n}",
                 entry_policy_id=f"EP-T{n}")
        entry["contexts"].append(x)
    market = {
        "model": qin.MARKET_MODEL,
        "evaluated_at": NOW,
        "contexts": [
            {"opportunity_id":r["opportunity_id"],"market_context_id":r["market_context_id"],
             "market_data_as_of":NOW}
            for r in entry["contexts"]
        ],
    }
    calls = []
    def fake_evidence(row, *, market, client):
        return {
            **row, "lane":"SWING", "evidence_status":"IDENTITY_EVIDENCE_VERIFIED",
            "causal_identity_verified":True, "evidence_as_of":NOW,
            "feature_status":{"status":"PASS"},
        }
    def weekly_fetch(*, client, symbol, as_of):
        calls.append((symbol,as_of))
        weekly = owner_weekly(failed=bad_weekly)
        weekly["symbol"]=symbol
        return weekly
    monkeypatch.setattr(qin, "_evidence_for_row", fake_evidence)
    monkeypatch.setattr(qin, "build_native_weekly_structure_v1",weekly_fetch)
    packet=qin.build_qualification_evidence_registry(
        entry_policy_state=entry,market_context_state=market,
        client=object(),evaluated_at=NOW,swing_1w_shadow=True,
    )
    return entry, qualification, packet, calls


def test_qin_rehomes_single_weekly_fetch_and_m19_reuses_without_second_network_request(monkeypatch):
    import scripts.spot_v4_final_qualification_v1 as m19
    entry,qual,packet,calls=_qin_weekly_shadow_fixture(monkeypatch,extra=0)
    proof=packet["conditional_swing_1w"]
    assert proof["status"]=="PASS_OBSERVATION_ONLY"
    assert proof["fetch_count"]==1 and len(calls)==1
    assert len(proof["contexts"])==1
    assert proof["decision_authority"]=="NONE"
    assert packet["ready_mutation"] is False
    assert all(row["causal_identity_verified"] for row in packet["contexts"])

    def forbidden(**kwargs):
        raise AssertionError("M19_SECOND_WEEKLY_REQUEST_NOT_ALLOWED")
    monkeypatch.setattr(m19, "build_native_weekly_structure_v1", forbidden)
    result=m19.build_conditional_swing_1w_shadow(
        entry_policy_state=entry,qualification_state=qual,
        client=object(),evaluated_at=NOW,qualification_evidence_state=packet,
    )
    assert result["fetch_count"]==0
    assert result["reused_from_qin_count"]==1
    assert result["contexts"][0]["status"]=="EXACT_1W_OBSERVATION"
    assert result["contexts"][0]["event_id"].startswith("SW1-")
    assert result["contexts"][0]["decision_authority"]=="NONE"
    assert result["ready_mutation"] is False
    assert result["m19_qualification_recalculated"] is False
    assert result["m21_ready_mutated"] is False


def test_qin_weekly_request_cap_with_multiple_exact_swing_owners(monkeypatch):
    _,_,packet,calls=_qin_weekly_shadow_fixture(monkeypatch,extra=4)
    assert packet["conditional_swing_1w"]["fetch_count"]==1
    assert len(packet["conditional_swing_1w"]["contexts"])==1
    assert len(calls)==1
    assert len(packet["contexts"])==5
    biases = [row["swing_bias_regime"] for row in packet["contexts"]]
    assert sum(item.get("gate_pass") is True for item in biases) == 1
    assert sum(
        item.get("status") == "WAIT_1W_BOUNDED_REQUEST_BUDGET"
        for item in biases
    ) == 4


def test_qin_no_swing_does_not_fetch_weekly(monkeypatch):
    import screener_v33.spot_v4.final_qualification_evidence_v1 as qin
    _,_,packet,calls=_qin_weekly_shadow_fixture(monkeypatch)
    baseline=deepcopy(packet)
    # Eligible owner is not permitted to be inferred from raw cell hypotheses.
    # Monkeypatch existing owner result to FAST for the second exact QIN pass.
    def fast_evidence(row, *, market, client):
        return {**row,"lane":"FAST","causal_identity_verified":True,
                "evidence_status":"IDENTITY_EVIDENCE_VERIFIED","evidence_as_of":NOW,
                "feature_status":{"status":"PASS"}}
    monkeypatch.setattr(qin,"_evidence_for_row",fast_evidence)
    entry,_=states()
    market={"model":qin.MARKET_MODEL,"evaluated_at":NOW,
            "contexts":[{"opportunity_id":"UO-TREE",
                         "market_context_id":"MC-TREE","market_data_as_of":NOW}]}
    packet=qin.build_qualification_evidence_registry(
        entry_policy_state=entry,market_context_state=market,
        client=object(),evaluated_at=NOW,swing_1w_shadow=True,
    )
    assert packet["conditional_swing_1w"]["fetch_count"]==0
    assert packet["conditional_swing_1w"]["status"]=="WAIT_NO_EXACT_SWING"
    assert len(calls)==1 # The first fixture-only reference fetch; none added by FAST.
    assert baseline["conditional_swing_1w"]["fetch_count"]==1


def test_qin_negative_weekly_wait_preserves_m19_veto_and_zero_second_fetch(monkeypatch):
    import scripts.spot_v4_final_qualification_v1 as m19
    entry,qual,packet,calls=_qin_weekly_shadow_fixture(monkeypatch,bad_weekly=True)
    monkeypatch.setattr(m19, "build_native_weekly_structure_v1",
                        lambda **kwargs: (_ for _ in ()).throw(AssertionError("NO_SECOND_FETCH")))
    result=m19.build_conditional_swing_1w_shadow(
        entry_policy_state=entry, qualification_state=qual,
        client=object(), evaluated_at=NOW, qualification_evidence_state=packet,
    )
    assert len(calls)==1
    assert result["fetch_count"]==0
    assert result["reused_from_qin_count"]==1
    assert result["contexts"][0]["status"]=="WAIT_WEEKLY_STALE_CLOSED_BAR"
    assert result["contexts"][0]["available"] is False
    assert result["contexts"][0]["structure"] is None
    assert result["contexts"][0]["event_id"] is None
    assert result["m19_qualification_recalculated"] is False


def test_qin_weekly_identity_mismatch_future_cutoff_and_bad_source_fail_closed(monkeypatch):
    import scripts.spot_v4_final_qualification_v1 as m19
    entry,qual,packet,_=_qin_weekly_shadow_fixture(monkeypatch)
    monkeypatch.setattr(m19, "build_native_weekly_structure_v1",
                        lambda **kwargs: (_ for _ in ()).throw(AssertionError("NO_FALLBACK_FETCH")))
    for mutation,wait in (
        (lambda x:x["conditional_swing_1w"]["contexts"][0].update(market_context_id="MC-OLD"),
         "WAIT_QIN_1W_EXACT_IDENTITY"),
        (lambda x:x["conditional_swing_1w"]["contexts"][0]["weekly"].update(
             closed_bar_cutoff="2026-10-30T23:59:59Z"),"WAIT_QIN_1W_CAUSAL_INTEGRITY"),
        (lambda x:x.update(evaluated_at="2026-10-29T12:00:00Z"),
         "WAIT_QIN_1W_MISSING_OR_STALE"),
    ):
        changed=deepcopy(packet)
        mutation(changed)
        output=m19.build_conditional_swing_1w_shadow(
            entry_policy_state=entry,qualification_state=qual,
            client=object(),evaluated_at=NOW,qualification_evidence_state=changed,
        )
        assert output["fetch_count"]==0
        assert output["reused_from_qin_count"]==0
        assert output["contexts"][0]["status"]==wait
        assert output["contexts"][0]["event_id"] is None
        assert output["contexts"][0]["available"] is False


def test_qin_m19_production_runner_wires_existing_opt_in_and_qin_binding():
    import inspect
    import scripts.spot_v4_final_qualification_evidence_v1 as qin_runner
    import scripts.spot_v4_final_qualification_v1 as m19
    source=inspect.getsource(qin_runner._run_once)
    assert 'SPOT_V4_SWING_1W_SHADOW_ENABLED' in source
    assert 'swing_1w_shadow=' in source
    source=inspect.getsource(m19._run_once)
    assert 'qualification_evidence_state=(' in source
    assert 'evidence_state if isinstance(evidence_state, Mapping) else {}' in source


def _swing_reference_packets():
    now = NOW
    def snap(
        tf, cutoff, *, bias="BULLISH", high="HH", low="HL",
        kind="BOS", direction="BULLISH", latest_open=100.0,
        latest_close=102.0, previous_high=101.0, previous_low=98.0,
        downside_extension=False,
    ):
        return {
            "timeframe": tf, "status": "PASS", "available": True,
            "causal_boundary_verified": True, "closed_bar_cutoff": cutoff,
            "latest_closed_bar": {
                "open": latest_open,
                "high": max(latest_open, latest_close) + 0.5,
                "low": min(latest_open, latest_close) - 0.5,
                "close": latest_close,
                "close_time": cutoff,
            },
            "previous_closed_bar": {
                "open": 99.0, "high": previous_high, "low": previous_low,
                "close": 99.5, "close_time": "2026-10-25T19:59:59Z",
            },
            "structure_continuation": {
                "available": True,
                "latest_swing_kind": "LOW" if downside_extension else "HIGH",
                "latest_confirmed_high_broken_after": False,
                "latest_confirmed_low_broken_after": False,
                "upside_extension_active": False,
                "downside_extension_active": downside_extension,
            },
            "structure": {
                "bias": bias,
                "latest_high_label": high, "latest_low_label": low,
                "last_event": {
                    "kind": kind, "direction": direction,
                    "event_at": "2026-10-20T00:00:00Z",
                },
                "fresh_bullish_choch_then_bos": kind == "BOS" and direction == "BULLISH",
            },
        }
    weekly = {
        **snap("1w", "2026-10-25T23:59:59Z"),
        "model": "SPOT_V4_NATIVE_WEEKLY_STRUCTURE_V1",
        "symbol": "TREEUSDT", "market_data_as_of": now,
    }
    d1 = snap(
        "1d", "2026-10-26T23:59:59Z",
        latest_open=100.0, latest_close=102.0, previous_high=101.0,
    )
    h4 = snap(
        "4h", "2026-10-27T11:59:59Z",
        latest_open=101.0, latest_close=103.0, previous_high=102.0,
    )
    native = {
        "model": "SPOT_V4_NATIVE_HTF_STRUCTURE_V1",
        "status": "PASS", "complete": True,
        "causal_boundary_verified": True, "symbol": "TREEUSDT",
        "market_data_as_of": now,
        "timeframes": {"1d": d1, "4h": h4},
        "closed_bar_cutoffs": {
            "1d": d1["closed_bar_cutoff"],
            "4h": h4["closed_bar_cutoff"],
        },
    }
    return weekly, native


def test_swing_reference_roles_closed_asof_and_4h_bos_are_observational():
    from screener_v33.spot_v4.final_qualification_evidence_v1 import (
        _assess_swing_1w_1d_4h_shadow,
    )
    weekly, native = _swing_reference_packets()
    result = _assess_swing_1w_1d_4h_shadow(
        weekly=weekly, native=native, symbol="TREEUSDT", source_as_of=NOW,
    )
    assert result["roles"] == {
        "bias": "1w", "confirmation": "1d", "entry_trigger": "4h",
    }
    assert result["status"] == "OBSERVED_STRUCTURE_ONLY"
    assert result["structure_observed"] is True
    assert result["timeframe_states"]["1w"]["gate_pass"] is True
    assert result["timeframe_states"]["1w"]["trend_reinforcement"] is True
    assert result["timeframe_states"]["1d"]["confirmed"] is True
    assert result["timeframe_states"]["4h"]["triggered"] is True
    assert result["decision_authority"] == "NONE"
    assert result["canonical_entry_authority"] is False
    for key in ("ready_mutation", "paper_mutation", "telegram_mutation",
                "be_mutation", "live_order_change"):
        assert result[key] is False


def test_swing_reference_4h_choch_is_not_entry_trigger():
    from screener_v33.spot_v4.final_qualification_evidence_v1 import (
        _assess_swing_1w_1d_4h_shadow,
    )
    weekly, native = _swing_reference_packets()
    native["timeframes"]["4h"]["structure"]["last_event"]["kind"] = "CHOCH"
    native["timeframes"]["4h"]["structure"]["last_event"]["event_at"] = "2026-10-26T12:00:00Z"
    native["timeframes"]["4h"]["structure"]["fresh_bullish_choch_then_bos"] = False
    native["timeframes"]["4h"]["latest_closed_bar"]["close"] = 101.5
    native["timeframes"]["4h"]["previous_closed_bar"]["high"] = 102.0
    result = _assess_swing_1w_1d_4h_shadow(
        weekly=weekly, native=native, symbol="TREEUSDT", source_as_of=NOW,
    )
    assert result["status"] == "WAIT_4H_TRIGGER"
    assert result["structure_observed"] is False


def test_swing_reference_future_weekly_conflicting_daily_and_wrong_identity_fail():
    from screener_v33.spot_v4.final_qualification_evidence_v1 import (
        _assess_swing_1w_1d_4h_shadow,
    )
    for change, expected in (
        (lambda w,n: w.update(closed_bar_cutoff="2026-10-30T23:59:59Z"),
         "WAIT_1W_CAUSAL"),
        (lambda w,n: (
            n["timeframes"]["1d"]["structure"].update(
                bias="BEARISH", latest_high_label="LH", latest_low_label="LL",
                last_event={"kind": "BOS", "direction": "BEARISH"}),
            n["timeframes"]["1d"]["structure_continuation"].update(
                downside_extension_active=True, latest_swing_kind="LOW"),
            n["timeframes"]["1d"]["latest_closed_bar"].update(
                open=102.0, close=99.0),
            n["timeframes"]["1d"]["previous_closed_bar"].update(high=101.0)
        ), "WAIT_1D_CONFIRMATION"),
        (lambda w,n: n.update(symbol="WRONGUSDT"), "WAIT_NATIVE_HTF_SOURCE"),
        (lambda w,n: n["closed_bar_cutoffs"].update(
            **{"4h": "2026-10-30T23:59:59Z"}), "WAIT_4H_CAUSAL"),
    ):
        weekly, native = _swing_reference_packets()
        change(weekly, native)
        result = _assess_swing_1w_1d_4h_shadow(
            weekly=weekly, native=native, symbol="TREEUSDT", source_as_of=NOW,
        )
        assert result["status"] == expected
        assert result["structure_observed"] is False
        assert result["canonical_entry_authority"] is False


def test_swing_reference_qin_m19_preserves_exact_read_model_in_event_journal(monkeypatch):
    import scripts.spot_v4_final_qualification_v1 as m19
    entry, qualification, qin, calls = _qin_weekly_shadow_fixture(monkeypatch)
    source = qin["conditional_swing_1w"]["contexts"][0]
    assert source["reference_timeframe_alignment_v1"]["status"] == "WAIT_1W_SOURCE"
    monkeypatch.setattr(
        m19, "build_native_weekly_structure_v1",
        lambda **kw: (_ for _ in ()).throw(AssertionError("NO_DOUBLE_1W_FETCH")),
    )
    packet = m19.build_conditional_swing_1w_shadow(
        entry_policy_state=entry, qualification_state=qualification,
        qualification_evidence_state=qin, client=object(), evaluated_at=NOW,
    )
    assert len(calls) == 1
    assert packet["reused_from_qin_count"] == 1
    assert packet["fetch_count"] == 0
    observed = packet["contexts"][0]
    assert observed["reference_timeframe_alignment_v1"]["canonical_entry_authority"] is False
    records = m19._swing_1w_observation_events(packet)
    assert len(records) == 1
    assert records[0]["market_context_id"] == "MC-TREE"
    assert records[0]["reference_timeframe_alignment_v1"]["status"] == "WAIT_1W_SOURCE"
    assert records[0]["ready_mutation"] is False
