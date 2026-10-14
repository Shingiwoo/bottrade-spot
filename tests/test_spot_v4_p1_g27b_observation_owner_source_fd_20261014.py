"""G2.7B isolated observer source verification; nonroot fixtures, no approval."""
from datetime import datetime, timedelta, timezone
import json
import os
from pathlib import Path

import pytest

from scripts.ops.spot_v4_s8_p1_g27_canonical_owner_source_read_20261014 import (
    OWNER_MODELS, _digest,
)
from scripts.ops.spot_v4_p1_g27b_observation_owner_source_fd_v1_20261014 import (
    ObservationOwnerRejected, _read_four_at_state_fd,
    require_root_observer_owner_sources, verify_four_observer_packets,
)

T = datetime(2026, 10, 14, 12, 0, tzinfo=timezone.utc)
TS = T.isoformat()


@pytest.fixture
def source(tmp_path):
    state = tmp_path / "obs"
    state.mkdir(mode=0o700)
    research = state / "research"
    research.mkdir(mode=0o700)
    packets, paths, hashes = {}, {}, {}
    for name, (folder, model, field, timestamp) in OWNER_MODELS.items():
        p = research / folder
        p.mkdir(mode=0o700)
        row = {
            "symbol": "BTCUSDT", "opportunity_id": "episode-01",
            "market_context_id": "mc-01", "source": name,
        }
        if name == "market_context":
            row["market_data_as_of"] = TS
        packet = {"model": model, field: [row], timestamp: TS}
        latest = p / "latest.json"
        latest.write_text(json.dumps(packet))
        latest.chmod(0o600)
        packets[name] = packet
        paths[name] = latest
        hashes[name] = _digest(row)
    hashes.update(native_htf="a" * 64, stage_fact="b" * 64)
    return state, packets, paths, {"symbol": "BTCUSDT", "source_packet_sha256": hashes}


def pure(source, *, at=TS):
    return verify_four_observer_packets(
        packets=source[1], witness=source[3], checked_at=at)


