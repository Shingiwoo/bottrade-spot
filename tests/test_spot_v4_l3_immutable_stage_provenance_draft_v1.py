"""L3 immutable-source receipt DRAFT schema checks, not producer or trade gate."""
from copy import deepcopy
from datetime import datetime, timedelta, timezone

import pytest

from screener_v33.spot_v4.unified_market_context_v1 import _snapshot_id
from screener_v33.spot_v4.unified_opportunity_v1 import (
    movement_stage_provenance_digest_v1,
    validate_movement_stage_provenance_draft_v1,
)

NOW = datetime(2026, 10, 11, 12, 1, tzinfo=timezone.utc)
MC_AT = datetime(2026, 10, 11, 12, 0, tzinfo=timezone.utc)
PRIOR_AT = datetime(2026, 10, 11, 10, 0, tzinfo=timezone.utc)
PRIOR_CLOSE = datetime(2026, 10, 11, 9, 0, tzinfo=timezone.utc)
CLOSE = datetime(2026, 10, 11, 11, 0, tzinfo=timezone.utc)
SYMBOL = "LUMIAUSDT"
OID = "UO-REAL_OWNER_EPISODE_CONTRACT_SAMPLE"


def iso(t):
    return t.isoformat()


def sealed(x):
    x["receipt_sha256"] = movement_stage_provenance_digest_v1(x)
    return x


def fixture(symbol=SYMBOL, kind="SECOND_LEG_RECLAIM_ACCEPTED"):
    episode = {"symbol":symbol,"opportunity_id":OID,"episode_index":2}
    previous = sealed({
        "model":"SPOT_V4_IMMUTABLE_STAGE_PROVENANCE_DRAFT_V1",
        "episode":deepcopy(episode),
        "snapshot":{"market_context_id":_snapshot_id(OID,PRIOR_AT),"observed_at":iso(PRIOR_AT)},
        "stage":{"stage":"HEALTHY_PULLBACK","source_close_time":iso(PRIOR_CLOSE),
                 "generation_id":"G-FIRST"},
    })
    sources = {}
    for owner in ("opportunity", "phase2", "phase3", "native_htf", "generation"):
        sources[owner] = {
            "sha256":"a"*64,
            "source_as_of":iso(MC_AT if owner=="phase2" else MC_AT-timedelta(minutes=2)),
        }
        if owner in ("phase2","phase3","generation"):
            sources[owner]["market_context_id"]=_snapshot_id(OID,MC_AT)
        if owner=="generation":
            sources[owner]["generation_id"]="G-SECOND"
    stage = {
        "stage":"SECOND_LEG_REACCELERATION",
        "event_kind":kind,
        "source_close_time":iso(CLOSE),"evaluated_at":iso(MC_AT-timedelta(minutes=1)),
        "timeframe":"1h", "close_price":112,
        "geometry":{"base_support":90,"first_leg_high":120},
        "invalidation":{"level":88,"confirmed_at":iso(PRIOR_CLOSE),
                        "status":"NOT_BREACHED"},
        "reclaim":{"status":"CLOSED_BULLISH_ACCEPTED",
                   "pattern_label":"DOUBLE_BOTTOM","pattern_status":"CONFIRMED",
                   "direction":"BULLISH","breakout_direction":"BULLISH",
                   "accepted_close_time":iso(CLOSE),
                   "pivot_confirmed_at":iso(PRIOR_CLOSE+timedelta(minutes=30)),
                   "level":105},
        "generation":{"status":"ACTIVE_RESEARCH","generation_id":"G-SECOND",
                      "parent_generation_id":"G-FIRST",
                      "started_at":iso(PRIOR_CLOSE+timedelta(minutes=60))},
    }
    if kind=="FIRST_RECLAIM_ACCEPTED":
        previous["stage"]["stage"]="PRE_GAINER"
        sealed(previous)
        stage["stage"]="EARLY_IGNITION"
    if kind=="IMPULSE_CONTINUATION_ACCEPTED":
        previous["stage"]["stage"]="EARLY_IGNITION"
        sealed(previous)
        stage["stage"]="ACTIVE_MOVER"
    current = sealed({
        "model":"SPOT_V4_IMMUTABLE_STAGE_PROVENANCE_DRAFT_V1",
        "schema_version":"0.1.0-DRAFT",
        "episode":deepcopy(episode),
        "previous_receipt_sha256":previous["receipt_sha256"],
        "snapshot":{
            "market_context_id":_snapshot_id(OID,MC_AT),
            "observed_at":iso(MC_AT),
            "market_data_as_of":iso(MC_AT-timedelta(minutes=1))
        },
        "source_manifests":sources,
        "closed_bar_cutoffs":{
            "5m":iso(CLOSE+timedelta(minutes=55)),
            "15m":iso(CLOSE+timedelta(minutes=45)),
            "1h":iso(CLOSE),
            "4h":iso(CLOSE-timedelta(hours=3)),
            "1d":iso(CLOSE-timedelta(hours=11)),
            "btc":iso(CLOSE)
        },
        "stage":stage,
        "intervening_structure":{
            "from_exclusive":iso(PRIOR_CLOSE),
            "through_inclusive":iso(CLOSE),
            "claimed_complete":True,
            "source_sha256":"b"*64,
            "coverage":{
                "15m":{"expected_bars":8,"seen_bars":8,"source_sha256":"c"*64},
                "1h":{"expected_bars":2,"seen_bars":2,"source_sha256":"d"*64},
            },
            "events":[],
        },
        "decision_authority":"NONE","execution_effect":"NONE",
        "ready_mutation":False,"paper_mutation":False,
        "telegram_mutation":False,"be_mutation":False,"live_order_change":False,
    })
    return current,previous


