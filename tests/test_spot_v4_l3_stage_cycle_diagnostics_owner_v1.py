"""Existing Stage owner diagnostics are counters only, not trading state."""
from pathlib import Path
import json
import pytest

from scripts.spot_v4_unified_opportunity_v1 import (
    _publish_stage_cycle_diagnostics,
)


def test_zero_stage_event_is_observable_without_claiming_ready(tmp_path):
    result=_publish_stage_cycle_diagnostics(tmp_path, {
      "status":"PASS_RESEARCH_STAGE_RECEIPT_CYCLE",
      "evaluated_at":"2026-10-12T03:26:00+00:00",
      "checked":5,"receipts_appended":0,
      "blocker_counts":{"NO_CAUSAL_NEW_STAGE_EVENT":4,"GENERATION_START_TIME_OR_ID_INVALID":1},
      "secret_payload":"never publish",
    })
    path=tmp_path/"stage_provenance_cycle_diagnostics.json"
    assert json.loads(path.read_text())==result
    assert result["checked"]==5 and result["receipts_appended"]==0
    assert result["ready_mutation"] is result["paper_mutation"] is False
    assert result["stage_carryover_authorized"] is result["be_mutation"] is False
    assert "secret_payload" not in path.read_text()
    assert not (tmp_path/"stage_provenance_receipts.jsonl").exists()


def test_next_cycle_overwrites_operational_status_not_append(tmp_path):
    _publish_stage_cycle_diagnostics(tmp_path,{"status":"PASS_RESEARCH_STAGE_RECEIPT_CYCLE","checked":5})
    out=_publish_stage_cycle_diagnostics(tmp_path,{"status":"WAIT_SOURCE_PROVENANCE",
                        "reason":"GENERATION_SOURCE_STALE_OR_FUTURE","checked":0})
    assert out["checked"]==0 and out["receipts_appended"]==0
    assert json.loads((tmp_path/"stage_provenance_cycle_diagnostics.json").read_text())["status"]=="WAIT_SOURCE_PROVENANCE"


def test_symlink_root_or_destination_fail_closed_without_touching_target(tmp_path):
    target=tmp_path/"secret.json"
    target.write_text("ORIGINAL")
    real=tmp_path/"real";real.mkdir()
    fake=tmp_path/"fake";fake.symlink_to(real,target_is_directory=True)
    with pytest.raises(OSError):
        _publish_stage_cycle_diagnostics(fake,{"checked":1})
    (real/"stage_provenance_cycle_diagnostics.json").symlink_to(target)
    with pytest.raises(OSError):
        _publish_stage_cycle_diagnostics(real,{"checked":1})
    assert target.read_text()=="ORIGINAL"


def test_rejects_non_directory_owner_and_never_creates_it(tmp_path):
    missing=tmp_path/"new_state_root"
    with pytest.raises(OSError):
        _publish_stage_cycle_diagnostics(missing,{"checked":1})
    assert not missing.exists()


def test_existing_owner_runner_records_causal_stage_and_cycle_metrics(tmp_path,monkeypatch):
    """Synthetic fixture only; NOT proof of a natural production Stage."""
    from copy import deepcopy
    from types import SimpleNamespace
    import screener_v33.client as client
    import screener_v33.spot_v4.native_htf_structure_v1 as native_module
    from scripts.spot_v4_unified_opportunity_v1 import _record_stage_receipts
    from test_spot_v4_l3_stage_provenance_owner_receipt_v1 import fixture, NOW
    opp,mc,p3,gen,native=fixture()
    root=tmp_path/"spot_v4_unified_opportunity_v1"
    root.mkdir()
    snapshots={
      root/"latest.json":{"model":"SPOT_V4_UNIFIED_OPPORTUNITY_V1","opportunities":[opp]},
      tmp_path/"spot_v4_unified_market_context_v1/latest.json":{
        "model":"SPOT_V4_UNIFIED_MARKET_CONTEXT_V1","contexts":[mc]},
      tmp_path/"spot_v4_unified_invalidation_research_v1/latest.json":{
        "model":"SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1","contexts":[p3]},
      tmp_path/"spot_v4_unified_generation_requalification_v1/latest.json":{
        "model":"SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1",
        "evaluated_at":gen["evaluated_at"],"contexts":[gen]},
    }
    for path,source in snapshots.items():
        path.parent.mkdir(parents=True,exist_ok=True)
        path.write_text(json.dumps(source))
    monkeypatch.setattr(client,"BinancePublicClient",lambda:object())
    monkeypatch.setattr(native_module,"build_native_htf_structure",
       lambda **kwargs:deepcopy(native))
    assert _record_stage_receipts(SimpleNamespace(state_root=root),
       _test_evaluated_at=NOW+__import__("datetime").timedelta(seconds=10))==0
    diag=json.loads((root/"stage_provenance_cycle_diagnostics.json").read_text())
    assert diag["status"]=="PASS_RESEARCH_STAGE_RECEIPT_CYCLE"
    assert diag["checked"]==1 and diag["receipts_appended"]==1
    ledger=(root/"stage_provenance_receipts.jsonl").read_text().splitlines()
    assert len(ledger)==1
    assert json.loads(ledger[0])["stage"]=="PRE_GAINER"
    assert diag["ready_mutation"] is diag["paper_mutation"] is False


def test_existing_owner_reports_missing_upstream_without_faking_stage(tmp_path):
    from types import SimpleNamespace
    from scripts.spot_v4_unified_opportunity_v1 import _record_stage_receipts
    root=tmp_path/"spot_v4_unified_opportunity_v1"
    root.mkdir()
    assert _record_stage_receipts(SimpleNamespace(state_root=root))==0
    diag=json.loads((root/"stage_provenance_cycle_diagnostics.json").read_text())
    assert diag["status"]=="WAIT_SOURCE_PROVENANCE"
    assert diag["reason"]=="ORIGINAL_SOURCE_SNAPSHOT_MISSING"
    assert diag["receipts_appended"]==0
    assert not (root/"stage_provenance_receipts.jsonl").exists()