def physical(source):
    fd = os.open(source[0], os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        return _read_four_at_state_fd(fd, uid=os.geteuid(), gid=os.getegid())
    finally:
        os.close(fd)


def test_fresh_four_owner_content_matching_does_not_issue_any_authority(source):
    r = pure(source)
    assert r["matched_owner_count"] == 4
    assert len(r["packet_family_sha256"]) == 64
    for key in (
        "root_fd_origin_checked", "market_issuer_authenticated",
        "native_htf_independently_verified", "stage_fact_independently_verified",
        "root_prior_ledger_verified", "root_signed_receipt_committed",
        "p1_runtime_acceptance_authorized",
    ):
        assert r[key] is False
    assert r["decision_authority"] == "NONE"


def test_no_delegated_root_entrypoint_for_nonroot(source):
    with pytest.raises(ObservationOwnerRejected, match="ROOT_SUPERVISOR_REQUIRED"):
        require_root_observer_owner_sources(witness=source[3])


def test_real_fd_fixture_reads_all_four_files_without_root_identity_claim(source):
    original = physical(source)
    assert original == source[1]
    r = verify_four_observer_packets(packets=original, witness=source[3], checked_at=TS)
    assert r["root_fd_origin_checked"] is False


@pytest.mark.parametrize("name", sorted(OWNER_MODELS))
def test_each_changed_signed_row_hash_denied(source, name):
    source[1][name][OWNER_MODELS[name][2]][0]["source"] = "corrupt"
    with pytest.raises(ObservationOwnerRejected, match="ROW_NOT_UNIQUE"):
        pure(source)


@pytest.mark.parametrize("name", sorted(OWNER_MODELS))
def test_no_forged_snapshot_age(source, name):
    field = OWNER_MODELS[name][3]
    source[1][name][field] = (T-timedelta(seconds=901)).isoformat()
    with pytest.raises(ObservationOwnerRejected, match="OWNER_STALE"):
        pure(source)


def test_cross_owner_market_context_id_drift_denied(source):
    name = "phase3"
    row = source[1][name][OWNER_MODELS[name][2]][0]
    row["market_context_id"] = "mc-02"
    source[3]["source_packet_sha256"][name] = _digest(row)
    with pytest.raises(ObservationOwnerRejected, match="CONTEXT_DRIFT"):
        pure(source)


def test_missing_market_context_id_denied(source):
    name = "generation"
    row = source[1][name][OWNER_MODELS[name][2]][0]
    row.pop("market_context_id")
    source[3]["source_packet_sha256"][name] = _digest(row)
    with pytest.raises(ObservationOwnerRejected, match="CONTEXT_ID_MISSING"):
        pure(source)


def test_other_opportunity_id_denied_even_with_consistent_row_digest(source):
    row = source[1]["generation"]["contexts"][0]
    row["opportunity_id"] = "another-episode"
    source[3]["source_packet_sha256"]["generation"] = _digest(row)
    with pytest.raises(ObservationOwnerRejected, match="EPISODE_DRIFT"):
        pure(source)


def test_duplicate_episode_with_different_bytes_denied(source):
    source[1]["opportunity"]["opportunities"].append({
        **source[1]["opportunity"]["opportunities"][0], "extra": "dup"
    })
    with pytest.raises(ObservationOwnerRejected, match="DUPLICATE_EPISODE"):
        pure(source)


def test_market_as_of_stale_even_with_fresh_snapshot(source):
    row = source[1]["market_context"]["contexts"][0]
    row["market_data_as_of"] = (T-timedelta(seconds=901)).isoformat()
    source[3]["source_packet_sha256"]["market_context"] = _digest(row)
    with pytest.raises(ObservationOwnerRejected, match="MARKET_SOURCE_STALE"):
        pure(source)


def test_all_snapshots_fresh_but_cross_owner_skew_rejected(source):
    source[1]["phase3"]["evaluated_at"] = (T-timedelta(seconds=185)).isoformat()
    with pytest.raises(ObservationOwnerRejected, match="SNAPSHOT_SKEW"):
        pure(source)


def test_nonhex_client_digest_cannot_be_attestation(source):
    source[3]["source_packet_sha256"]["native_htf"] = "notsha"
    with pytest.raises(ObservationOwnerRejected, match="DIGEST_SCHEMA"):
        pure(source)


def test_other_owner_model_rejected(source):
    source[1]["generation"]["model"] = "UNTRUSTED_SOURCE"
    with pytest.raises(ObservationOwnerRejected, match="MODEL_DRIFT"):
        pure(source)


def test_empty_snapshot_fails_closed(source):
    source[1]["opportunity"]["opportunities"] = []
    with pytest.raises(ObservationOwnerRejected, match="MODEL_DRIFT"):
        pure(source)


@pytest.mark.parametrize("name", ["opportunity", "market_context", "phase3", "generation"])
def test_source_file_mode_644_not_allowed_for_new_observer(source, name):
    source[2][name].chmod(0o644)
    with pytest.raises(ObservationOwnerRejected, match="SNAPSHOT_OWNER_OR_MODE_DRIFT"):
        physical(source)


def test_symlink_final_file_rejected(source):
    source[2]["opportunity"].unlink()
    source[2]["opportunity"].symlink_to(source[2]["market_context"])
    with pytest.raises(OSError):
        physical(source)


def test_group_writable_state_denied(source):
    source[0].chmod(0o770)
    with pytest.raises(ObservationOwnerRejected, match="DIRECTORY_OWNER_OR_MODE_DRIFT"):
        physical(source)


def test_group_writable_nested_directory_denied(source):
    folder = source[2]["generation"].parent
    folder.chmod(0o770)
    with pytest.raises(ObservationOwnerRejected, match="DIRECTORY_OWNER_OR_MODE_DRIFT"):
        physical(source)


def test_hardlinked_source_snapshot_denied(source):
    hardcopy = source[2]["opportunity"].parent / "other.json"
    os.link(source[2]["opportunity"], hardcopy)
    with pytest.raises(ObservationOwnerRejected, match="SNAPSHOT_OWNER_OR_MODE_DRIFT"):
        physical(source)


def test_duplicate_json_keys_denied_on_fd_read(source):
    source[2]["opportunity"].write_text('{"model":"X","model":"Y"}')
    with pytest.raises(ObservationOwnerRejected, match="DUPLICATE_JSON_KEY"):
        physical(source)


def test_json_nan_denied_on_fd_read(source):
    source[2]["opportunity"].write_text('{"value":NaN}')
    with pytest.raises(ObservationOwnerRejected, match="NONFINITE_NUMBER"):
        physical(source)


@pytest.mark.parametrize("collision", ["uid_alias", "gid_alias"])
def test_observer_nss_alias_collision_rejected_before_state_open(monkeypatch, source, collision):
    from types import SimpleNamespace
    from scripts.ops import spot_v4_p1_g27b_observation_owner_source_fd_v1_20261014 as mod

    monkeypatch.setattr(mod.os, "geteuid", lambda: 0)
    monkeypatch.setattr(mod.pwd, "getpwnam", lambda name: SimpleNamespace(
        pw_name=name, pw_uid=1105, pw_gid=1106))
    monkeypatch.setattr(mod.grp, "getgrnam", lambda name: SimpleNamespace(
        gr_name=name, gr_gid=1106))
    monkeypatch.setattr(mod.pwd, "getpwuid", lambda uid: SimpleNamespace(
        pw_name="old_user" if collision == "uid_alias" else mod.OWNER))
    monkeypatch.setattr(mod.grp, "getgrgid", lambda gid: SimpleNamespace(
        gr_name="old_group" if collision == "gid_alias" else mod.OWNER))
    def _refuse(*args, **kwargs):
        pytest.fail("Unsafe state path opened before NSS verification")
    monkeypatch.setattr(mod, "_open_fixed_state", _refuse)
    with pytest.raises(ObservationOwnerRejected, match="NSS_ID_ALIAS_COLLISION"):
        mod.require_root_observer_owner_sources(witness=source[3])
