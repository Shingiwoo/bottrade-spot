from __future__ import annotations

from copy import deepcopy
import json
from hashlib import sha256
from pathlib import Path
import pytest
from research.bs_s9_holdout_validator_v1 import (
    SAFETY, LOCKED_MANIFEST_SHA, audit_files, audit_holdout
)

ROOT=Path(__file__).resolve().parents[1]
MP=ROOT/"research/fixtures/bs_s9_preregistered_holdout_20261019.json"
OP=ROOT/"research/fixtures/bs_s9_pre_registered_outcomes_20261019.json"
def fixture():
    return json.loads(MP.read_text()),json.loads(OP.read_text())
def check(m,o,sha=LOCKED_MANIFEST_SHA):
    return audit_holdout(m,o,manifest_sha256=sha)

def test_preregistered_selection_sha_commit_precedes_outcomes():
    m,o=fixture()
    assert sha256(MP.read_bytes()).hexdigest()==LOCKED_MANIFEST_SHA
    assert o["preoutcome_manifest_commit_sha"]=="b2eed30338e46322aa1798a41ecff07c32d5a8a8"
    assert o["preoutcome_protocol_commit_sha"]=="52fe1b338ff173671644b1ae0519ea25eb36fedc"
    assert check(m,o)["source_cohort"]==30

def test_all_30_distinct_symbols_and_no_original_four():
    m,o=fixture()
    assert len(m["signals"])==30
    assert len({x["symbol"] for x in m["signals"]})==30
    assert not {x["signal_id"] for x in m["signals"]} & set(m["excluded_four_s8_signal_ids"])
    assert len({x["generation_id"] for x in m["signals"]})==30

def test_outcome_counts_locked_and_no_fills_claimed():
    m,o=fixture()
    a=check(m,o)
    assert a["baseline_counts"]=={"SL_FIRST":19,"TP1_FIRST":10,"NEITHER_IN_24H":1}
    assert a["entry_reachability_counts"]=={
        "POSSIBLE_PRIOR_TO_FIRST_BARRIER":23,
        "BARRIER_BEFORE_ENTRY_REFERENCE_REACHED":7,
    }
    assert a["validation_decision"]=="NO_GO_CANONICAL_PROMOTION"
    assert a["net_expectancy"].startswith("NOT_ESTIMABLE_")

def test_three_macro_strata_are_source_labels_not_s6_coin_geometry():
    m,o=fixture()
    a=check(m,o)
    assert {x for x in a["by_original_macro_regime"]}=={
        "BTC_NEUTRAL_USDTD_RISING","BTC_NEUTRAL_USDTD_FALLING",
        "BTC_STRONG_USDTD_FALLING",
    }
    assert set(a["by_entry_mode"])=={
        "NORMAL_RETEST","REACCELERATION","SHALLOW_ACCEPTANCE",
    }

def test_no_future_data_in_24h_summary():
    m,o=fixture()
    o["rows"][0]["last_5m_close_utc"]="2026-10-20T00:00:00Z"
    with pytest.raises(ValueError,match="CANDLE_OUTSIDE_PRE_REGISTERED_24H_WINDOW"):
        check(m,o)

def test_outcomes_cannot_switch_symbol_generation_or_plan_prices():
    m,o=fixture()
    o["rows"][0]["symbol"]="FAKEUSDT"
    with pytest.raises(ValueError,match="POST_OUTCOME_PLAN_OR_STRATUM_CHANGED"):
        check(m,o)

def test_selecting_four_case_after_outcome_fails():
    m,o=fixture()
    m["signals"][0]["signal_id"]=m["excluded_four_s8_signal_ids"][0]
    with pytest.raises(ValueError,match="S8_CONTAMINATION"):
        check(m,o)

def test_manifest_digest_cannot_change_after_outcome_exposure():
    m,o=fixture()
    with pytest.raises(ValueError,match="ORIGINAL_OUTCOME_BLIND_MANIFEST_DIGEST_REQUIRED"):
        check(m,o,sha="0"*64)

def test_metadata_horizon_locked_exactly_24h():
    m,o=fixture()
    o["horizon_hours"]=48
    with pytest.raises(ValueError,match="OUTCOME_HORIZON_TF_MISMATCH"):
        check(m,o)

def test_preoutcome_source_registry_digest_mismatch_fails():
    m,o=fixture()
    o["source_registry_sha256_at_freeze"]="wrong"
    with pytest.raises(ValueError,match="ORIGINAL_REGISTRY_SNAPSHOT_CHANGED"):
        check(m,o)

def test_no_fake_canonical_winrate_or_challenger_comparison():
    m,o=fixture()
    o["challenger_run"]=True
    with pytest.raises(ValueError,match="UNSUPPORTED_PERFORMANCE_CLAIM"):
        check(m,o)

def test_cost_assumption_is_illustrative_not_verified():
    m,o=fixture()
    result=check(m,o)
    assert result["median_illustrative_cost_as_fraction_of_frozen_risk"]>0
    assert result["safety"]["actual_fills_verified"] is False
    assert result["safety"]["realized_pnl_verified"] is False

def test_barrier_hit_before_entry_reachable_not_claimed_fill():
    m,o=fixture()
    a=check(m,o)
    assert a["entry_reachability_counts"]["BARRIER_BEFORE_ENTRY_REFERENCE_REACHED"]==7
    assert a["safety"]["canonical_promotion_allowed"] is False

def test_tampered_outcome_count_rejected():
    m,o=fixture()
    o["outcome_counts"]["SL_FIRST"]=20
    with pytest.raises(ValueError,match="CANNOT_REWRITE_OUTCOME_COUNTS"):
        check(m,o)

def test_tampered_future_or_extra_candle_count_rejected():
    m,o=fixture()
    o["rows"][0]["closed_bar_count"]=288
    with pytest.raises(ValueError,match="INCOMPLETE_24H_CLOSED_WINDOW"):
        check(m,o)

def test_invalid_sample_selection_digest_rejected():
    m,o=fixture()
    m["signals"][0]["selection_key_sha256"]="notoriginal"
    with pytest.raises(ValueError,match="POST_OUTCOME_SAMPLE_SELECTION_DETECTED"):
        check(m,o)

def test_undeclared_31st_result_rejected():
    m,o=fixture()
    o["rows"].append(deepcopy(o["rows"][0]))
    with pytest.raises(ValueError,match="MISSING_OR_ADDED_OUTCOME_ROWS"):
        check(m,o)

def test_no_ready_or_paper_live_stop_authority():
    for k in ("ready_mutation","paper_mutation","telegram_mutation","be_mutation",
              "live_order_change","stop_widening","selection_uses_outcome",
              "challenger_executed","actual_fills_verified","realized_pnl_verified",
              "ready_recall_measured","missed_winners_measured",
              "canonical_promotion_allowed"):
        assert SAFETY[k] is False

def test_file_entrypoint_runs_on_frozen_commit_hashes():
    a=audit_files(MP,OP)
    assert a["baseline_counts"]["SL_FIRST"]==19
    assert a["s8_four_case_excluded"] is True
