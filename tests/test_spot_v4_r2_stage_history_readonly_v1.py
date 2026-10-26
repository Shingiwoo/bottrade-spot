"""Historical Stage receipts must never become current Stage/READY authority."""
import copy
import hashlib
import json
from datetime import datetime, timezone, timedelta
from pathlib import Path

from spot_v4_web.stage_history import load_stage_history, SCOPE
from spot_v4_web.candidate_reconciliation import build_candidate_reconciliation

NOW = '2026-10-15T03:00:00+00:00'


def receipt(**overrides):
    row = {
        'model':'SPOT_V4_STAGE_PROVENANCE_RECEIPT_V1',
        'schema_version':'1.0.0',
        'status':'PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY',
        'decision_authority':'NONE', 'execution_effect':'NONE',
        'ready_mutation':False,'paper_mutation':False,'be_mutation':False,'live_order_change':False,
        'symbol':'TESTUSDT','opportunity_id':'UO-TEST','episode_index':1,
        'stage':'PRE_GAINER','previous_stage':'UNAVAILABLE',
        'source_close_time':'2026-10-15T01:59:59+00:00',
        'evaluated_at':'2026-10-15T02:10:00+00:00',
        'event_kind':'BASE_CONFIRMED','pattern_label':'DOUBLE_BOTTOM',
        'market_context_id':'MC-old','previous_receipt_id':None,
        'stage_carryover_authorized':False,
    }
    row.update(overrides)
    row['receipt_id']=hashlib.sha256(json.dumps(row,sort_keys=True,separators=(',',':'),allow_nan=False).encode()).hexdigest()
    return row


def write(tmp_path, rows):
    p=tmp_path/'stage.jsonl'
    p.write_text(''.join(json.dumps(row)+'\n' for row in rows))
    return p


def candidate(**kwargs):
    args=dict(unified_opportunities=[{'symbol':'TESTUSDT','opportunity_id':'UO-TEST','episode_index':1,'sources':['PURE_BS'],'pure_bs_selected':True}],
      canonical_contexts=[],ready_pending_positions=[],early_evidence_candidates=[],
      signal_history=[],market_movers={},evaluated_at=NOW,stage_history=[])
    args.update(kwargs)
    return build_candidate_reconciliation(**args)


def test_valid_historical_watch_can_be_read_only(tmp_path):
    events=load_stage_history(write(tmp_path,[receipt()]),evaluated_at=NOW)
    assert len(events)==1
    assert events[0]['history_scope']==SCOPE
    assert events[0]['stage']=='PRE_GAINER'
    assert events[0]['canonical_ready'] is False
    out=candidate(stage_history=events)
    row=out['rows'][0]
    assert len(row['movement_stage_history'])==1
    assert row['movement_stage_current'] is None
    assert row['movement_stage_status']=='UNAVAILABLE_SOURCE_NOT_PUBLISHED'
    assert row['patterns_status']=='UNAVAILABLE_SOURCE_NOT_PUBLISHED'
    assert row['canonical_ready'] is False


def test_wrong_episode_or_opportunity_is_not_reused(tmp_path):
    events=load_stage_history(write(tmp_path,[receipt()]),evaluated_at=NOW)
    for opportunity in [{'symbol':'TESTUSDT','opportunity_id':'UO-OTHER','episode_index':1,'sources':['PURE_BS'],'pure_bs_selected':True},
                        {'symbol':'TESTUSDT','opportunity_id':'UO-TEST','episode_index':2,'sources':['PURE_BS'],'pure_bs_selected':True},
                        {'symbol':'TESTUSDT','opportunity_id':'UO-TEST'}]:
        out=candidate(stage_history=events,unified_opportunities=[opportunity])
        assert all(not r['movement_stage_history'] for r in out['rows'])


def test_tamper_or_future_or_permissions_fail_closed(tmp_path):
    good=receipt()
    bad=copy.deepcopy(good);bad['stage']='ACTIVE_MOVER'
    assert load_stage_history(write(tmp_path,[bad]),evaluated_at=NOW)==[]
    bad=receipt(evaluated_at='2026-10-16T02:10:00+00:00')
    assert load_stage_history(write(tmp_path,[bad]),evaluated_at=NOW)==[]
    path=write(tmp_path,[good]);path.chmod(0o666)
    assert load_stage_history(path,evaluated_at=NOW)==[]


def test_bad_link_or_replay_chronology_denied(tmp_path):
    first=receipt()
    second=receipt(previous_receipt_id=first['receipt_id'],stage='EARLY_IGNITION',
                   source_close_time='2026-10-15T01:00:00+00:00')
    assert load_stage_history(write(tmp_path,[first,second]),evaluated_at=NOW)==[]
    second=receipt(previous_receipt_id='a'*64,stage='EARLY_IGNITION')
    assert load_stage_history(write(tmp_path,[first,second]),evaluated_at=NOW)==[]
    src=write(tmp_path,[first]);alias=tmp_path/'alias.jsonl';alias.symlink_to(src)
    assert load_stage_history(alias,evaluated_at=NOW)==[]


