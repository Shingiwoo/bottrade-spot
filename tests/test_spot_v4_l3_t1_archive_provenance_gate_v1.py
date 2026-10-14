"""T1 archived-event evidence gaps: use ORIGINAL Stage replay, never fabricate history."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import json

import pytest
from screener_v33.spot_v4.unified_opportunity_v1 import replay_movement_stages_v1

ROOT = Path(__file__).resolve().parents[1]
AUDIT = ROOT / "docs/operations/data/CHAT_C_L3_T1_EVENT_COVERAGE_RECEIPT_20261011.json"
DATA = json.loads(AUDIT.read_text())


def dt(value):
    return datetime.fromisoformat(value.replace("Z", "+00:00")).astimezone(timezone.utc)


def test_is_exactly_four_real_event_log_opportunities():
    assert DATA["model"] == "CHAT_C_L3_T1_SOURCE_PROVENANCE_EVENT_COVERAGE_V1"
    assert DATA["stage_carryover_authorized"] is False
    assert {r["symbol"] for r in DATA["rows"]} == {
        "STRKUSDT", "MBLUSDT", "CHIPUSDT", "LUMIAUSDT"
    }


@pytest.mark.parametrize("row", DATA["rows"], ids=lambda x: x["symbol"])
def test_both_candle_boundaries_are_after_first_decision(row):
    d = dt(row["original_decision_at"])
    m15 = dt(row["first_15m_boundary_at"])
    h1 = dt(row["first_1h_boundary_at"])
    assert d < m15 <= h1
    assert row["prior_l3_stage_archived"] is False


@pytest.mark.parametrize("row", DATA["rows"], ids=lambda x: x["symbol"])
def test_no_claim_of_complete_owner_transition_chain_after_t1(row):
    for tf in ("15m", "1h"):
        slot = row["source_event_coverage"][tf]
        counts = [slot[f"{owner}_event_count"] for owner in ("phase2", "phase3", "generation")]
        assert all(isinstance(x, int) and x >= 0 for x in counts)
        assert slot["ordered_trio"] is None
    assert row["status"] == "PARTIAL_OWNER_EVENTS_NO_PRIOR_STAGE_AND_NO_EXACT_JOIN"


@pytest.mark.parametrize("row", DATA["rows"], ids=lambda x: x["symbol"])
def test_existing_l3_replay_without_prior_stage_or_events_fails_closed(row):
    # T1 cutoff is not an event timestamp proving a Stage transition.
    # Do not turn archived Phase2-only changes into attested L3.2 events.
    owner = {"symbol": row["symbol"], "opportunity_id": row["opportunity_id"]}
    result = replay_movement_stages_v1(
        owner, [], evaluated_at=row["first_1h_boundary_at"],
        prior_stage=None
    )
    assert result["stage"] == "UNAVAILABLE"
    assert result["transition_count"] == 0
    assert result["recheck"] == "WAIT_CAUSAL_STAGE_FACTS"
    assert result["ready_mutation"] is False
    assert result["paper_mutation"] is False
    assert result["live_order_change"] is False


@pytest.mark.parametrize("row", DATA["rows"], ids=lambda x: x["symbol"])
def test_hypothetical_future_reclaim_never_backdates_t1_stage(row):
    t1 = dt(row["first_1h_boundary_at"])
    raw = {
        "symbol": row["symbol"],
        "opportunity_id": row["opportunity_id"],
        "source_close_time": (t1 + timedelta(minutes=60)).isoformat(),
        "event_kind": "FIRST_RECLAIM_ACCEPTED",
        "closed_bar_validated": True,
        "close_price": 12345.0,
        "timeframe": "1h",
    }
    result = replay_movement_stages_v1(
        {"symbol": row["symbol"], "opportunity_id": row["opportunity_id"]},
        [raw], evaluated_at=t1
    )
    assert result["stage"] == "UNAVAILABLE"
    assert result["transition_count"] == 0


def test_sparse_event_changes_cannot_be_converted_to_full_cycle_failure():
    # CHIP has actual 15M Phase2 and Phase3 changes, but no Generation change.
    chip = next(r for r in DATA["rows"] if r["symbol"] == "CHIPUSDT")
    s = chip["source_event_coverage"]["15m"]
    assert s["phase2_event_count"] > 0
    assert s["phase3_event_count"] > 0
    assert s["generation_event_count"] == 0
    assert s["ordered_trio"] is None


def test_absent_change_events_not_proof_no_periodic_runners_executed():
    mbl = next(r for r in DATA["rows"] if r["symbol"] == "MBLUSDT")
    assert mbl["source_event_coverage"]["15m"]["phase2_event_count"] == 0
    assert mbl["source_event_coverage"]["15m"]["ordered_trio"] is None
    assert DATA["scope"] == "REAL_VPS_OWNER_CHANGE_EVENTS_NO_SYNTHETIC_STAGE"