def review(cur,previous,at=NOW):
    return validate_movement_stage_provenance_draft_v1(
        cur,evaluated_at=at,prior_receipt=previous
    )


@pytest.mark.parametrize("symbol",("LUMIAUSDT","MBLUSDT","STRKUSDT","CHIPUSDT"))
def test_coins_compatible_schema_but_never_producer_authenticated(symbol):
    receipt,parent=fixture(symbol)
    out=review(receipt,parent)
    assert out["status"]=="PASS_DRAFT_SCHEMA_ONLY_UNVERIFIED_PRODUCER"
    assert out["schema_consistent"] is True
    assert out["producer_authenticity_verified"] is False
    assert out["intervening_history_independently_verified"] is False
    assert out["stage_carryover_authorized"] is False
    assert out["transition_applied"] is False
    assert out["snapshot_rotated"] is True
    assert all(out[k] is False for k in
               ("ready_mutation","paper_mutation","telegram_mutation","be_mutation","live_order_change"))


@pytest.mark.parametrize("kind",("FIRST_RECLAIM_ACCEPTED","IMPULSE_CONTINUATION_ACCEPTED"))
def test_correct_existing_stage_transition_family_still_schema_only(kind):
    r,p=fixture(kind=kind)
    assert review(r,p)["status"]=="PASS_DRAFT_SCHEMA_ONLY_UNVERIFIED_PRODUCER"


def test_no_prior_source_receipt_means_unavailable():
    r,_=fixture()
    q=review(r,None)
    assert q["status"]=="UNAVAILABLE_PRIOR_OWNER_RECEIPT"
    assert q["stage_carryover_authorized"] is False


def test_mutated_payload_without_reseal_fails_integrity():
    r,p=fixture()
    r["stage"]["close_price"]=1e6
    assert review(r,p)["blockers"]==["RECEIPT_PAYLOAD_TAMPERED"]


def test_previous_receipt_payload_tamper_fails_integrity():
    r,p=fixture()
    p["stage"]["generation_id"]="OTHER"
    assert review(r,p)["blockers"]==["PRIOR_PAYLOAD_TAMPERED"]


