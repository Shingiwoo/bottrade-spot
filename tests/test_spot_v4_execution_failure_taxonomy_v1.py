from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_execution_failure_taxonomy_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_execution_failure_taxonomy_v1_tested", SCRIPT)
assert SPEC is not None and SPEC.loader is not None
MOD = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = MOD
SPEC.loader.exec_module(MOD)


def _direction_report():
    clean = [
        ["15M_OPPOSING_VOLUME_NOT_CONTRACTING", "1H_BULL_VOLUME_NOT_REACCELERATING"],
        ["15M_OPPOSING_VOLUME_NOT_CONTRACTING", "1H_THREE_BAR_MOMENTUM_NON_POSITIVE"],
        ["1H_BULL_VOLUME_NOT_REACCELERATING", "1H_THREE_BAR_MOMENTUM_NON_POSITIVE"],
        ["1H_BULL_VOLUME_NOT_REACCELERATING", "4H_BULL_VOLUME_NOT_REACCELERATING"],
        ["1H_THREE_BAR_MOMENTUM_NON_POSITIVE", "4H_BULL_VOLUME_NOT_REACCELERATING"],
    ]
    rules = [
        {
            "rule": rule,
            "rule_type": "PAIR_CONJUNCTION",
            "direction_failure_rejected": 1,
            "winner_false_rejected": 0,
            "zero_winner_false_reject": True,
        }
        for rule in clean
    ]
    for i in range(10):
        rules.append({
            "rule": [f"X{i}"],
            "rule_type": "SINGLE_FLAG",
            "direction_failure_rejected": 2,
            "winner_false_rejected": 1,
            "zero_winner_false_reject": False,
        })
    return {
        "model": MOD.DIRECTION_MODEL,
        "primary_cohort_freeze": {"exact_match": True},
        "summary": dict(MOD.EXPECTED_DIRECTION_SUMMARY),
        "candidate_rules": rules,
    }


def _base_row(signal_id, classification, *, partial=False, tp1_hit=False, timing=True):
    reason = ["STOP_FIRST", "PARTIAL_POST_STOP_RECOVERY"] if partial else ["STOP_FIRST", "ORIGINAL_TP1_REACHED_AFTER_STOP"]
    probes = {}
    if timing:
        probes["1m"] = {
            "accepted_at": "2026-08-14T00:00:00+00:00",
            "lead_vs_rc1_ready_minutes": 30.0,
            "entry_improvement_vs_rc1_pct": 1.5,
            "close": 98.5,
        }
    return {
        "symbol": signal_id.split("-")[-1][:4] + "USDT",
        "signal_id": signal_id,
        "snapshot_id": "P4F-" + signal_id[-6:],
        "generation_id": "SG-" + signal_id[-6:],
        "baseline": {
            "ready_at": "2026-08-14T00:30:00+00:00",
            "entry_reference": 100.0,
            "invalid_below": 98.0,
            "canonical_tp1": 104.0,
            "event_at": "2026-08-14T01:00:00+00:00",
        },
        "structure_anchor": {
            "state": "V4_WATCH",
            "trigger_at": "2026-08-14T00:20:00+00:00",
        },
        "ema13_hold4_timing_probe": probes,
        "post_stop_direction_probe": {
            "window_complete": True,
            "observed_until": "2026-08-16T01:00:00+00:00",
            "original_tp1_hit_after_stop": tp1_hit,
            "original_tp1_hit_after_stop_at": "2026-08-14T05:00:00+00:00" if tp1_hit else None,
            "max_high_pct_from_rc1_entry_after_stop": 4.5 if tp1_hit else 2.4,
        },
        "classification": {
            "classification": classification,
            "reason_codes": reason,
        },
    }


def test_contract_is_research_only():
    assert MOD.EXECUTION_EFFECT == "NONE"
    assert MOD.STRATEGY_CHANGE == "NO"
    assert MOD.COHORT_RESET == "NO"
    assert MOD.LIVE_ORDER_CHANGE == "NO"
    assert MOD.PRODUCTION_GATE_CHANGE == "NO"


