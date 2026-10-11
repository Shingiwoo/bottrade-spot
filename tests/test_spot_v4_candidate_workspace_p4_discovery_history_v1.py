"""P4 existing Candidate Workspace journal projection: deterministic READ ONLY."""
from __future__ import annotations

import asyncio
import json
from pathlib import Path

import httpx

from spot_v4_web import app as ui


def _fixture(tmp_path):
    root = tmp_path / "research"
    journals = {
        "spot_v4_fast_strength_ingress_v1": [
            {"symbol":"RLCUSDT","observed_at":"2026-10-01T01:00:00Z","event":"FAST_STRENGTH_EPISODE_OPENED","episode_id":"FSI-RLC-OLD"},
            {"symbol":"RLCUSDT","observed_at":"2026-10-10T06:00:00Z","event":"FAST_STRENGTH_EPISODE_CLOSED","episode_id":"FSI-RLC-NEW"},
            {"symbol":"MAGICUSDT","observed_at":"2026-10-01T05:53:00Z","event":"FAST_STRENGTH_EPISODE_OPENED","episode_id":"FSI-MAGIC"},
        ],
        "spot_v4_sonar_entry_decision_v1": [
            {"symbol":"RLCUSDT","observed_at":"2026-10-05T05:00:00Z","event":"ENTRY_DECISION_CHANGED","from":"WAIT_RETEST","to":"BREAKOUT_CONFIRMATION","decision_id":"SD-RLC"},
            {"symbol":"MAGICUSDT","observed_at":"2026-10-07T09:51:00Z","event":"ENTRY_DECISION_CHANGED","from":"WAIT_RETEST","to":"DIRECT_ENTRY","decision_id":"SD-MAGIC"},
        ],
        "spot_v4_sonar_fast_qualification_v1": [
            {"symbol":"RLCUSDT","observed_at":"2026-10-05T04:59:00Z","event":"QUALIFICATION_STATUS_CHANGED","from":"WAIT_RETEST","to":"WAIT_RECLAIM"}
        ],
        "spot_v4_unified_opportunity_v1": [
            {"symbol":"RLCUSDT","observed_at":"2026-10-07T01:00:00Z","event":"OPPORTUNITY_CREATED","opportunity_id":"UO-RLC-OLDER"},
            {"symbol":"RLCUSDT","observed_at":"2026-10-09T01:00:00Z","event":"OPPORTUNITY_CREATED","opportunity_id":"UO-RLC-NEW"},
        ],
        "spot_v4_unified_generation_requalification_v1": [
            {"symbol":"RLCUSDT","observed_at":"2026-10-09T01:02:00Z","event":"GENERATION_LIFECYCLE_INITIALIZED","opportunity_id":"UO-RLC-NEW","generation_id":None}
        ],
        "spot_v4_canonical_bs_plan_ready_v1": [
            {"symbol":"RLCUSDT","observed_at":"2026-10-08T01:00:00Z","event_type":"CANONICAL_READY_EMITTED","opportunity_id":"UO-RLC-OLDER","generation_id":"UG-OLD","signal_id":"BSP-OLD","plan_hash":"HASH-OLD","price":999.0}
        ],
    }
    for folder, values in journals.items():
        path = root / folder / "events.jsonl"
        path.parent.mkdir(parents=True)
        path.write_text("\n".join(json.dumps(x) for x in values) + "\n")
    return root


def _get(route):
    async def run():
        transport = httpx.ASGITransport(app=ui.app)
        async with httpx.AsyncClient(transport=transport,base_url="http://p4test") as client:
            return await client.get(route)
    return asyncio.run(run())


def test_rlc_history_search_works_without_current_reconciliation(monkeypatch,tmp_path):
    root=_fixture(tmp_path)
    monkeypatch.setattr(ui,"RESEARCH",root)
    ui._p4_history_project.cache_clear()
    resp=_get("/api/v2/candidate-workspace/RLCUSDT/history")
    assert resp.status_code==200
    body=resp.json()
    assert body["symbol"]=="RLCUSDT" and body["read_only"]
    assert body["history_status"]=="AVAILABLE_WITHIN_RETAINED_JOURNALS"
    assert body["current_ready_authority"]=="NONE" and body["execution_effect"]=="NONE"
    assert body["total_retained_in_projection"]==8
    assert not any("price" in x and x["historical_detection_price"] for x in body["events"])
    assert all(x["exact_cross_source_link"] is False for x in body["events"])
    assert all(x["historical_detection_price"] is None for x in body["events"])
    assert "UO-RLC-OLDER" in [x.get("opportunity_id") for x in body["events"]]
    assert "UO-RLC-NEW" in [x.get("opportunity_id") for x in body["events"]]
    assert body["events"][0]["observed_at"]=="2026-10-10T06:00:00Z"
    assert body["events"][-1]["observed_at"]=="2026-10-01T01:00:00Z"


