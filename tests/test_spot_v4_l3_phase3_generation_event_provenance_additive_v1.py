"""Existing owner event metadata: exact source fields, no retrofit/extra signals.

Scope: only source-side classifier pure functions; no runner writes.
"""
from copy import deepcopy
from datetime import datetime, timezone

from screener_v33.spot_v4.unified_invalidation_research_v1 import (
    classify_invalidation_changes,
)
from screener_v33.spot_v4.unified_generation_requalification_v1 import (
    classify_generation_changes,
)


def test_phase3_existing_source_row_identity_and_cutoffs_emitted_exactly():
    row={
        "symbol":"STRKUSDT","opportunity_id":"UO-source-original",
        "invalidation_research_id":"IR-owner-original",
        "market_context_id":"MC-owner-original",
        "market_context_observed_at":"2026-10-10T07:40:00Z",
        "market_data_as_of":"2026-10-10T07:39:59.999Z",
        "research_disposition":"WAIT_RETEST_CANDIDATE",
        "geometry_complete":True,
        "micro_invalidation_guard":{"state":"WAIT"},
    }
    snap={"evaluated_at":"2026-10-10T07:41:00Z","contexts":[row]}
    events=classify_invalidation_changes(None,snap)
    assert len(events)==1
    event=events[0]
    assert event["event"]=="INVALIDATION_GEOMETRY_INITIALIZED"
    assert all(event[k]==row[k] for k in (
        "symbol","opportunity_id","invalidation_research_id",
        "market_context_id","market_context_observed_at","market_data_as_of"))
    assert event["decision_authority"]=="NONE"
    assert event["execution_effect"]=="NONE"
    assert "stage" not in event
    same=deepcopy(snap)
    same["contexts"][0]["market_context_id"]="MC-rotated"
    same["contexts"][0]["market_data_as_of"]="2026-10-10T07:49:59.999Z"
    assert classify_invalidation_changes(snap,same)==[]


def test_phase3_missing_lineage_never_fabricated():
    row={
        "symbol":"STRKUSDT", "opportunity_id":"UO-old",
        "invalidation_research_id":None,
        "research_disposition":"WAIT_CONTEXT",
    }
    event=classify_invalidation_changes(None,{
        "evaluated_at":"2026-10-10T07:41:00Z","contexts":[row]
    })[0]
    for key in ("market_context_id","market_context_observed_at","market_data_as_of"):
        assert key in event and event[key] is None


def test_generation_exact_phase3_and_market_context_lineage_from_row():
    row={
        "symbol":"CHIPUSDT","opportunity_id":"UO-existing",
        "market_context_id":"MC-snapshot-original",
        "invalidation_research_id":"IR-snapshot-original",
        "phase3_market_data_as_of":"2026-10-10T09:14:59.999Z",
        "generation_seq":1,"lifecycle_state":"ACTIVE",
        "generation":{"generation_id":"GEN-existing-original",
                      "generation_source":"OWNER"},
    }
    current={"evaluated_at":"2026-10-10T09:15:04Z","contexts":[row]}
    event=classify_generation_changes(None,current)[0]
    assert event["event"]=="GENERATION_LIFECYCLE_INITIALIZED"
    assert event["market_context_id"]==row["market_context_id"]
    assert event["invalidation_research_id"]==row["invalidation_research_id"]
    assert event["phase3_market_data_as_of"]==row["phase3_market_data_as_of"]
    assert event["generation_id"]==row["generation"]["generation_id"]
    assert event["decision_authority"]=="NONE"
    assert event["execution_effect"]=="NONE"
    assert "stage" not in event
    rotated=deepcopy(current)
    rotated["contexts"][0]["market_context_id"]="MC-updated"
    assert classify_generation_changes(current,rotated)==[]


def test_generation_missing_optional_identity_remains_null():
    current={"evaluated_at":"2026-10-10T09:15:04Z",
             "contexts":[{"opportunity_id":"UO-1","symbol":"CHIPUSDT",
                          "generation_seq":0,"lifecycle_state":"WAIT_REQUALIFICATION"}]}
    event=classify_generation_changes(None,current)[0]
    for key in ("market_context_id","invalidation_research_id","phase3_market_data_as_of"):
        assert key in event and event[key] is None
