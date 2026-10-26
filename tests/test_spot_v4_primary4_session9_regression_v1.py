"""Sesi 9 — Primary-4 regression-only contract.

No selector redesign. These cases lock the already deployed tradeability-first
contract: READY > qualified near-entry > reclaim reentry, no weak padding, and
discovery/history/stale/extended evidence cannot fill slots by rank alone.
"""

from spot_v4_web.candidate_reconciliation import _apply_primary4_selection


def qualification(
    status,
    *,
    entry_policy="ENTRYABLE_RESEARCH_CANDIDATE",
    lane="FAST",
    passed=False,
    execution_state=None,
    execution_gate=None,
    reasons=(),
    anti_chase="NOT_EVALUATED",
    inside_resistance=False,
):
    return {
        "status": "EXACT_CURRENT_M19_QUALIFICATION",
        "qualification_status": status,
        "qualification_pass": passed,
        "entry_policy_status": entry_policy,
        "lane": lane,
        "inside_active_resistance": inside_resistance,
        "anti_chase_state": anti_chase,
        "reason_codes": list(reasons),
        "entry_execution_readiness": {
            "state": execution_state,
            "gate_pass": execution_gate,
        },
        "decision_authority": "NONE",
        "execution_effect": "NONE",
    }


def candidate(
    symbol,
    *,
    disposition="WATCH_BUILDING",
    canonical_ready=False,
    current_qualification=None,
    pure_rank=50,
    fresh_rank=None,
    market_rank=None,
    opportunity=True,
    extension_flag=None,
):
    sources = ["PURE_BS"]
    if fresh_rank is not None:
        sources.append("FRESH_ROTATION")
    return {
        "symbol": symbol,
        "opportunity_id": f"UO-{symbol}" if opportunity else None,
        "identity_quality": "EXACT_OPPORTUNITY" if opportunity else "SYMBOL_ONLY",
        "current_disposition": disposition,
        "canonical_ready": canonical_ready,
        "extension_flag": extension_flag,
        "current_qualification": current_qualification or {
            "status": "UNAVAILABLE_EXACT_CURRENT_M19",
            "decision_authority": "NONE",
            "execution_effect": "NONE",
        },
        "source_membership": sources,
        "pure_bs_rank": pure_rank,
        "fresh_rotation_rank": fresh_rank,
        "market_rank": market_rank,
    }


def test_session9_only_ready_qualified_near_and_reentry_are_eligible():
    rows = [
        # Worst discovery rank but canonical current READY: must remain first.
        candidate("READY", canonical_ready=True, disposition="PRIORITY_NOW", pure_rank=99),
        candidate(
            "NEAR",
            pure_rank=90,
            current_qualification=qualification(
                "QUALIFIED_RESEARCH_CANDIDATE",
                passed=True,
                execution_state="EXECUTION_READY_NORMAL_RETEST",
                execution_gate=True,
                reasons=("PHASE5_ENTRYABLE",),
            ),
        ),
        candidate(
            "REENTRY",
            pure_rank=80,
            current_qualification=qualification(
                "WAIT_EXECUTION_READINESS",
                execution_state="WAIT_5M_RECLAIM_OR_HL",
                execution_gate=False,
                reasons=("WAIT_5M_RECLAIM_OR_HL",),
            ),
        ),
        # Rank/pump cannot outrank actual tradeability.
        candidate("GENERIC_WATCH", pure_rank=1, fresh_rank=1, market_rank=1),
        candidate("HISTORY", disposition="HISTORY_ONLY", pure_rank=1, fresh_rank=1),
        candidate("STALE", disposition="STALE_OR_SUPERSEDED", pure_rank=1, fresh_rank=1),
        candidate(
            "EXTENDED",
            disposition="CAPTURED_BUT_EXTENDED",
            extension_flag="HIGH_24H_EXTENSION",
            pure_rank=1,
            fresh_rank=1,
            market_rank=1,
        ),
        candidate("SYMBOL_ONLY", opportunity=False, pure_rank=1, fresh_rank=1),
    ]

    result = _apply_primary4_selection(rows)

    assert [x["symbol"] for x in result["selected"]] == ["READY", "NEAR", "REENTRY"]
    assert [x["tradeability_state"] for x in result["slots"][:3]] == [
        "READY",
        "NEAR_ENTRY",
        "REENTRY",
    ]
    assert result["slots"][3]["state"] == "EMPTY"
    assert result["slots"][3]["reason"] == "NO_QUALIFIED_CURRENT_CANDIDATE"

    excluded = {x["symbol"]: x for x in rows if not x["included_in_primary_4"]}
    assert excluded["GENERIC_WATCH"]["primary4_tradeability_state"] == "WATCH"
    assert excluded["HISTORY"]["primary4_tradeability_state"] == "NOT_NOW"
    assert excluded["STALE"]["primary4_tradeability_state"] == "NOT_NOW"
    assert excluded["EXTENDED"]["primary4_tradeability_state"] == "CAPTURED"
    assert excluded["SYMBOL_ONLY"]["primary4_tradeability_state"] == "WATCH"
    assert all(x["exclusion_reason"] for x in excluded.values())