def test_frozen_direction_report_requires_exact_clean_rules():
    result = MOD.validate_frozen_direction_report(_direction_report())
    assert result["validated"] is True
    assert result["candidate_rule_count"] == 15
    assert result["clean_rule_count"] == 5


def test_theta_holdout_uses_frozen_rules_without_refit():
    theta = {
        "signal_id": MOD.THETA_SIGNAL_ID,
        "symbol": "THETAUSDT",
        "flags": ["15M_OPPOSING_VOLUME_NOT_CONTRACTING", "1H_BULL_VOLUME_NOT_REACCELERATING"],
    }
    out = MOD.evaluate_theta_holdout(theta, _direction_report())
    assert out["caught_by_any_frozen_clean_rule"] is True
    assert out["frozen_clean_rule_hit_count"] == 1
    assert out["rules_refit_with_theta"] is False


def test_theta_holdout_can_fail_all_clean_rules_without_refit():
    theta = {"signal_id": MOD.THETA_SIGNAL_ID, "symbol": "THETAUSDT", "flags": []}
    out = MOD.evaluate_theta_holdout(theta, _direction_report())
    assert out["caught_by_any_frozen_clean_rule"] is False
    assert out["holdout_verdict"] == "THETA_HOLDOUT_NOT_CAUGHT_BY_FROZEN_CLEAN_RULES"


def test_taxonomy_repair_with_timing_is_descriptive_not_causal():
    row = _base_row("V4R1-repair01", MOD.REPAIR_CLASS, tp1_hit=True, timing=True)
    out = MOD.taxonomy_row(row, source_class=MOD.REPAIR_CLASS)
    assert out["failure_mode"] == "TARGET_RECOVERY_AFTER_STOP_WITH_EARLIER_TIMING_EVIDENCE"
    assert out["post_stop"]["minutes_stop_to_original_tp1"] == 240.0
    assert out["causal_claim"] == "NONE"
    assert out["fast_entry_policy_resurrected"] is False


def test_taxonomy_partial_recovery_stays_separate_from_confirmed_repair():
    sid = next(iter(MOD.MATURE_PARTIAL_SIGNAL_IDS))
    row = _base_row(sid, MOD.UNRESOLVED_CLASS, partial=True, tp1_hit=False, timing=False)
    out = MOD.taxonomy_row(row, source_class="MATURE_PARTIAL_RECOVERY")
    assert out["failure_mode"] == "PARTIAL_RECOVERY_NO_CONFIRMED_TIMING_REPAIR"
    assert "MATURE_PARTIAL_RECOVERY_2PCT_PLUS" in out["evidence_flags"]
    assert out["post_stop"]["original_tp1_hit_after_stop"] is False


def test_select_taxonomy_rows_requires_six_repairs_and_three_exact_partials():
    repairs = [
        _base_row(f"V4R1-repair{i}", MOD.REPAIR_CLASS, tp1_hit=True, timing=(i % 2 == 0))
        for i in range(6)
    ]
    entry = {"model": MOD.ENTRY_MODEL, "rows": repairs}
    refresh = {
        "model": MOD.ENTRY_MODEL,
        "rows": [
            _base_row(sid, MOD.UNRESOLVED_CLASS, partial=True, timing=True)
            for sid in MOD.MATURE_PARTIAL_SIGNAL_IDS
        ],
    }
    rows, freeze = MOD.select_execution_taxonomy_rows(entry, refresh)
    assert len(rows) == 9
    assert freeze["original_repair_count"] == 6
    assert freeze["mature_partial_recovery_count"] == 3
    assert freeze["exact_count_match"] is True


def test_geometry_metrics_do_not_claim_geometry_cause():
    row = _base_row("V4R1-repairx", MOD.REPAIR_CLASS, tp1_hit=True)
    geo = MOD._geometry_metrics(row)
    assert geo["risk_pct"] == 2.0
    assert geo["tp1_distance_pct"] == 4.0
    assert geo["rr_tp1"] == 2.0
    assert geo["geometry_cause_proven"] is False
