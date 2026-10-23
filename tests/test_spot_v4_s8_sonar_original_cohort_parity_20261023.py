"""Three tiny offline fixtures; no production data or Binance requests."""
import hashlib
import json

import pytest

from scripts.ops.spot_v4_s8_sonar_original_nine_file_parity_v1 import (
    EXPECTED_NAMES, ParityDenied, verify,
)


@pytest.fixture
def pair(tmp_path):
    backup=tmp_path/"archive";backup.mkdir()
    live=tmp_path/"live";live.mkdir()
    files={name:{"created":"archive"} for name in EXPECTED_NAMES}
    files["audit.json"]={
        "sonar_forward_outcome":{
            "legacy_v1_counts":{"registrations":2},
            "causal_v2_counts":{"pulse_registrations":1},
        }}
    files["forward_state.json"]={"registrations":{"v1a":{}, "v1b":{}}}
    files["forward_latest.json"]={
        "counts":{"registrations":2},
        "rows":[{"pulse_id":"v1a"},{"pulse_id":"v1b"}]}
    files["forward_v2_state.json"]={"registrations":{"v2a":{}}}
    files["forward_v2_latest.json"]={
        "counts":{"pulse_registrations":1},
        "rows":[{"pulse_id":"v2a"}]}
    descriptors={}
    for name,value in files.items():
        data=json.dumps(value,sort_keys=True).encode()
        for d in (backup,live):(d/name).write_bytes(data)
        descriptors[name]={"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
    (backup/"backup_manifest.json").write_text(json.dumps({
        "migration_authorized":False,"source":str(live),
        "file_hashes":descriptors}))
    return backup,live


def test_full_nine_file_parity_and_both_row_id_cohorts(pair):
    result=verify(*pair)
    assert result["verified_file_count"]==9
    assert result["v1_registration_ids_matched"]==2
    assert result["v2_registration_ids_matched"]==1
    assert result["original_backup_migration_required"] is False
    assert result["sonar_live_producer_pass"] is False


def test_one_live_file_drift_is_rejected(pair):
    backup,live=pair
    (live/"latest.json").write_text('{"tampered":true}')
    with pytest.raises(ParityDenied):
        verify(backup,live)


def test_duplicate_or_missing_registration_row_rejected(pair):
    backup,live=pair
    obj=json.loads((live/"forward_latest.json").read_text())
    obj["rows"][1]["pulse_id"]="v1a"
    data=json.dumps(obj,sort_keys=True).encode()
    (live/"forward_latest.json").write_bytes(data)
    (backup/"forward_latest.json").write_bytes(data)
    manifest=json.loads((backup/"backup_manifest.json").read_text())
    manifest["file_hashes"]["forward_latest.json"]={
        "bytes":len(data),"sha256":hashlib.sha256(data).hexdigest()}
    (backup/"backup_manifest.json").write_text(json.dumps(manifest))
    with pytest.raises(ParityDenied,match="correspondence"):
        verify(backup,live)
