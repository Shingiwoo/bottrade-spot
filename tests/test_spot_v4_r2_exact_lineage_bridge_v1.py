from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
P = ROOT / "scripts" / "spot_v4_r2_exact_lineage_bridge_v1.py"
spec = importlib.util.spec_from_file_location("r2_lineage", P)
assert spec and spec.loader
M = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = M
spec.loader.exec_module(M)


def origin(first="2026-09-28T10:00:00Z", last="2026-09-28T16:00:00Z"):
    return {
        "origin_event_id": "ORIGIN-1",
        "symbol": "AAAUSDT",
        "origin_strategy_matches": ["FAST_BREAKOUT"],
        "origin_strategy_first_seen_at": first,
        "origin_strategy_last_valid_at": last,
        "source_snapshot_id": "SNAP-1",
        "source_snapshot_sha256": "a" * 64,
    }


def opportunity(observed="2026-09-28T10:00:00Z"):
    return {
        "opportunity_id": "UO-1",
        "symbol": "AAAUSDT",
        "source_class": "FRESH_ROTATION_ONLY",
        "source_provenance": [
            {
                "source": "FRESH_ROTATION",
                "observed_at": observed,
                "native_first_seen_at": observed,
                "active": True,
            }
        ],
    }


def generation(started="2026-09-28T10:05:00Z"):
    return {
        "opportunity_id": "UO-1",
        "symbol": "AAAUSDT",
        "market_context_id": "MC-1",
        "generation_seq": 1,
        "generation": {
            "generation_id": "UG-1",
            "generation_seq": 1,
            "started_at": started,
            "parent_generation_id": None,
            "status": "ACTIVE_RESEARCH",
        },
    }


def market():
    return {
        "opportunity_id": "UO-1",
        "symbol": "AAAUSDT",
        "market_context_id": "MC-1",
        "observed_at": "2026-09-28T10:06:00Z",
        "market_data_as_of": "2026-09-28T10:06:00Z",
        "context_complete": True,
    }


def qualification():
    return {
        "opportunity_id": "UO-1",
        "symbol": "AAAUSDT",
        "market_context_id": "MC-1",
        "generation_id": "UG-1",
        "entry_policy_id": "EP-1",
        "qualification_id": "FQ-1",
        "qualification_status": "QUALIFIED_RESEARCH_CANDIDATE",
        "evaluated_at": "2026-09-28T10:07:00Z",
    }


def ready(decision="2026-09-28T10:08:00Z"):
    return {
        "signal_id": "BSP-1",
        "plan_hash": "plan-hash-1",
        "decision_at": decision,
        "plan": {
            "opportunity_id": "UO-1",
            "generation_id": "UG-1",
            "decision_at": decision,
            "entry_plan": {"entry_policy_id": "EP-1"},
            "market_context": {"market_context_id": "MC-1"},
            "research_annotations": {
                "strategy_profile": {
                    "strategy_id": "PULLBACK",
                    "evidence_as_of": "2026-09-28T10:07:30Z",
                }
            },
        },
    }


def states(*, origin_row=None, opp=None, gen=None, mkt=None, qual=None, sig=None, prior=None):
    payload, state = M.build_bridge(
        origins=[origin_row or origin()],
        opportunity_state={"opportunities": [opp or opportunity()]},
        market_state={"contexts": [mkt or market()]},
        generation_state={"contexts": [gen or generation()]},
        qualification_state={"contexts": [qual or qualification()]},
        ready_state={"signals": [sig or ready()]},
        prior_state=prior,
        observed_at="2026-09-28T10:09:00Z",
    )
    return payload, state


def test_opportunity_requires_exact_source_observation_not_symbol_only():
    matches = M.opportunity_exact_matches(
        origin(),
        [opportunity(observed="2026-09-28T10:01:00Z")],
    )
    assert matches == []

    payload, _ = states(opp=opportunity(observed="2026-09-28T10:01:00Z"))
    row = payload["rows"][0]
    assert row["status"] == "WAIT_EXACT_OPPORTUNITY"
    assert row["symbol_only_join"] is False


def test_complete_lineage_uses_exact_ids_and_sidecar_annotation():
    payload, state = states()
    row = payload["rows"][0]
    assert row["status"] == "READY_EXACT_LINEAGE"
    assert row["origin_event_id"] == "ORIGIN-1"
    assert row["opportunity_id"] == "UO-1"
    assert row["generation_id"] == "UG-1"
    assert row["generation_instance_id"].startswith("GI-")
    assert row["market_context_id"] == "MC-1"
    assert row["entry_plan_id"] == "EP-1"
    assert row["entry_plan_native_field"] == "entry_policy_id"
    assert row["entry_plan_identity_alias"] is True
    assert row["signal_id"] == "BSP-1"
    assert row["plan_hash"] == "plan-hash-1"
    ann = row["research_annotation"]
    assert ann["origin_strategy_matches"] == ["FAST_BREAKOUT"]
    assert ann["origin_primary_strategy"] is None
    assert ann["origin_primary_strategy_status"] == "DEFERRED_TO_R3_STRATEGY_OWNER_V2"
    assert ann["entry_state_strategy"] == "PULLBACK"
    assert state["bindings"]["ORIGIN-1"]["signal_id"] == "BSP-1"


def test_generation_id_reuse_is_blocked_by_started_at_instance_proof():
    # Same generation_id can exist in an older lifecycle instance. R2 must
    # reject it when started_at precedes the Strategy origin.
    old_generation = generation(started="2026-09-28T09:00:00Z")
    payload, _ = states(gen=old_generation, sig=ready(decision="2026-09-28T10:08:00Z"))
    row = payload["rows"][0]
    assert row["status"] == "WAIT_POST_ORIGIN_GENERATION"
    assert row["generation_id"] is None
    assert payload["summary"]["generation_id_reuse_guard"]


def test_old_ready_with_same_generation_id_cannot_bind_new_instance():
    # Generation instance starts after origin, but READY is from before that
    # instance; same opportunity+generation_id alone is insufficient.
    payload, _ = states(
        gen=generation(started="2026-09-28T10:05:00Z"),
        sig=ready(decision="2026-09-28T10:04:00Z"),
    )
    row = payload["rows"][0]
    assert row["status"] == "WAIT_EXACT_READY"
    assert row["signal_id"] is None


def test_opportunity_binding_persists_when_source_snapshot_advances():
    first, state = states()
    assert first["rows"][0]["opportunity_id"] == "UO-1"

    payload, _ = M.build_bridge(
        origins=[origin()],
        opportunity_state={"opportunities": [opportunity(observed="2026-09-28T10:15:00Z")]},
        market_state={"contexts": [market()]},
        generation_state={"contexts": [generation()]},
        qualification_state={"contexts": [qualification()]},
        ready_state={"signals": [ready()]},
        prior_state=state,
        observed_at="2026-09-28T10:16:00Z",
    )
    assert payload["rows"][0]["opportunity_id"] == "UO-1"


def test_market_context_must_match_entry_plan_chain():
    bad_qual = qualification()
    bad_qual["market_context_id"] = "MC-OTHER"
    payload, _ = states(qual=bad_qual, sig={"signal_id": "none", "plan": {}})
    row = payload["rows"][0]
    assert row["status"] == "WAIT_EXACT_READY"
    assert row["current_phase_chain"]["status"] == "WAIT_MARKET_CONTEXT_ID_MATCH"


def test_no_trading_authority_or_outcome_feedback():
    assert M.DECISION_AUTHORITY == "NONE"
    assert M.EXECUTION_EFFECT == "NONE"
    assert all(v is False for v in M.MUTATION_CONTRACT.values())
