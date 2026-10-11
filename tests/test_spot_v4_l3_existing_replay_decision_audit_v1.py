"""L3 existing replay contract for real event-timeline frozen receipts.

This test never fabricates a positive movement stage from an owner event log.
"""
from copy import deepcopy
from datetime import datetime, timedelta, timezone
import json
from pathlib import Path

import pytest

from screener_v33.spot_v4.unified_opportunity_v1 import replay_movement_stages_v1

ROOT = Path(__file__).resolve().parents[1]
RECEIPT = ROOT / "docs/operations/data/CHAT_C_L3_POST_T0_EXISTING_REPLAY_RECEIPT_20261011.json"
DATA = json.loads(RECEIPT.read_text())


def at(v):
    return datetime.fromisoformat(v.replace("Z", "+00:00")).astimezone(timezone.utc)


def test_receipt_is_source_only_and_no_invented_stage():
    assert DATA["existing_replay"].endswith(".replay_movement_stages_v1")
    assert DATA["natural_confirmed_stage_transitions"] == 0
    assert DATA["stage_carryover_authorized"] is False
    assert DATA["ready_paper_be_live_mutation"] is False
    assert DATA["market_snapshot_refetched"] is False


@pytest.mark.parametrize("symbol", ["STRKUSDT", "MBLUSDT", "CHIPUSDT", "LUMIAUSDT"])
def test_exact_ordered_decision_event_chain_and_no_new_closed_candle(symbol):
    row = next(r for r in DATA["rows"] if r["symbol"] == symbol)
    assert at(row["opportunity_t0"]) < at(row["phase2_snapshot_at"])
    assert at(row["phase2_snapshot_at"]) < at(row["phase3_at"])
    assert at(row["phase3_at"]) < at(row["generation_at"])
    assert 0 < row["decision_lag_seconds"] < 60
    assert all(
        not frame["next_bar_closed_before_decision"]
        for frame in row["cutoff_check"].values()
    )
    # Market evidence at T0 is reusable at decision as-of ONLY because
    # no new bars in these TFs closed in the intervening seconds.
    assert row["phase3_event_contains_context_id"] is False
    assert row["generation_event_contains_context_id"] is False
    assert row["prior_stage_attested"] is False
    assert row["attested_new_stage_facts"] is False


@pytest.mark.parametrize("row", DATA["rows"], ids=lambda x: x["symbol"])
def test_existing_stage_replay_rejects_untested_transition(row):
    input_row = {
        "symbol": row["symbol"], "opportunity_id": row["opportunity_id"],
        "market_context_id": row["market_context_id"],
    }
    original = deepcopy(input_row)
    result = replay_movement_stages_v1(
        input_row, [], evaluated_at=row["generation_at"], prior_stage=None
    )
    assert input_row == original
    assert result["stage"] == row["existing_replay_stage"] == "UNAVAILABLE"
    assert result["recheck"] == "WAIT_CAUSAL_STAGE_FACTS"
    assert result["transition_count"] == 0
    for k in (
        "ready_mutation", "paper_mutation", "telegram_mutation",
        "be_mutation", "live_order_change",
    ):
        assert result[k] is False


@pytest.mark.parametrize("row", DATA["rows"], ids=lambda x: x["symbol"])
def test_future_unconfirmed_fact_never_creates_a_stage(row):
    future_time = (at(row["generation_at"]) + timedelta(hours=1)).isoformat()
    observation = {
        "symbol": row["symbol"], "opportunity_id": row["opportunity_id"],
        "market_context_id": row["market_context_id"],
        "source_close_time": future_time,
        "event_kind": "FIRST_RECLAIM_ACCEPTED",
        "closed_bar_validated": True,
        "close_price": 9999,
        "timeframe": "1h",
    }
    result = replay_movement_stages_v1(
        {
            "symbol": row["symbol"], "opportunity_id": row["opportunity_id"],
            "market_context_id": row["market_context_id"],
        }, [observation], evaluated_at=row["generation_at"],
    )
    assert result["stage"] == "UNAVAILABLE"
    assert result["transition_count"] == 0
    assert result["ready_mutation"] is False


def test_historical_h4_replay_dataset_not_in_target_october_window():
    assert at(DATA["h4_replay_coverage_end"]) < at(DATA["rows"][0]["opportunity_t0"])
    assert DATA["h4_dry_run"] == "PASS_239520_ROWS_23952_SNAPSHOTS"