def test_historical_ready_is_not_executable_and_not_joined_to_new_rlc_generation(monkeypatch,tmp_path):
    monkeypatch.setattr(ui,"RESEARCH",_fixture(tmp_path))
    ui._p4_history_project.cache_clear()
    rows=_get("/api/v2/candidate-workspace/RLCUSDT/history").json()["events"]
    historical=next(x for x in rows if x["event"]=="CANONICAL_READY_EMITTED")
    current=next(x for x in rows if x["opportunity_id"]=="UO-RLC-NEW")
    assert historical["opportunity_id"]=="UO-RLC-OLDER"
    assert historical["generation_id"]=="UG-OLD"
    assert historical["plan_hash"]=="HASH-OLD" and historical["signal_id"]=="BSP-OLD"
    assert historical["authority"]=="HISTORICAL_CANONICAL_EVENT_ONLY"
    assert historical["historical_detection_price"] is None
    assert current["generation_id"] is None and current["plan_hash"] is None
    assert not historical["exact_cross_source_link"]


def test_unlinked_sonar_decision_cannot_inherit_opportunity_id(monkeypatch,tmp_path):
    monkeypatch.setattr(ui,"RESEARCH",_fixture(tmp_path))
    ui._p4_history_project.cache_clear()
    rows=_get("/api/v2/candidate-workspace/RLCUSDT/history?source=SONAR_DECISION").json()["events"]
    assert len(rows)==1
    assert rows[0]["sonar_decision_id"]=="SD-RLC"
    assert rows[0]["to"]=="BREAKOUT_CONFIRMATION"
    assert rows[0]["opportunity_id"] is None and rows[0]["generation_id"] is None
    assert rows[0]["authority"]=="OBSERVATION_ONLY"


def test_bounded_pagination_sorted_desc_and_filter(monkeypatch,tmp_path):
    monkeypatch.setattr(ui,"RESEARCH",_fixture(tmp_path))
    ui._p4_history_project.cache_clear()
    first=_get("/api/v2/candidate-workspace/RLC/history?limit=2&offset=0").json()
    second=_get("/api/v2/candidate-workspace/RLCUSDT/history?limit=2&offset=2").json()
    assert first["symbol"]=="RLCUSDT" and first["has_more"]
    assert [x["observed_at"] for x in first["events"]+second["events"]]==sorted([x["observed_at"] for x in first["events"]+second["events"]],reverse=True)
    only=_get("/api/v2/candidate-workspace/RLCUSDT/history?source=FAST_STRENGTH").json()
    assert only["total_retained_in_projection"]==2
    assert all(x["source"]=="FAST_STRENGTH" for x in only["events"])


def test_invalid_symbol_filter_offset_and_limit_fail_closed(monkeypatch,tmp_path):
    monkeypatch.setattr(ui,"RESEARCH",_fixture(tmp_path))
    for path in ("/api/v2/candidate-workspace/USDT/history", "/api/v2/candidate-workspace/RLCUSDT/history?limit=999", "/api/v2/candidate-workspace/RLCUSDT/history?offset=-1", "/api/v2/candidate-workspace/RLCUSDT/history?source=../FAST"):
        assert _get(path).status_code==400


def test_no_history_returns_unavailable_not_a_synthetic_card(monkeypatch,tmp_path):
    monkeypatch.setattr(ui,"RESEARCH",_fixture(tmp_path))
    ui._p4_history_project.cache_clear()
    result=_get("/api/v2/candidate-workspace/UNKNOWNUSDT/history").json()
    assert result["events"]==[] and result["history_status"]=="EVIDENCE_UNAVAILABLE"
    assert result["historical_price_status"]=="HISTORICAL_PRICE_UNAVAILABLE"


