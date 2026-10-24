from spot_v4_web.candidate_reconciliation import _apply_primary4_selection


def q(
    qualification_status,
    *,
    execution_state=None,
    execution_gate=None,
    reason_codes=None,
    qualification_pass=False,
    entry_policy_status="ENTRYABLE_RESEARCH_CANDIDATE",
    lane="FAST",
    inside_active_resistance=False,
    anti_chase_state="NOT_EVALUATED",
):
    return {
        "status": "EXACT_CURRENT_M19_QUALIFICATION",
        "qualification_status": qualification_status,
        "qualification_pass": qualification_pass,
        "entry_policy_status": entry_policy_status,
        "lane": lane,
        "inside_active_resistance": inside_active_resistance,
        "anti_chase_state": anti_chase_state,
        "reason_codes": list(reason_codes or []),
        "entry_execution_readiness": {
            "state": execution_state,
            "gate_pass": execution_gate,
        },
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def row(symbol, *, qualification=None, canonical_ready=False, disposition="WATCH_BUILDING",
        pure_rank=50, fresh_rank=None, extension_flag=None):
    sources = ["PURE_BS"]
    if fresh_rank is not None:
        sources.append("FRESH_ROTATION")
    return {
        "symbol": symbol,
        "opportunity_id": f"UO-{symbol}",
        "identity_quality": "EXACT_OPPORTUNITY",
        "current_disposition": "PRIORITY_NOW" if canonical_ready else disposition,
        "canonical_ready": canonical_ready,
        "extension_flag": extension_flag,
        "current_qualification": qualification or {
            "status": "UNAVAILABLE_EXACT_CURRENT_M19",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        },
        "source_membership": sources,
        "pure_bs_rank": pure_rank,
        "fresh_rotation_rank": fresh_rank,
        "market_rank": None,
    }


def test_generic_watch_and_phase5_wait_do_not_fill_primary4():
    rows = [
        row("GENERIC"),
        row("PHASE5", qualification=q(
            "WAIT_ENTRY_POLICY",
            execution_state="EXECUTION_READY_REACCELERATION",
            execution_gate=True,
            reason_codes=["PHASE5_NOT_ENTRYABLE"],
            qualification_pass=False,
            entry_policy_status="WAIT_RETEST",
            lane=None,
        )),
    ]
    result = _apply_primary4_selection(rows)
    assert result["selected"] == []
    assert all(x["primary4_tradeability_state"] == "WATCH" for x in rows)
    assert rows[0]["exclusion_reason"] == "EXCLUDED_PRIMARY4_QUALIFICATION_UNAVAILABLE"
    assert rows[1]["exclusion_reason"] == "EXCLUDED_PRIMARY4_ENTRY_POLICY_NOT_ENTRYABLE"


def test_structural_reset_bearish_and_active_resistance_are_not_now():
    rows = [
        row("RESET", qualification=q(
            "WAIT_EXECUTION_READINESS",
            execution_state="WAIT_15M_STRUCTURE_RESET",
            execution_gate=False,
            reason_codes=["WAIT_15M_STRUCTURE_RESET"],
        )),
        row("BEAR", qualification=q(
            "WAIT_EXECUTION_READINESS",
            execution_state="WAIT_5M_BEARISH_STRUCTURE",
            execution_gate=False,
            reason_codes=["WAIT_5M_BEARISH_STRUCTURE"],
        )),
        row("RESIST", qualification=q(
            "WAIT_ACTIVE_RESISTANCE",
            execution_state="EXECUTION_READY_NORMAL_RETEST",
            execution_gate=True,
            reason_codes=["WAIT_INSIDE_ACTIVE_RESISTANCE"],
            inside_active_resistance=True,
        )),
    ]
    result = _apply_primary4_selection(rows)
    assert result["selected"] == []
    assert [x["primary4_tradeability_state"] for x in rows] == ["NOT_NOW", "NOT_NOW", "NOT_NOW"]
    assert rows[0]["exclusion_reason"] == "EXCLUDED_PRIMARY4_STRUCTURAL_RESET"
    assert rows[1]["exclusion_reason"] == "EXCLUDED_PRIMARY4_BEARISH_STRUCTURE"
    assert rows[2]["exclusion_reason"] == "EXCLUDED_PRIMARY4_ACTIVE_RESISTANCE"


def test_only_exact_m19_qualified_or_reclaim_pending_fill_slots_and_empty_slots_remain():
    rows = [
        row("QUALIFIED", qualification=q(
            "QUALIFIED_RESEARCH_CANDIDATE",
            execution_state="EXECUTION_READY_NORMAL_RETEST",
            execution_gate=True,
            reason_codes=["PHASE5_ENTRYABLE"],
            qualification_pass=True,
        )),
        row("RECLAIM", qualification=q(
            "WAIT_EXECUTION_READINESS",
            execution_state="WAIT_5M_RECLAIM_OR_HL",
            execution_gate=False,
            reason_codes=["WAIT_5M_RECLAIM_OR_HL"],
        )),
        row("WATCH"),
        row("RESET", qualification=q(
            "WAIT_EXECUTION_READINESS",
            execution_state="WAIT_15M_STRUCTURE_RESET",
            execution_gate=False,
            reason_codes=["WAIT_15M_STRUCTURE_RESET"],
        )),
    ]
    result = _apply_primary4_selection(rows)
    assert [x["symbol"] for x in result["selected"]] == ["QUALIFIED", "RECLAIM"]
    assert [x["tradeability_state"] for x in result["slots"][:2]] == ["NEAR_ENTRY", "REENTRY"]
    assert [x["state"] for x in result["slots"][2:]] == ["EMPTY", "EMPTY"]
    assert all(x["reason"] == "NO_QUALIFIED_CURRENT_CANDIDATE" for x in result["slots"][2:])


def test_tradeability_tier_precedes_discovery_rank_and_no_weak_padding():
    rows = [
        row("READY", canonical_ready=True, pure_rank=99),
        row("QUALIFIED", qualification=q(
            "QUALIFIED_RESEARCH_CANDIDATE",
            execution_state="EXECUTION_READY_NORMAL_RETEST",
            execution_gate=True,
            reason_codes=["PHASE5_ENTRYABLE"],
            qualification_pass=True,
        ), pure_rank=90),
        row("RECLAIM5", qualification=q(
            "WAIT_EXECUTION_READINESS",
            execution_state="WAIT_5M_RECLAIM_OR_HL",
            execution_gate=False,
            reason_codes=["WAIT_5M_RECLAIM_OR_HL"],
        ), pure_rank=80),
        row("RECLAIM15", qualification=q(
            "WAIT_EXECUTION_READINESS",
            execution_state="WAIT_15M_RECLAIM",
            execution_gate=False,
            reason_codes=["WAIT_15M_RECLAIM"],
        ), pure_rank=1, fresh_rank=1),
        row("HYPE", pure_rank=1, fresh_rank=1),
    ]
    result = _apply_primary4_selection(rows)
    assert [x["symbol"] for x in result["selected"]] == [
        "READY", "QUALIFIED", "RECLAIM5", "RECLAIM15"
    ]
    hype = next(x for x in rows if x["symbol"] == "HYPE")
    assert hype["included_in_primary_4"] is False
    assert hype["primary4_tradeability_state"] == "WATCH"
    assert hype["exclusion_reason"] == "EXCLUDED_PRIMARY4_QUALIFICATION_UNAVAILABLE"


def test_captured_or_chase_never_fills_primary4():
    rows = [
        row("EXTENDED", disposition="CAPTURED_BUT_EXTENDED", extension_flag="HIGH_24H_EXTENSION"),
        row("CHASE", qualification=q(
            "WAIT_ANTI_CHASE",
            execution_state="EXECUTION_READY_REACCELERATION",
            execution_gate=True,
            reason_codes=["ANTI_CHASE_REBASE_REQUIRED"],
            anti_chase_state="CHASE_PREMIUM_WITHOUT_REBASE",
        )),
    ]
    result = _apply_primary4_selection(rows)
    assert result["selected"] == []
    assert rows[0]["primary4_tradeability_state"] == "CAPTURED"
    assert rows[1]["primary4_tradeability_state"] == "CAPTURED"
    assert rows[0]["exclusion_reason"] == "EXCLUDED_PRIMARY4_CAPTURED_EXTENDED"
    assert rows[1]["exclusion_reason"] == "EXCLUDED_PRIMARY4_ANTI_CHASE"
