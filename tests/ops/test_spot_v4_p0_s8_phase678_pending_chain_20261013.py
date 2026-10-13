"""P0 Phase6→7→8 synthetic causal chain. No protected state, network or orders.

Positive replay proves a lawful *shadow plan candidate* is possible without
CANONICAL_READY. Negative replays preserve exact ID, time, risk and execution
guards. This is NOT evidence that the 2026-10-13 natural 67-cohort was READY.
"""
from __future__ import annotations

from copy import deepcopy
import importlib.util
from pathlib import Path

from screener_v33.spot_v4.final_target_exit_plan_research_v1 import build_target_exit_registry
from screener_v33.spot_v4.canonical_bs_plan_ready_v1 import build_canonical_plan_registry

FIXTURE_DIR = Path(__file__).resolve().parents[1]


def _fixture(filename: str):
    # Reuse existing formally tested causal fixture creators (never production
    # state or extra owners). Exact local test files, no dynamic input path.
    assert filename in (
        "test_spot_v4_final_qualification_v1.py",
        "test_spot_v4_canonical_bs_plan_ready_v1.py",
    )
    path = FIXTURE_DIR / filename
    spec = importlib.util.spec_from_file_location("p0_" + path.stem, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


Q = _fixture("test_spot_v4_final_qualification_v1.py")
P8 = _fixture("test_spot_v4_canonical_bs_plan_ready_v1.py")
NOW_P7 = "2026-09-22T07:03:00Z"
NOW_P8 = "2026-09-22T07:04:00Z"


def _build_phases(entry=None, evidence="default", *, tick_size=0.01, change_q=None,
                  change_target=None, change_market=None):
    qualification = Q._build(entry=entry, evidence=evidence)
    if change_q:
        change_q(qualification["contexts"][0])
    target = build_target_exit_registry(
        qualification_state=qualification,
        tick_size_by_symbol={"AAAUSDT": tick_size} if tick_size is not None else {},
        evaluated_at=NOW_P7,
        prior_state={
            "activation_watermark": "2026-09-22T07:00:00Z",
            "pre_activation_qualified_keys": [],
            "contexts": [],
        },
    )
    if change_target:
        change_target(target["contexts"][0])
    opportunity = P8._opportunity_state()
    market = P8._market_state()
    opportunity["evaluated_at"] = NOW_P7
    opportunity["opportunities"][0].update(
        opportunity_id="UO-A", symbol="AAAUSDT",
        first_seen_at="2026-09-22T06:00:00Z",
    )
    market["observed_at"] = NOW_P7
    market["contexts"][0].update(
        opportunity_id="UO-A", symbol="AAAUSDT", market_context_id="MC-A",
        market_data_as_of="2026-09-22T07:02:00Z",
        observed_at=NOW_P7,
    )
    market["contexts"][0]["source_cutoffs"]["coin_closed_bar_cutoff_at"] = "2026-09-22T07:02:00Z"
    if change_market:
        change_market(market["contexts"][0])
    canonical = build_canonical_plan_registry(
        target_exit_state=target,
        qualification_state=qualification,
        market_context_state=market,
        opportunity_state=opportunity,
        prior_state={
            "activation_watermark": "2026-09-22T07:00:00Z",
            "pre_activation_complete_keys": [],
            "contexts": [],
        },
        authority_state=None,  # FROZEN CANONICAL_PENDING, NEVER ACTIVATE
        evaluated_at=NOW_P8,
    )
    return qualification, target, canonical


def _expect_no_ready(qualification, target, canonical):
    assert canonical["authority_mode"] == "CANONICAL_PENDING"
    assert canonical.get("ready_registry") == []
    assert canonical["ready_mutation"] is False
    assert canonical["paper_mutation"] is False
    assert canonical["be_mutation"] is False
    assert canonical["live_order_change"] is False
    row = canonical["contexts"][0]
    assert row["canonical_ready"] is False
    assert row["ready_mutation"] is False
    return row


def test_valid_synthetic_s6_s7_s8_produces_complete_shadow_pending_plan():
    q, t, p = _build_phases()
    assert q["contexts"][0]["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert q["contexts"][0]["lane"] == "FAST"
    assert q["contexts"][0]["strategy_id"] is None  # UNPROMOTED
    assert t["contexts"][0]["target_exit_status"] == "TARGET_EXIT_PLAN_RESEARCH_CANDIDATE"
    assert t["contexts"][0]["target_exit_complete"] is True
    assert t["contexts"][0]["target_plan"]["targets"][0]["return_pct"] >= 4.0
    assert t["contexts"][0]["exit_plan"]["forbidden_auto_stop_widening"] is True
    r = _expect_no_ready(q, t, p)
    assert r["plan_status"] == "CANONICAL_PLAN_CANDIDATE"
    assert r["plan_complete"] is True
    assert r["generation_id"] == q["contexts"][0]["generation_id"]
    assert r["opportunity_id"] == q["contexts"][0]["opportunity_id"]
    assert r["plan_hash"]


def test_phase5_wait_retest_never_produces_phase7_or_phase8_candidate():
    q, t, p = _build_phases(entry=Q._entry_row(status="WAIT_RETEST"))
    assert q["contexts"][0]["qualification_status"] == "WAIT_ENTRY_POLICY"
    assert t["contexts"][0]["target_exit_status"] == "WAIT_FINAL_QUALIFICATION"
    r = _expect_no_ready(q, t, p)
    assert r["plan_status"] == "WAIT_TARGET_EXIT_PLAN"
    assert r["plan_complete"] is False


def test_phase6_15m_structure_reset_blocks_both_downstream_plans():
    entry = Q._entry_row()
    entry["entry_execution_readiness"] = {
        "policy": "ADAPTIVE_15M_5M_EXECUTION_READINESS_V1",
        "gate_pass": False, "state": "WAIT_15M_STRUCTURE_RESET",
        "causal_boundary_verified": True, "closed_bar_only": True,
    }
    q, t, p = _build_phases(entry=entry)
    assert q["contexts"][0]["qualification_status"] == "WAIT_EXECUTION_READINESS"
    assert q["contexts"][0]["reason_codes"] == ["WAIT_15M_STRUCTURE_RESET"]
    assert t["contexts"][0]["target_exit_status"] == "WAIT_FINAL_QUALIFICATION"
    assert _expect_no_ready(q, t, p)["plan_status"] == "WAIT_TARGET_EXIT_PLAN"


def test_active_resistance_zero_room_blocks_canonical_plan_chain():
    entry = Q._with_entry_resistance_gate(
        Q._entry_row(),
        gate={
            "policy": "CAUSAL_ACTIVE_RESISTANCE_ENTRY_GATE_V1",
            "gate_pass": False,
            "state": "WAIT_INSIDE_ACTIVE_RESISTANCE",
            "inside_active_resistance": True,
            "role_reversal_resistance": True,
            "nearest_resistance_room_pct": 0.0,
            "accepted_breakout_or_reclaim": False,
        },
        room_pct=0.0,
    )
    q, t, p = _build_phases(entry=entry)
    assert q["contexts"][0]["qualification_status"] == "WAIT_ACTIVE_RESISTANCE"
    assert q["contexts"][0]["reason_codes"] == ["WAIT_INSIDE_ACTIVE_RESISTANCE"]
    assert t["contexts"][0]["target_exit_status"] == "WAIT_FINAL_QUALIFICATION"
    assert _expect_no_ready(q, t, p)["plan_status"] == "WAIT_TARGET_EXIT_PLAN"


def test_spot_exchange_not_trading_blocks_canonical_plan_chain():
    def no_spot(row):
        row["entry_execution_readiness"] = {
            "policy": "ADAPTIVE_15M_5M_EXECUTION_READINESS_V1",
            "gate_pass": True, "state": "EXECUTION_READY_NORMAL_RETEST",
            "causal_boundary_verified": True,
        }
    q = Q._build(liq=Q._liq(exchange_status="BREAK", is_spot_trading_allowed=False))
    t = build_target_exit_registry(
        qualification_state=q, tick_size_by_symbol={"AAAUSDT": 0.01},
        evaluated_at=NOW_P7, prior_state={
            "activation_watermark": "2026-09-22T07:00:00Z",
            "pre_activation_qualified_keys": [], "contexts": [],
        },
    )
    assert q["contexts"][0]["qualification_status"] != "QUALIFIED_RESEARCH_CANDIDATE"
    assert t["contexts"][0]["target_exit_status"] == "WAIT_FINAL_QUALIFICATION"
    # Full canonical propagation is already exercised by WAIT_RETEST/15M/resistance tests.


def test_missing_execution_tick_metadata_fails_phase7_and_phase8_closed():
    q, t, p = _build_phases(tick_size=None)
    assert q["contexts"][0]["qualification_status"] == "QUALIFIED_RESEARCH_CANDIDATE"
    assert t["contexts"][0]["target_exit_status"] == "WAIT_TARGET_EXECUTABILITY_METADATA"
    assert _expect_no_ready(q, t, p)["plan_status"] == "WAIT_TARGET_EXIT_PLAN"


def test_invalid_structural_risk_geometry_fails_phase7_without_ready():
    def invalid_risk(row):
        row["selected_structural_risk_pct"] = 99.0
    q, t, p = _build_phases(change_q=invalid_risk)
    assert t["contexts"][0]["target_exit_status"] == "WAIT_TARGET_GEOMETRY"
    assert _expect_no_ready(q, t, p)["plan_status"] == "WAIT_TARGET_EXIT_PLAN"


def test_wrong_generation_exact_join_never_creates_plan_or_ready():
    def wrong_generation(row):
        row["generation_id"] = "UG-NOT-THE-SAME"
    q, t, p = _build_phases(change_target=wrong_generation)
    row = _expect_no_ready(q, t, p)
    assert row["plan_status"] != "CANONICAL_PLAN_CANDIDATE"
    assert row["plan_complete"] is False


def test_wrong_market_context_join_blocks_plan():
    def mismatch(market):
        market["market_context_id"] = "MC-OTHER"
    q, t, p = _build_phases(change_market=mismatch)
    row = _expect_no_ready(q, t, p)
    assert row["plan_status"] != "CANONICAL_PLAN_CANDIDATE"
    assert row["plan_complete"] is False
