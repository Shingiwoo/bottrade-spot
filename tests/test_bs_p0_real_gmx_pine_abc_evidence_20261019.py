"""R11/P0 real operator Pine logs A/B/C vs public Spot 15m BS source.

Snapshot contract only; actual bytes remain on isolated VPS, not committed to Git.
Does not infer universal parity or retroactively modify canonical behavior.
"""
from collections import Counter
from datetime import datetime, timezone
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import json

P=Path(__file__).resolve().parents[1]/"research/fixtures/bs_p0_real_pine_abc_gmx15m_evidence_20261019.json"

def evidence():
    return json.loads(P.read_text(encoding="utf-8"))

def normalized(r):
    return {(r["pivot_open_ms"],r["binance_close_ms"]):r for r in r}

def test_real_uploaded_hashes_pinned():
    a=evidence()
    assert a["original_pine_log_sha256"]=="3ef12e60c62fac94aa30a7e450de0f50c254a52950206668d5c14e44b8bbb7ec"
    expected={"A":"474ceaae9c02479d7b4dcbd0b30b108d85c3a11388f0a7032f3ae1a0f1e4917b",
              "B":"c0b76274bfe469219a4c72555e6d0d7d15c390d82b3253e49898818d1717b8f3",
              "C":"3ea14687678ada75148a5834cddc0324bc4a7718e61c9c17425e7b8fd7f51e91"}
    assert {k:v["raw_sha256"] for k,v in a["uploaded_logs"].items()}==expected

def test_cohort_and_immutable_source():
    a=evidence()
    assert a["symbol"]=="BINANCE:GMXUSDT"
    assert a["timeframe"]=="15m"
    assert a["source_candles_count"]==1000
    assert a["decision_cutoff_utc"]=="2026-10-15T12:42:59.164721+00:00"
    assert a["source_binance_kline_sha256"]=="cf9d714b8e08b39d680d02a52510a6403fc4c81ed1b4369833f6b7fad51ef154"

def test_exact_user_original_equals_shadow_only_a():
    r=evidence()["source_records"]
    assert r["original_pine_log_events"]==r["A_events"]
    assert len(r["A_events"])==15

def test_first_behavior_change_is_conditional_valuewhen_b():
    r=evidence()["source_records"]
    a=normalized(r["A_events"])
    b=normalized(r["B_events"])
    assert len(a)==15 and len(b)==27 and set(a)<set(b)
    changed=[(a[k]["label"],b[k]["label"]) for k in set(a)&set(b) if a[k]["label"]!=b[k]["label"]]
    assert Counter(changed)==Counter({("LH","HH"):4,("HL","LL"):1})
    assert all(Decimal(a[k]["price"])==Decimal(b[k]["price"]) for k in a)
    assert any(any(Decimal(a[k][f])!=Decimal(b[k][f]) for f in "bcde") for k in a)

def test_c_executes_everybar_findprevious_without_changing_b_observations():
    r=evidence()["source_records"]
    assert r["B_events"]==r["C_events"]
    assert len(r["C_events"])==27
    assert evidence()["B_vs_C_all_27_events_identical"] is True

def test_replay_matches_b_and_c_exact_label_price_pivot_time_and_abcde():
    r=evidence()["source_records"]
    model=normalized(r["BS_comparator_events_independently_replayed"])
    assert len(model)==27
    for name in ("B_events","C_events"):
        events=normalized(r[name])
        assert events.keys()==model.keys()
        for key in events:
            x,y=events[key],model[key]
            assert x["label"]==y["label"]
            for field in ("price","a","b","c","d","e"):
                assert Decimal(x[field])==Decimal(y[field])
    assert evidence()["C_vs_BS_all_27_labels_prices_times_a_to_e_identical"] is True

def test_replay_was_causal_to_original_ready_cutoff():
    r=evidence()["source_records"]
    cutoff=datetime.fromisoformat(evidence()["decision_cutoff_utc"])
    for name in ("A_events","B_events","C_events"):
        for e in r[name]:
            pivot=int(e["pivot_open_ms"]); end=int(e["binance_close_ms"])
            assert int(e["confirm_close_ms"])-end==1
            assert int(e["confirm_close_ms"])-pivot==6*15*60*1000
            assert int(e["confirm_index"])-int(e["pivot_index"])==5
            assert datetime.fromtimestamp(end/1000,timezone.utc)<=cutoff

def test_no_trade_logic_and_no_overclaim():
    a=evidence()
    assert a["live_script_runs_unverified_by_reviewer"] is True
    assert a["independent_multi_symbol_holdout"] is False
    assert a["production_change"] is False
    assert a["no_trade_outcomes_read"] is True
    assert a["compiler_warning_statement_C_no_warning_reported_by_user_not_independently_observed"] is True
    assert a["source_records"]["original_pine_log_events"]