def test_missing_journal_and_corruption_produce_partial_or_unavailable(monkeypatch,tmp_path):
    root=_fixture(tmp_path)
    (root/"spot_v4_fast_strength_ingress_v1"/"events.jsonl").unlink()
    (root/"spot_v4_sonar_entry_decision_v1"/"events.jsonl").write_text("{bad-json}\n")
    monkeypatch.setattr(ui,"RESEARCH",root)
    ui._p4_history_project.cache_clear()
    result=_get("/api/v2/candidate-workspace/RLCUSDT/history").json()
    assert result["history_status"]=="PARTIAL"
    assert result["coverage"][0]["status"]=="EVIDENCE_UNAVAILABLE"
    assert result["coverage"][1]["scan_truncated_or_limited"]


def test_byte_limit_partial_does_not_claim_first_ever(monkeypatch,tmp_path):
    root=_fixture(tmp_path)
    monkeypatch.setattr(ui,"RESEARCH",root)
    monkeypatch.setattr(ui,"_P4_HISTORY_MAX_BYTES_PER_SOURCE",100)
    ui._p4_history_project.cache_clear()
    result=_get("/api/v2/candidate-workspace/RLCUSDT/history").json()
    assert result["history_status"] in ("PARTIAL", "EVIDENCE_UNAVAILABLE")
    assert any(x["scan_truncated_or_limited"] for x in result["coverage"])
    assert "Earliest" in result["notice"]


def test_journals_are_never_written_and_source_is_fixed_allowlist(monkeypatch,tmp_path):
    import hashlib
    root=_fixture(tmp_path)
    checks={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in root.rglob("events.jsonl")}
    monkeypatch.setattr(ui,"RESEARCH",root)
    ui._p4_history_project.cache_clear()
    for sym in ("RLCUSDT","MAGICUSDT","UNKNOWNUSDT"):
        assert _get("/api/v2/candidate-workspace/"+sym+"/history").status_code==200
    assert checks=={str(x):hashlib.sha256(x.read_bytes()).hexdigest() for x in root.rglob("events.jsonl")}
    assert len(ui._P4_HISTORY_SOURCES)==6


def test_magic_shadow_not_promoted_by_same_symbol(monkeypatch,tmp_path):
    monkeypatch.setattr(ui,"RESEARCH",_fixture(tmp_path))
    ui._p4_history_project.cache_clear()
    result=_get("/api/v2/candidate-workspace/MAGICUSDT/history").json()
    assert result["current_ready_authority"]=="NONE"
    sonar=next(x for x in result["events"] if x["source"]=="SONAR_DECISION")
    assert sonar["to"]=="DIRECT_ENTRY" and sonar["opportunity_id"] is None
    assert sonar["generation_id"] is None and sonar["plan_hash"] is None


def test_lumia_from_real_symbol_search_remains_observational(monkeypatch,tmp_path):
    root=_fixture(tmp_path)
    path=root/"spot_v4_sonar_entry_decision_v1"/"events.jsonl"
    with path.open("a") as f:
        f.write(json.dumps({"symbol":"LUMIAUSDT","observed_at":"2026-10-10T07:48:00Z","event":"ENTRY_DECISION_CHANGED","from":"WAIT_PULLBACK","to":"DIRECT_ENTRY","decision_id":"SD-LUMIA"})+"\n")
    monkeypatch.setattr(ui,"RESEARCH",root)
    ui._p4_history_project.cache_clear()
    data=_get("/api/v2/candidate-workspace/LUMIA/history").json()
    assert data['symbol']=='LUMIAUSDT' and data['read_only'] is True
    assert data['current_ready_authority']=='NONE' and data['execution_effect']=='NONE'
    assert len(data['events'])==1 and data['events'][0]['sonar_decision_id']=='SD-LUMIA'
    assert data['events'][0]['to']=='DIRECT_ENTRY'
    assert data['events'][0]['authority']=='OBSERVATION_ONLY'
    assert data['events'][0]['opportunity_id'] is None
    assert data['events'][0]['generation_id'] is None
    assert data['events'][0]['historical_detection_price'] is None


def test_selected_source_no_event_is_unavailable_not_global_available(monkeypatch,tmp_path):
    monkeypatch.setattr(ui,"RESEARCH",_fixture(tmp_path))
    ui._p4_history_project.cache_clear()
    data=_get('/api/v2/candidate-workspace/MAGICUSDT/history?source=CANONICAL_PLAN').json()
    assert data['selected_source']=='CANONICAL_PLAN'
    assert data['events']==[] and data['total_retained_in_projection']==0
    assert data['history_status']=='EVIDENCE_UNAVAILABLE'
    assert len(data['coverage'])==1 and data['coverage'][0]['source']=='CANONICAL_PLAN'
    assert data['coverage'][0]['events_for_symbol_in_inspected_bytes']==0


