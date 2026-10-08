from __future__ import annotations

from copy import deepcopy
from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path
import pytest

from screener_v33.spot_v4.macro_m9f_canary_archive_v1 import (
    prepare_m9f_canary_archive,write_m9f_canary_archive,
    audit_m9f_canary_archive,M9FCanaryArchiveError
)
from screener_v33.spot_v4.macro_m9f_checkpoint_dryrun_v1 import evaluate_m9f_checkpoint_dryrun

NOW=datetime(2026,10,8,6,5,40,tzinfo=UTC)


def fixture():
    p=Path(__file__).parent/"test_spot_v4_macro_m9f_checkpoint_dryrun_v1.py"
    spec=importlib.util.spec_from_file_location("m9f_full_canary_fixture",p)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    event=mod._event("T+5M")
    dryrun=mod._run("T+5M")
    assert dryrun["status"]=="DRYRUN_M3_BUILT_NOT_PUBLISHED"
    return event,dryrun


def test_m9f_valid_intent_has_no_automatic_writes(tmp_path):
    event,dryrun=fixture()
    intent=prepare_m9f_canary_archive(dryrun,event_state=event)
    assert intent["status"]=="VALIDATED_CANARY_WRITE_INTENT"
    assert len(intent["snapshot_sha256"])==64
    assert intent["canonical_pointer_mutation"] is False
    assert list(tmp_path.iterdir())==[]


def test_immutable_canary_idempotent_and_never_publishes_latest(tmp_path):
    event,dryrun=fixture()
    intent=prepare_m9f_canary_archive(dryrun,event_state=event)
    root=tmp_path/"m9f_canary_v1"
    one=write_m9f_canary_archive(intent,canary_root=root,allow_canary_write=True)
    two=write_m9f_canary_archive(intent,canary_root=root,allow_canary_write=True)
    assert one["created"] is True
    assert two["created"] is False
    assert json.loads(Path(one["path"]).read_text())["reaction_snapshot_id"]==intent["reaction_snapshot_id"]
    assert not list(root.rglob("latest.json"))
    assert one["m3_production_published"] is False
    assert one["canonical_pointer_mutation"] is False


def test_canary_write_is_explicit_opt_in(tmp_path):
    event,dryrun=fixture()
    intent=prepare_m9f_canary_archive(dryrun,event_state=event)
    with pytest.raises(M9FCanaryArchiveError,match="OPT_IN_REQUIRED"):
        write_m9f_canary_archive(intent,canary_root=tmp_path/"m9f_canary_v1")
    assert list(tmp_path.iterdir())==[]


def test_canary_cannot_target_production_namespace(tmp_path):
    event,dryrun=fixture()
    intent=prepare_m9f_canary_archive(dryrun,event_state=event)
    with pytest.raises(M9FCanaryArchiveError,match="NON_CANARY_OUTPUT_FORBIDDEN"):
        write_m9f_canary_archive(intent,canary_root=tmp_path/"spot_v4_weekly_macro_context_v1",allow_canary_write=True)


def test_fail_closed_missing_official_actual():
    event,dryrun=fixture()
    event["actual_verified"]=False
    with pytest.raises(M9FCanaryArchiveError,match="OFFICIAL_ACTUAL_REQUIRED"):
        prepare_m9f_canary_archive(dryrun,event_state=event)


def test_wait_source_cannot_be_archived():
    event,dryrun=fixture()
    dryrun["status"]="WAIT_SOURCE"
    with pytest.raises(M9FCanaryArchiveError,match="COMPLETE_DRYRUN_REQUIRED"):
        prepare_m9f_canary_archive(dryrun,event_state=event)


@pytest.mark.parametrize("mutate",[
    lambda d:d["dryrun_m3_snapshot"]["event_id"].__class__("WRONG"),
])
def test_m2_m3_event_identity_must_match(mutate):
    event,dryrun=fixture()
    dryrun["dryrun_m3_snapshot"]["event_id"]="NOT-THIS-EVENT"
    with pytest.raises(M9FCanaryArchiveError,match="IDENTITY_MISMATCH"):
        prepare_m9f_canary_archive(dryrun,event_state=event)


def test_missing_source_leg_fails_closed():
    event,dryrun=fixture()
    dryrun["dryrun_m3_snapshot"]["source_manifest"].pop()
    with pytest.raises(M9FCanaryArchiveError,match="EIGHT_SOURCE"):
        prepare_m9f_canary_archive(dryrun,event_state=event)


def test_old_cross_market_timestamp_fails_future_gate():
    event,dryrun=fixture()
    dryrun["dryrun_m3_snapshot"]["source_manifest"][-1]["observed_at"]=(NOW+timedelta(seconds=5)).isoformat()
    with pytest.raises(M9FCanaryArchiveError,match="SOURCE_FROM_FUTURE"):
        prepare_m9f_canary_archive(dryrun,event_state=event)


def test_canonical_reaction_pointers_unmodified(tmp_path):
    event,dryrun=fixture()
    intent=prepare_m9f_canary_archive(dryrun,event_state=event)
    main=tmp_path/"spot_v4_weekly_macro_context_v1"
    main.mkdir()
    canonical=main/"latest_reaction_snapshot.json"
    canonical.write_text('{"canonical":true}')
    write_m9f_canary_archive(intent,canary_root=tmp_path/"research"/"m9f_canary_v1",allow_canary_write=True)
    assert canonical.read_text()=='{"canonical":true}'


