from __future__ import annotations
import json
from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from screener_v33.spot_v4.macro_baseline_v1 import publish_baseline
from screener_v33.spot_v4.macro_revision_v1 import (
    prepare_revision, publish_revision, MacroRevisionValidationError
)
from test_spot_v4_macro_revision_m7 import baseline as old_baseline, revision_payload

W42 = Path(__file__).resolve().parents[1] / "research/weekly_macro_w42_preflight/MW-2026-W42-CANARY-v1.json"

def test_w42_revision_sop14_accepted_and_historical_m7_preserved():
    with TemporaryDirectory() as td:
        root=Path(td)/"research"
        w41=old_baseline()
        publish_baseline(w41,state_root=root,activated_at=datetime(2026,10,4,14,1,tzinfo=UTC))
        old=prepare_revision(revision_payload(w41),baseline=w41)
        publish_revision(old,state_root=root,activated_at=datetime(2026,10,9,13,26,tzinfo=UTC))
        frozen=(root/"revisions"/(old["revision_id"]+".json")).read_bytes()
        w42=json.loads(W42.read_text())
        publish_baseline(w42,state_root=root,activated_at=datetime(2026,10,11,17,2,tzinfo=UTC))
        row=revision_payload(w42,revision_id="MR-W42-001",path_status="MINOR_REVISE")
        row["sop_version"]=w42["sop_version"]
        row["generated_at"]="2026-10-14T12:55:00+00:00"
        row["generated_at_wib"]="2026-10-14T19:55:00+07:00"
        row["source_macro_context_as_of"]="2026-10-14T12:45:00+00:00"
        row["source_event_state_id"]="MES-W42-CPI"
        row["source_reaction_snapshot_id"]="MRS-W42-CPI"
        fresh=prepare_revision(row,baseline=w42)
        response=publish_revision(fresh,state_root=root,activated_at=datetime(2026,10,14,12,56,tzinfo=UTC))
        assert response.revision_number==1
        assert response.revision_id=="MR-W42-001"
        assert (root/"revisions"/(old["revision_id"]+".json")).read_bytes()==frozen
        pointer=json.loads((root/"macro_revision_active.json").read_text())
        assert pointer["revision_id"]=="MR-W42-001"
def test_m7_cannot_claim_wrong_sop_for_w42():
    w42=json.loads(W42.read_text())
    x=revision_payload(w42,revision_id="MR-W42-002")
    x["sop_version"]="SOP_WEEKLY_MACRO_BTC_V1_1"
    try:prepare_revision(x,baseline=w42)
    except MacroRevisionValidationError as exc:
        assert "sop_version:MISMATCH_ACTIVE_BASELINE_SOP" in str(exc)
    else:raise AssertionError("MISMATCH_WAS_ACCEPTED")
def test_m7_rejects_unknown_sop_version():
    w42=json.loads(W42.read_text())
    x=revision_payload(w42)
    x["sop_version"]="SOP_WEEKLY_MACRO_BTC_V99"
    try:prepare_revision(x,baseline=w42)
    except MacroRevisionValidationError as exc:
        assert "sop_version:UNSUPPORTED_CANONICAL_VERSION" in str(exc)
    else:raise AssertionError("UNKNOWN_SOP_ACCEPTED")