def test_explicit_trusted_owner_uid_allows_s8_style_owner_without_relaxing_identity(tmp_path):
    path = write(tmp_path, [receipt()])
    owner_uid = path.stat().st_uid
    events = load_stage_history(
        path,
        evaluated_at=NOW,
        trusted_owner_uid=owner_uid,
    )
    assert len(events) == 1
    assert events[0]["stage"] == "PRE_GAINER"
    assert load_stage_history(
        path,
        evaluated_at=NOW,
        trusted_owner_uid=owner_uid + 1,
    ) == []


def test_current_lifecycle_can_retain_valid_stage_older_than_legacy_global_64(tmp_path):
    rows = [receipt(
        symbol="KEEPUSDT",
        opportunity_id="UO-KEEP",
        evaluated_at="2026-10-15T02:00:00+00:00",
    )]
    base = datetime(2026, 10, 15, 2, 10, tzinfo=timezone.utc)
    for index in range(70):
        rows.append(receipt(
            symbol=f"C{index:02d}USDT",
            opportunity_id=f"UO-{index:02d}",
            evaluated_at=(base + timedelta(seconds=index)).isoformat(),
        ))
    path = write(tmp_path, rows)
    owner_uid = path.stat().st_uid

    legacy = load_stage_history(
        path,
        evaluated_at=NOW,
        limit=1500,
        trusted_owner_uid=owner_uid,
    )
    assert len(legacy) == 64
    assert not any(row["opportunity_id"] == "UO-KEEP" for row in legacy)

    current = load_stage_history(
        path,
        evaluated_at=NOW,
        limit=1500,
        trusted_owner_uid=owner_uid,
        current_lifecycle=True,
    )
    assert len(current) == 71
    assert any(row["opportunity_id"] == "UO-KEEP" for row in current)


def test_current_lifecycle_marks_over_24h_receipt_stale_but_preserves_history(tmp_path):
    stale = receipt(
        evaluated_at='2026-10-14T02:00:00+00:00',
        source_close_time='2026-10-14T01:59:59+00:00',
    )
    path = write(tmp_path, [stale])
    owner_uid = path.stat().st_uid
    events = load_stage_history(
        path,
        evaluated_at=NOW,
        limit=1500,
        trusted_owner_uid=owner_uid,
        current_lifecycle=True,
    )
    assert len(events) == 1
    assert events[0]['stage'] == 'PRE_GAINER'
    assert events[0]['current_lifecycle_eligible'] is False
    assert events[0]['current_lifecycle_status'] == 'STALE_CURRENT_ATTESTATION_WINDOW'
    assert events[0]['current_lifecycle_reason'] == (
        'SIGNED_STAGE_RECEIPT_OVER_24H_CURRENT_ATTESTATION_WINDOW'
    )

    out = candidate(
        stage_history=events,
        stage_current_enabled=True,
        stage_source_evaluated_at=NOW,
    )
    row = out['rows'][0]
    assert row['movement_stage_current'] is None
    assert row['movement_stage_status'] == (
        'STALE_CURRENT_OPPORTUNITY_EPISODE_SIGNED_M11'
    )
    assert row['movement_stage_reason'] == (
        'SIGNED_STAGE_RECEIPT_OVER_24H_CURRENT_ATTESTATION_WINDOW'
    )
    assert row['movement_stage_latest_signed_at'] == events[0]['observed_at']
    assert row['movement_stage_history'][0]['stage'] == 'PRE_GAINER'
    assert row['canonical_ready'] is False


def test_current_lifecycle_under_24h_receipt_can_attest_current_stage(tmp_path):
    current = receipt()
    path = write(tmp_path, [current])
    owner_uid = path.stat().st_uid
    events = load_stage_history(
        path,
        evaluated_at=NOW,
        limit=1500,
        trusted_owner_uid=owner_uid,
        current_lifecycle=True,
    )
    assert events[0]['current_lifecycle_eligible'] is True
    assert events[0]['current_lifecycle_status'] == 'CURRENT_ATTESTATION_WINDOW'
    out = candidate(
        stage_history=events,
        stage_current_enabled=True,
        stage_source_evaluated_at=NOW,
    )
    row = out['rows'][0]
    assert row['movement_stage_current'] == 'PRE_GAINER'
    assert row['movement_stage_status'] == (
        'EXACT_CURRENT_OPPORTUNITY_EPISODE_SIGNED_M11'
    )
    assert row['movement_stage_reason'] is None
