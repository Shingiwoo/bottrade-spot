from __future__ import annotations

import importlib.util
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
import subprocess


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_bs_fresh_rotation_refresh_v1.py"
SPEC = importlib.util.spec_from_file_location("spot_v4_bs_fresh_rotation_refresh_v1", SCRIPT)
assert SPEC and SPEC.loader
MOD = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MOD)


def _payload(captured: datetime) -> dict:
    return {
        "metadata": {
            "model": "FRESH_ROTATION_TOP10_V1_2",
            "captured_at_utc": captured.isoformat(),
        },
        "candidates": [{"symbol": "AAAUSDT"}],
        "candidate_pool": [{"symbol": "AAAUSDT"}, {"symbol": "BBBUSDT"}],
    }


def test_fresh_snapshot_is_reused(tmp_path: Path) -> None:
    now = datetime(2026, 9, 23, 0, 0, tzinfo=UTC)
    snapshot = tmp_path / "fresh.json"
    snapshot.write_text(json.dumps(_payload(now - timedelta(minutes=5))), encoding="utf-8")

    called = {"runner": 0}

    def runner(*args, **kwargs):
        called["runner"] += 1
        raise AssertionError("scanner must not run for a fresh snapshot")

    summary = MOD.run(
        source_root=tmp_path,
        snapshot_path=snapshot,
        state_root=tmp_path / "state",
        expected_source_sha="abc",
        max_age_minutes=12,
        now=now,
        source_head_fn=lambda _: "abc",
        runner=runner,
    )

    assert summary["status"] == "PASS"
    assert summary["refreshed"] is False
    assert summary["refresh_reason"] == "SNAPSHOT_FRESH"
    assert called["runner"] == 0


def test_stale_snapshot_is_refreshed(tmp_path: Path) -> None:
    now = datetime(2026, 9, 23, 0, 0, tzinfo=UTC)
    snapshot = tmp_path / "fresh.json"
    snapshot.write_text(json.dumps(_payload(now - timedelta(minutes=30))), encoding="utf-8")
    source_root = tmp_path / "source"
    (source_root / "scripts").mkdir(parents=True)
    (source_root / "scripts" / "run_fresh_rotation_top10_v1.sh").write_text("#!/bin/bash\n", encoding="utf-8")

    def runner(args, **kwargs):
        snapshot.write_text(json.dumps(_payload(now)), encoding="utf-8")
        return subprocess.CompletedProcess(args=args, returncode=0, stdout="ok", stderr="")

    summary = MOD.run(
        source_root=source_root,
        snapshot_path=snapshot,
        state_root=tmp_path / "state",
        expected_source_sha="abc",
        max_age_minutes=12,
        now=now,
        source_head_fn=lambda _: "abc",
        runner=runner,
    )

    assert summary["status"] == "PASS"
    assert summary["refreshed"] is True
    assert summary["refresh_reason"] == "MISSING_OR_STALE"
    assert summary["top_n"] == 1
    assert summary["candidate_pool_n"] == 2


def test_source_sha_mismatch_fails_closed(tmp_path: Path) -> None:
    now = datetime(2026, 9, 23, 0, 0, tzinfo=UTC)
    summary = MOD.run(
        source_root=tmp_path,
        snapshot_path=tmp_path / "fresh.json",
        state_root=tmp_path / "state",
        expected_source_sha="expected",
        now=now,
        source_head_fn=lambda _: "different",
    )

    assert summary["status"] == "FAIL_CLOSED_SOURCE_SHA_MISMATCH"
    assert summary["refreshed"] is False


def test_scheduler_orders_fresh_rotation_before_phase1() -> None:
    source = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_strategy_matrix_shadow_v1.py"
    ).read_text(encoding="utf-8")

    fresh_pos = source.index("discovery_sidecar = _run_bs_fresh_rotation_sidecar")
    phase1_pos = source.index("sidecar = _run_unified_opportunity_sidecar")
    assert fresh_pos < phase1_pos
    assert 'upstream_status=str(discovery_sidecar.get("status") or "")' in source