def test_current_membership_tracks_reconciliation_not_narrower_bs_candidate_flag():
    snapshot={'candidate_reconciliation':{'rows':[
        {'symbol':'PIXELUSDT','opportunity_id':'UO-PIXEL'},
        {'symbol':'ZKUSDT','opportunity_id':'UO-ZK'},
        {'symbol':'LUMIAUSDT','opportunity_id':'UO-LUMIA'},
    ]}}
    for sym in ('PIXELUSDT','ZKUSDT','LUMIAUSDT'):
        assert ui._p4_reconciliation_current_membership(snapshot,sym) is True
    for sym in ('RLCUSDT','ALTUSDT'):
        assert ui._p4_reconciliation_current_membership(snapshot,sym) is False
    assert ui._p4_reconciliation_current_membership({},'RLCUSDT') is None
    assert ui._p4_reconciliation_current_membership({'candidate_reconciliation':{'rows':None}},'LUMIAUSDT') is None
    assert ui._p4_reconciliation_current_membership({'candidate_reconciliation':{'rows':[None, 'LUMIAUSDT']}},'LUMIAUSDT') is False


def test_retained_events_older_than_2000_accessible_with_bounded_offset(monkeypatch,tmp_path):
    root=_fixture(tmp_path)
    p=root/'spot_v4_fast_strength_ingress_v1'/'events.jsonl'
    with p.open('a') as f:
        for i in range(2105):
            f.write(json.dumps({'symbol':'LUMIAUSDT','observed_at':f'2026-10-10T07:{i//60%60:02d}:{i%60:02d}Z','event':'FAST_STRENGTH_EPISODE_OPENED','episode_id':f'FSI-LUMIA-{i}'})+'\n')
    monkeypatch.setattr(ui,'RESEARCH',root)
    ui._p4_history_project.cache_clear()
    data=_get('/api/v2/candidate-workspace/LUMIAUSDT/history?source=FAST_STRENGTH&offset=2000&limit=40').json()
    assert data['total_retained_in_projection']==2105
    assert len(data['events'])==40 and data['has_more'] is True
    assert all(x['historical_detection_price'] is None for x in data['events'])
    assert _get('/api/v2/candidate-workspace/LUMIAUSDT/history?offset=18001').status_code==400



def test_workspace_api_exports_actual_reconciliation_member_and_asof(monkeypatch):
    """Browser current/historical flags must come from the actual Web GET."""
    captured = "2026-10-10T09:18:46.733902Z"
    payload = {
        "candidate_reconciliation": {
            "evaluated_at": captured,
            "rows": [{"symbol": "MAGICUSDT"}, {"symbol": "PIXELUSDT"}],
        },
        "market_movers": {},
        "ui": {},
    }
    monkeypatch.setattr(ui, "_snapshot_cached", lambda: payload)
    monkeypatch.setattr(ui.MARKET_MOVER_STREAM, "ensure_started", lambda *_: None)
    monkeypatch.setattr(
        ui.MARKET_MOVER_STREAM, "symbol_status",
        lambda symbol, refresh_if_empty=True: {"universe_ready": True, "supported": True},
    )
    monkeypatch.setattr(
        ui.MARKET_MOVER_STREAM, "snapshot", lambda top_n=1: {"freshness": {}},
    )
    monkeypatch.setattr(ui, "_candidate_deep_detail_payload", lambda symbol: {})

    present = ui.candidate_workspace_context("MAGICUSDT")
    absent = ui.candidate_workspace_context("RLCUSDT")
    assert present["bs"]["current_reconciliation_member"] is True
    assert absent["bs"]["current_reconciliation_member"] is False
    assert present["bs"]["current_reconciliation_evaluated_at"] == captured
    assert absent["bs"]["current_reconciliation_evaluated_at"] == captured

    # Broken or absent source is unknown, not fabricated as not-current.
    payload["candidate_reconciliation"] = {"evaluated_at": captured, "rows": None}
    unknown = ui.candidate_workspace_context("RLCUSDT")
    assert unknown["bs"]["current_reconciliation_member"] is None
    payload.pop("candidate_reconciliation")
    missing = ui.candidate_workspace_context("MAGICUSDT")
    assert missing["bs"]["current_reconciliation_member"] is None
    assert missing["bs"]["current_reconciliation_evaluated_at"] is None
