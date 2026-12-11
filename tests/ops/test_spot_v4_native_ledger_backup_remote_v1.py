"""Sandbox tests for the remote ledger backup (local-dir shim for rrsync)."""
from __future__ import annotations

import hashlib
import importlib.util
import json
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SPEC = importlib.util.spec_from_file_location(
    "remote_backup", ROOT / "scripts/ops/spot_v4_native_ledger_backup_remote_v1.py")
MODULE = importlib.util.module_from_spec(SPEC)
assert SPEC.loader is not None
SPEC.loader.exec_module(MODULE)


def _ledger(root: Path, segments: int = 3) -> dict:
    meta = root / "native_ledger_meta"
    meta.mkdir(parents=True)
    entries = []
    for index in range(1, segments + 1):
        name = f"native_pattern_lane_watch_receipts.part-{index:06d}.jsonl"
        data = b"".join(
            (json.dumps({"receipt_id": f"r{index}-{line}", "pad": "x" * 400}) + "\n").encode()
            for line in range(40))
        (root / name).write_bytes(data)
        entries.append({"segment_id": f"{index:06d}",
                        "sha256": hashlib.sha256(data).hexdigest(),
                        "size_bytes": len(data)})
    (meta / "segment_manifest.json").write_text(json.dumps({"segments": entries}))
    (root / "native_pattern_lane_watch_receipts.jsonl").write_bytes(
        (json.dumps({"active": True}) + "\n").encode())
    return {"segments": entries}


def _env(tmp_path: Path, *, budget: int | None = None) -> None:
    os.environ.update({
        "REMOTE_HOST": "backup@example.invalid",
        "REMOTE_PATH": "/srv/ledger",
        "REMOTE_WRITE_KEY": str(tmp_path / "write.key"),
        "REMOTE_READ_KEY": str(tmp_path / "read.key"),
        "REMOTE_QUOTA_BYTES": "10000000",
        "REMOTE_SANDBOX_ROOT": str(tmp_path / "remote"),
    })
    if budget is not None:
        os.environ["REMOTE_BUDGET_BYTES"] = str(budget)
    else:
        os.environ.pop("REMOTE_BUDGET_BYTES", None)


def _setup(tmp_path: Path, *, segments: int = 3, budget: int | None = None):
    ledger = tmp_path / "ledger"
    anchors = tmp_path / "anchors"
    anchors.mkdir()
    manifest = _ledger(ledger, segments)
    (anchors / "native-ledger-manifest-anchor.json").write_text(
        json.dumps({"segment_count": segments}))
    _env(tmp_path, budget=budget)
    return ledger, anchors, manifest


def test_push_creates_unique_sealed_and_fixed_slots(tmp_path):
    ledger, anchors, _manifest = _setup(tmp_path)
    config = MODULE.config_from_env()
    report = MODULE.push(config, ledger, anchors)
    assert report["status"] == "OK"
    remote = tmp_path / "remote"
    sealed = list((remote / "sealed").glob("*.part-*.jsonl.zst"))
    assert len(sealed) == 3
    assert len(list((remote / "sealed").glob("*.sha256"))) == 3
    # active: one hour slot + one daily slot; meta: manifest + anchor.
    assert len(list((remote / "active").iterdir())) == 2
    assert len(list((remote / "meta").iterdir())) == 2


def test_second_push_does_not_resend_or_grow_slots(tmp_path):
    ledger, anchors, _manifest = _setup(tmp_path)
    config = MODULE.config_from_env()
    MODULE.push(config, ledger, anchors)
    first = sorted(p.name for p in (tmp_path / "remote/active").iterdir())
    report = MODULE.push(config, ledger, anchors)
    second = sorted(p.name for p in (tmp_path / "remote/active").iterdir())
    assert report["skipped"] == 3
    assert first == second
    assert len(list((tmp_path / "remote/sealed").glob("*.part-*.jsonl.zst"))) == 3


def test_budget_violation_fails_and_deletes_nothing(tmp_path):
    ledger, anchors, _manifest = _setup(tmp_path, budget=10)
    config = MODULE.config_from_env()
    try:
        MODULE.push(config, ledger, anchors)
    except MODULE.RemoteError as exc:
        assert exc.code == MODULE.EXIT_BUDGET
        assert exc.reason == "REMOTE_BUDGET_EXCEEDED"
    else:  # pragma: no cover
        raise AssertionError("budget violation accepted")
    # Nothing was uploaded, so no unique data was deleted or created.
    assert not (tmp_path / "remote/sealed").exists() or not list(
        (tmp_path / "remote/sealed").glob("*.zst"))


def test_changed_byte_is_detected_on_restore(tmp_path):
    ledger, anchors, manifest = _setup(tmp_path)
    config = MODULE.config_from_env()
    MODULE.push(config, ledger, anchors)
    # verify() samples the newest segment (sealed[-1]).
    target = tmp_path / "remote/sealed" / (
        f"{sorted(ledger.glob(MODULE.SEALED_GLOB))[-1].name}.zst")
    data = bytearray(target.read_bytes())
    data[len(data) // 2] ^= 0xFF
    target.write_bytes(bytes(data))
    report = MODULE.verify(config, ledger, sample=1)
    assert report["status"] == "FAIL"
    assert any("REMOTE_SEGMENT_CORRUPT" in item for item in report["problems"])


def test_full_restore_matches_original_bytes(tmp_path):
    ledger, anchors, _manifest = _setup(tmp_path)
    config = MODULE.config_from_env()
    MODULE.push(config, ledger, anchors)
    report = MODULE.verify(config, ledger, sample=3)
    assert report["status"] == "PASS"
    segment = sorted(ledger.glob(MODULE.SEALED_GLOB))[0]
    restored = tmp_path / "restored.jsonl"
    import subprocess
    with restored.open("wb") as handle:
        subprocess.run(["zstd", "-d", "-c",
                        str(tmp_path / "remote/sealed" / f"{segment.name}.zst")],
                       stdout=handle, check=True)
    assert restored.read_bytes() == segment.read_bytes()


def test_network_failure_leaves_ledger_untouched(tmp_path):
    ledger, anchors, _manifest = _setup(tmp_path)
    before = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
              for p in ledger.glob(MODULE.SEALED_GLOB)}
    os.environ["REMOTE_SANDBOX_ROOT"] = str(tmp_path / "blocked")
    config = MODULE.config_from_env()
    # A file where the remote root should be makes mkdir fail.
    (tmp_path / "blocked").write_text("not a directory")
    try:
        MODULE.push(config, ledger, anchors)
    except (MODULE.RemoteError, OSError):
        pass
    after = {p.name: hashlib.sha256(p.read_bytes()).hexdigest()
             for p in ledger.glob(MODULE.SEALED_GLOB)}
    assert before == after


def test_healthcheck_round_trip(tmp_path):
    _setup(tmp_path)
    config = MODULE.config_from_env()
    report = MODULE.healthcheck(config)
    assert report["status"] == "PASS"
    assert report["bytes"] == 1024


def test_budget_defaults_to_eighty_percent_of_quota(tmp_path):
    _env(tmp_path)
    config = MODULE.config_from_env()
    assert config["budget_bytes"] == int(10_000_000 * 0.80)