def test_session9_zero_of_four_is_valid_and_never_weak_padded():
    rows = [
        candidate("WATCH_RANK1", pure_rank=1, fresh_rank=1, market_rank=1),
        candidate("HISTORY_RANK1", disposition="HISTORY_ONLY", pure_rank=1, fresh_rank=1),
        candidate("STALE_RANK1", disposition="STALE_OR_SUPERSEDED", pure_rank=1, fresh_rank=1),
        candidate(
            "EXTENDED_RANK1",
            disposition="CAPTURED_BUT_EXTENDED",
            extension_flag="HIGH_24H_EXTENSION",
            pure_rank=1,
            fresh_rank=1,
            market_rank=1,
        ),
        candidate(
            "WAIT_POLICY",
            current_qualification=qualification(
                "WAIT_ENTRY_POLICY",
                entry_policy="WAIT_RETEST",
                lane=None,
                execution_state="EXECUTION_READY_REACCELERATION",
                execution_gate=True,
                reasons=("PHASE5_NOT_ENTRYABLE",),
            ),
            pure_rank=1,
        ),
    ]

    result = _apply_primary4_selection(rows)

    assert result["selected"] == []
    assert result["eligible_count"] == 0
    assert len(result["slots"]) == 4
    assert all(slot["state"] == "EMPTY" for slot in result["slots"])
    assert all(slot["reason"] == "NO_QUALIFIED_CURRENT_CANDIDATE" for slot in result["slots"])
    assert all(row["included_in_primary_4"] is False for row in rows)
    assert all(row["exclusion_reason"] for row in rows)


def test_session9_unavailable_or_generic_wait_cannot_be_promoted_by_sources():
    rows = [
        candidate("PURE_ONLY", pure_rank=1),
        candidate("FAST_ONLY", pure_rank=1, fresh_rank=1),
        candidate(
            "M19_UNAVAILABLE",
            current_qualification={
                "status": "UNAVAILABLE_EXACT_CURRENT_M19",
                "reason": "EXACT_CURRENT_M14_M19_IDENTITY_OR_CAUSALITY_FAILED",
                "decision_authority": "NONE",
                "execution_effect": "NONE",
            },
            pure_rank=1,
            fresh_rank=1,
        ),
        candidate(
            "M19_NO_GEN_WAIT",
            current_qualification={
                "status": "EXACT_CURRENT_M19_WAIT_NO_ACTIVE_GENERATION",
                "qualification_status": "WAIT_ENTRY_POLICY",
                "qualification_pass": False,
                "entry_policy_status": "WAIT_REQUALIFICATION",
                "generation_id": None,
                "decision_authority": "NONE",
                "execution_effect": "NONE",
            },
            pure_rank=1,
            fresh_rank=1,
        ),
    ]

    result = _apply_primary4_selection(rows)

    assert result["eligible_count"] == 0
    assert result["selected"] == []
    assert all(row["primary4_tradeability_state"] == "WATCH" for row in rows)
    assert all(row["included_in_primary_4"] is False for row in rows)


def test_session9_extended_high_rank_never_displaces_lower_rank_valid_tradeability():
    rows = [
        candidate(
            "PUMP_RANK1",
            disposition="CAPTURED_BUT_EXTENDED",
            extension_flag="HIGH_24H_EXTENSION",
            pure_rank=1,
            fresh_rank=1,
            market_rank=1,
        ),
        candidate(
            "VALID_NEAR_RANK99",
            pure_rank=99,
            current_qualification=qualification(
                "QUALIFIED_RESEARCH_CANDIDATE",
                passed=True,
                execution_state="EXECUTION_READY_NORMAL_RETEST",
                execution_gate=True,
                reasons=("PHASE5_ENTRYABLE",),
            ),
        ),
    ]

    result = _apply_primary4_selection(rows)

    assert [x["symbol"] for x in result["selected"]] == ["VALID_NEAR_RANK99"]
    assert rows[0]["included_in_primary_4"] is False
    assert rows[0]["primary4_tradeability_state"] == "CAPTURED"
    assert rows[1]["primary4_tradeability_state"] == "NEAR_ENTRY"