@pytest.mark.parametrize("field,value,expected",[
    ("episode.symbol","BTCUSDT","CROSS_EPISODE_OR_SYMBOL"),
    ("episode.episode_index",3,"CROSS_EPISODE_OR_SYMBOL"),
    ("snapshot.market_context_id","MC-FORGED","PHASE2_SNAPSHOT_ROTATION_OR_HASH_INVALID"),
    ("snapshot.observed_at",iso(PRIOR_AT),"SNAPSHOT_CAUSAL_ORDER_INVALID"),
    ("snapshot.market_data_as_of",iso(MC_AT+timedelta(minutes=1)),"SNAPSHOT_CAUSAL_ORDER_INVALID"),
    ("source_manifests.phase3.market_context_id","MC-OLD","OWNER_SNAPSHOT_JOIN_MISMATCH:phase3"),
    ("source_manifests.generation.market_context_id","MC-OLD","OWNER_SNAPSHOT_JOIN_MISMATCH:generation"),
    ("source_manifests.native_htf.source_as_of",iso(MC_AT+timedelta(hours=1)),"OWNER_ARCHIVE_FUTURE:native_htf"),
    ("source_manifests.phase3.sha256","not-a-real-digest","OWNER_ARCHIVE_DIGEST_MISSING:phase3"),
    ("stage.stage","ACTIVE_MOVER","TRANSITION_NOT_IN_L3_CANONICAL_MATRIX"),
    ("stage.event_kind","UNKNOWN_EVENT","TRANSITION_NOT_IN_L3_CANONICAL_MATRIX"),
    ("stage.source_close_time",iso(MC_AT+timedelta(minutes=3)),"STAGE_CLOSE_CAUSALITY_INVALID"),
    ("closed_bar_cutoffs.1h",iso(MC_AT+timedelta(minutes=30)),"CLOSED_BAR_CUTOFF_INVALID:1h"),
    ("closed_bar_cutoffs.1h",iso(CLOSE-timedelta(hours=1)),"STAGE_CLOSED_BAR_CUTOFF_NOT_MATCHING_SOURCE"),
    ("intervening_structure.claimed_complete",False,"INTERVENING_HISTORY_COVERAGE_UNATTESTED"),
    ("intervening_structure.coverage.15m.seen_bars",7,"INTERVENING_CANDLE_GAP_OR_SOURCE_INVALID:15m"),
    ("stage.close_price",87,"SUPPORT_OR_ANCHOR_BROKEN"),
    ("stage.invalidation.status","BREACHED","THESIS_INVALIDATION_FAILED"),
    ("stage.invalidation.confirmed_at",iso(MC_AT+timedelta(minutes=1)),"THESIS_INVALIDATION_FAILED"),
    ("stage.reclaim.status","WICK_ONLY","FALSE_OR_UNCONFIRMED_RECLAIM"),
    ("stage.reclaim.level",120,"FALSE_OR_UNCONFIRMED_RECLAIM"),
    ("stage.reclaim.pivot_confirmed_at",iso(CLOSE),"FALSE_OR_UNCONFIRMED_RECLAIM"),
    ("stage.generation.status","EXPIRED","GENERATION_EXPIRED_OR_LINEAGE_MISMATCH"),
    ("stage.generation.generation_id","G-FIRST","GENERATION_EXPIRED_OR_LINEAGE_MISMATCH"),
    ("stage.generation.parent_generation_id","G-STRANGER","GENERATION_EXPIRED_OR_LINEAGE_MISMATCH"),
    ("ready_mutation",True,"AUTHORITY_VIOLATION"),
    ("previous_receipt_sha256","f"*64,"PREVIOUS_RECEIPT_CHAIN_BROKEN"),
])
def test_hostile_mutations_all_fail_closed(field,value,expected):
    r,p=fixture()
    node=r
    keys=field.split(".")
    for key in keys[:-1]:
        node=node[key]
    node[keys[-1]]=value
    sealed(r)
    assert review(r,p)["blockers"]==[expected]


@pytest.mark.parametrize("kind,direction",[
    ("BOS","BEARISH"),("CHOCH","BEARISH"),("CHoCH","BEARISH"),
    ("SUPPORT_BREACH","BEARISH"),
])
def test_intervening_bearish_break_or_support_failure_blocks_bullish_stage(kind,direction):
    r,p=fixture()
    at=PRIOR_CLOSE+timedelta(minutes=60)
    r["intervening_structure"]["events"]=[{
        "kind":kind,"direction":direction,
        "confirmed_at":iso(at-timedelta(minutes=15)),
        "source_close_time":iso(at),
    }]
    sealed(r)
    assert review(r,p)["blockers"]==["ADVERSE_STRUCTURE_INVALIDATES_BULLISH_STAGE"]


def test_intervening_structure_event_cannot_be_from_future():
    r,p=fixture()
    r["intervening_structure"]["events"]=[{
        "kind":"BOS","direction":"BULLISH",
        "confirmed_at":iso(MC_AT),
        "source_close_time":iso(CLOSE),
    }]
    sealed(r)
    assert review(r,p)["blockers"]==["STRUCTURE_EVENT_NONCAUSAL_OR_DUPLICATE"]


def test_duplicate_structure_event_fails_closed():
    r,p=fixture()
    at=PRIOR_CLOSE+timedelta(minutes=30)
    event={"kind":"BOS","direction":"BULLISH",
           "confirmed_at":iso(at-timedelta(minutes=15)),
           "source_close_time":iso(at)}
    r["intervening_structure"]["events"]=[event,deepcopy(event)]
    sealed(r)
    assert review(r,p)["blockers"]==["STRUCTURE_EVENT_NONCAUSAL_OR_DUPLICATE"]


def test_provenance_schema_review_has_no_input_mutations():
    r,p=fixture()
    old=deepcopy((r,p))
    review(r,p)
    assert old==(r,p)


def test_self_rehashed_forgery_remains_unauthenticated_even_if_schema_passes():
    r,p=fixture()
    r["source_manifests"]["phase3"]["sha256"]="f"*64
    sealed(r)
    q=review(r,p)
    assert q["schema_consistent"] is True
    assert q["producer_authenticity_verified"] is False
    assert q["stage_carryover_authorized"] is False