def test_canary_cannot_overwrite_different_immutable_content(tmp_path):
    event,dryrun=fixture()
    intent=prepare_m9f_canary_archive(dryrun,event_state=event)
    root=tmp_path/"m9f_canary_v1"
    path=Path(write_m9f_canary_archive(intent,canary_root=root,allow_canary_write=True)["path"])
    path.write_text('{"wrong":"contents"}')
    with pytest.raises(M9FCanaryArchiveError,match="IMMUTABLE_CANARY_COLLISION"):
        write_m9f_canary_archive(intent,canary_root=root,allow_canary_write=True)


def test_tampered_content_hash_fails_without_writes(tmp_path):
    event,dryrun=fixture()
    intent=prepare_m9f_canary_archive(dryrun,event_state=event)
    intent["snapshot_content"]["btc"]["price"]=123
    with pytest.raises(M9FCanaryArchiveError,match="CANARY_CONTENT_TAMPERED"):
        write_m9f_canary_archive(intent,canary_root=tmp_path/"m9f_canary_v1",allow_canary_write=True)
    assert not list(tmp_path.iterdir())


def test_same_event_state_duplicate_source_is_rejected():
    event,dryrun=fixture()
    rows=dryrun["dryrun_m3_snapshot"]["source_manifest"]
    rows[-1]["series"]=rows[-2]["series"]
    with pytest.raises(M9FCanaryArchiveError,match="INVALID_OR_DUPLICATED_CROSS_SERIES"):
        prepare_m9f_canary_archive(dryrun,event_state=event)


def test_payload_nan_is_rejected(tmp_path):
    event,dryrun=fixture()
    dryrun["dryrun_m3_snapshot"]["btc"]["price"]=float("nan")
    with pytest.raises(ValueError):
        prepare_m9f_canary_archive(dryrun,event_state=event)


def test_symlink_root_blocked(tmp_path):
    event,dryrun=fixture()
    intent=prepare_m9f_canary_archive(dryrun,event_state=event)
    real=tmp_path/"real";real.mkdir()
    fake=tmp_path/"m9f_canary_v1"
    fake.symlink_to(real)
    with pytest.raises(M9FCanaryArchiveError,match="NON_CANARY_OUTPUT_FORBIDDEN"):
        write_m9f_canary_archive(intent,canary_root=fake,allow_canary_write=True)



def test_dryrun_canary_archive_recovery_audit(tmp_path):
    event,dryrun=fixture()
    intent=prepare_m9f_canary_archive(dryrun,event_state=event)
    canary=tmp_path/"m9f_canary_v1"
    assert audit_m9f_canary_archive(intent,canary_root=canary)["status"]=="ARCHIVE_MISSING"
    result=write_m9f_canary_archive(intent,canary_root=canary,allow_canary_write=True)
    assert audit_m9f_canary_archive(intent,canary_root=canary)["status"]=="ARCHIVE_VALID"
    Path(result["path"]).write_text("corrupted")
    assert audit_m9f_canary_archive(intent,canary_root=canary)["status"]=="ARCHIVE_TAMPERED"
    assert not list(canary.rglob("latest.json"))


def test_canary_rejects_stale_cross_source_after_dryrun():
    event,dryrun=fixture()
    dryrun["dryrun_m3_snapshot"]["source_manifest"][-1]["observed_at"]=(NOW-timedelta(minutes=20)).isoformat()
    with pytest.raises(M9FCanaryArchiveError,match="SOURCE_TOO_STALE_FOR_CHECKPOINT"):
        prepare_m9f_canary_archive(dryrun,event_state=event)


def test_canary_rejects_cross_manifest_observed_content_mismatch():
    event,dryrun=fixture()
    dryrun["dryrun_m3_snapshot"]["cross_market"]["us2y"]["observed_at"]=(NOW-timedelta(seconds=12)).isoformat()
    with pytest.raises(M9FCanaryArchiveError,match="CROSS_MANIFEST_CONTENT_MISMATCH"):
        prepare_m9f_canary_archive(dryrun,event_state=event)


def test_canary_rejects_snapshot_hash_unsupported_manual_price_change():
    event,dryrun=fixture()
    dryrun["dryrun_m3_snapshot"]["btc"]["price"]=97000.0
    with pytest.raises(M9FCanaryArchiveError,match="M3_HASH_IDENTITY_INVALID"):
        prepare_m9f_canary_archive(dryrun,event_state=event)


def test_canary_rejects_canonical_nested_output_directory(tmp_path):
    event,dryrun=fixture()
    intent=prepare_m9f_canary_archive(dryrun,event_state=event)
    forbidden=tmp_path/"spot_v4_weekly_macro_context_v1"/"m9f_canary_v1"
    with pytest.raises(M9FCanaryArchiveError,match="NON_CANARY_OUTPUT_FORBIDDEN"):
        write_m9f_canary_archive(intent,canary_root=forbidden,allow_canary_write=True)



@pytest.mark.parametrize("checkpoint",["T0","T+5M","T+15M","T+1H","T+4H"])
def test_all_five_canary_checkpoints_archive_in_isolation(checkpoint,tmp_path):
    path=Path(__file__).parent/"test_spot_v4_macro_m9f_checkpoint_dryrun_v1.py"
    spec=importlib.util.spec_from_file_location("m9f_all_checkpoint_fixture",path)
    mod=importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    event=mod._event(checkpoint)
    dryrun=mod._run(checkpoint)
    intent=prepare_m9f_canary_archive(dryrun,event_state=event)
    root=tmp_path/"m9f_canary_v1"
    a=write_m9f_canary_archive(intent,canary_root=root,allow_canary_write=True)
    assert a["created"] is True
    assert audit_m9f_canary_archive(intent,canary_root=root)["status"]=="ARCHIVE_VALID"
    assert not list(tmp_path.rglob("latest_reaction_snapshot.json"))