@pytest.mark.parametrize("field,value,reason",[
    ("source_manifests.native_htf.source_as_of",iso(PRIOR_CLOSE),"DOWNSTREAM_OWNER_SOURCE_OLDER_THAN_STAGE"),
    ("source_manifests.phase3.source_as_of",iso(PRIOR_CLOSE),"DOWNSTREAM_OWNER_SOURCE_OLDER_THAN_STAGE"),
    ("stage.reclaim.direction","BEARISH","FALSE_OR_UNCONFIRMED_RECLAIM"),
    ("stage.reclaim.pattern_status","FORMING","FALSE_OR_UNCONFIRMED_RECLAIM"),
    ("source_manifests.generation.generation_id","G-OTHER","GENERATION_EXPIRED_OR_LINEAGE_MISMATCH"),
    ("stage.timeframe",["1h"],"STAGE_CLOSED_BAR_CUTOFF_NOT_MATCHING_SOURCE"),
    ("intervening_structure.coverage",[],"INTERVENING_CANDLE_COVERAGE_MISSING"),
])
def test_additional_hardening_negative_controls(field,value,reason):
    r,p=fixture()
    n=r
    keys=field.split(".")
    for k in keys[:-1]:
        n=n[k]
    n[keys[-1]]=value
    sealed(r)
    assert review(r,p)["blockers"]==[reason]


def test_bilateral_pattern_requires_actual_bullish_breakout_not_pole():
    r,p=fixture()
    r["stage"]["reclaim"]["pattern_label"]="SYMMETRICAL_PENNANT"
    r["stage"]["reclaim"]["breakout_direction"]="UNRESOLVED"
    sealed(r)
    assert review(r,p)["blockers"]==["FALSE_OR_UNCONFIRMED_RECLAIM"]


def test_schema_acceptance_does_not_authenticate_its_own_sha256():
    r,p=fixture()
    # An attacker can recompute an internally coherent hash.
    r["source_manifests"]["native_htf"]["sha256"]="b"*64
    sealed(r)
    res=review(r,p)
    assert res["status"]=="PASS_DRAFT_SCHEMA_ONLY_UNVERIFIED_PRODUCER"
    assert res["producer_authenticity_verified"] is False
    assert res["stage_carryover_authorized"] is False


@pytest.mark.parametrize("symbol",("LUMIAUSDT","MBLUSDT","STRKUSDT","CHIPUSDT"))
def test_real_t1_changed_event_archive_cannot_fake_missing_prior_stage(symbol):
    """The actual four-coin T1 receipt never supplies original L3 prior."""
    from pathlib import Path
    import json
    path = Path(__file__).resolve().parents[1] / (
        "docs/operations/data/CHAT_C_L3_T1_EVENT_COVERAGE_RECEIPT_20261011.json"
    )
    real = json.loads(path.read_text())
    assert next(
        row for row in real["rows"] if row["symbol"] == symbol
    )["prior_l3_stage_archived"] is False
    forged,p = fixture(symbol)
    result=review(forged,None)
    assert result["status"]=="UNAVAILABLE_PRIOR_OWNER_RECEIPT"
    assert result["schema_consistent"] is False
    assert result["stage_carryover_authorized"] is False

def test_malformed_candidate_stage_does_not_crash_or_authorize():
    r,p=fixture()
    r["stage"]["stage"]=[]
    sealed(r)
    q=review(r,p)
    assert q["blockers"]==["TRANSITION_NOT_IN_L3_CANONICAL_MATRIX"]
    assert q["stage_carryover_authorized"] is False


def test_prior_receipt_wrong_model_does_not_authenticate():
    r,p=fixture()
    p["model"]="FICTITIOUS_FOREIGN_PRIOR_STAGE"
    sealed(p)
    r["previous_receipt_sha256"]=p["receipt_sha256"]
    sealed(r)
    assert review(r,p)["blockers"]==["PRIOR_RECEIPT_MODEL_INVALID"]


def test_canonical_reset_to_healthy_pullback_matches_existing_l3_replay():
    r,p=fixture()
    p["stage"]["stage"]="POST_EXPANSION"
    sealed(p)
    r["previous_receipt_sha256"]=p["receipt_sha256"]
    r["stage"]["event_kind"]="BASE_CONFIRMED"
    r["stage"]["stage"]="HEALTHY_PULLBACK"
    sealed(r)
    q=review(r,p)
    assert q["status"]=="PASS_DRAFT_SCHEMA_ONLY_UNVERIFIED_PRODUCER"
    assert q["stage_carryover_authorized"] is False
