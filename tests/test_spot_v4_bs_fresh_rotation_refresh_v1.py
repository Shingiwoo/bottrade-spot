from __future__ import annotations

import importlib.util
import json
from datetime import UTC, datetime, timedelta
from pathlib import Path
import subprocess


SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "scripts"
    / "spot_v4_bs_fresh_rotation_refresh_v1.py"
)
SPEC = importlib.util.spec_from_file_location(
    "spot_v4_bs_fresh_rotation_refresh_v1",
    SCRIPT,
)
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
        "candidate_pool": [
            {"symbol": "AAAUSDT"},
            {"symbol": "BBBUSDT"},
        ],
    }


def test_fresh_snapshot_is_reused(tmp_path: Path) -> None:
    now = datetime(2026, 9, 23, 0, 0, tzinfo=UTC)
    snapshot = tmp_path / "fresh.json"
    snapshot.write_text(
        json.dumps(_payload(now - timedelta(minutes=5))),
        encoding="utf-8",
    )

    scanner = tmp_path / "scanner.py"
    scanner.write_text("print('x')\n", encoding="utf-8")
    runtime_python = tmp_path / "python"
    runtime_python.write_text("", encoding="utf-8")

    called = {"runner": 0}

    def runner(*args, **kwargs):
        called["runner"] += 1
        raise AssertionError("scanner must not run for a fresh snapshot")

    summary = MOD.run(
        scanner_path=scanner,
        runtime_python=runtime_python,
        client_path=tmp_path / "client.py",
        snapshot_path=snapshot,
        state_root=tmp_path / "state",
        expected_scanner_blob="abc",
        expected_client_blob="abc",
        max_age_minutes=12,
        now=now,
        blob_fn=lambda _: "abc",
        runner=runner,
    )

    assert summary["status"] == "PASS"
    assert summary["refreshed"] is False
    assert summary["refresh_reason"] == "SNAPSHOT_FRESH"
    assert summary["source_ownership"] == "BOTTRADE_SPOT_INTERNAL"
    assert summary["external_market_intelligence_runtime_dependency"] is False
    assert called["runner"] == 0


def test_stale_snapshot_is_refreshed(tmp_path: Path) -> None:
    now = datetime(2026, 9, 23, 0, 0, tzinfo=UTC)
    snapshot = tmp_path / "fresh.json"
    snapshot.write_text(
        json.dumps(_payload(now - timedelta(minutes=30))),
        encoding="utf-8",
    )
    scanner = tmp_path / "scanner.py"
    scanner.write_text("print('x')\n", encoding="utf-8")
    runtime_python = tmp_path / "python"
    runtime_python.write_text("", encoding="utf-8")

    def runner(args, **kwargs):
        snapshot.write_text(json.dumps(_payload(now)), encoding="utf-8")
        return subprocess.CompletedProcess(
            args=args,
            returncode=0,
            stdout="ok",
            stderr="",
        )

    summary = MOD.run(
        scanner_path=scanner,
        runtime_python=runtime_python,
        client_path=tmp_path / "client.py",
        snapshot_path=snapshot,
        state_root=tmp_path / "state",
        expected_scanner_blob="abc",
        expected_client_blob="abc",
        max_age_minutes=12,
        now=now,
        blob_fn=lambda _: "abc",
        runner=runner,
    )

    assert summary["status"] == "PASS"
    assert summary["refreshed"] is True
    assert summary["refresh_reason"] == "MISSING_OR_STALE"
    assert summary["top_n"] == 1
    assert summary["candidate_pool_n"] == 2


def test_scanner_blob_mismatch_fails_closed(tmp_path: Path) -> None:
    now = datetime(2026, 9, 23, 0, 0, tzinfo=UTC)
    scanner = tmp_path / "scanner.py"
    scanner.write_text("print('x')\n", encoding="utf-8")

    summary = MOD.run(
        scanner_path=scanner,
        runtime_python=tmp_path / "python",
        client_path=tmp_path / "client.py",
        snapshot_path=tmp_path / "fresh.json",
        state_root=tmp_path / "state",
        expected_scanner_blob="expected",
        expected_client_blob="different",
        now=now,
        blob_fn=lambda _: "different",
    )

    assert summary["status"] == "FAIL_CLOSED_SCANNER_BLOB_MISMATCH"
    assert summary["refreshed"] is False


def test_client_blob_mismatch_fails_closed(tmp_path: Path) -> None:
    now = datetime(2026, 9, 23, 0, 0, tzinfo=UTC)
    scanner = tmp_path / "scanner.py"
    client = tmp_path / "client.py"
    scanner.write_text("print('x')\n", encoding="utf-8")
    client.write_text("print('client')\n", encoding="utf-8")

    def blob_fn(path: Path) -> str:
        return "scanner-ok" if path == scanner else "client-different"

    summary = MOD.run(
        scanner_path=scanner,
        runtime_python=tmp_path / "python",
        client_path=client,
        snapshot_path=tmp_path / "fresh.json",
        state_root=tmp_path / "state",
        expected_scanner_blob="scanner-ok",
        expected_client_blob="client-expected",
        now=now,
        blob_fn=blob_fn,
    )

    assert summary["status"] == "FAIL_CLOSED_CLIENT_BLOB_MISMATCH"
    assert summary["refreshed"] is False


def test_internal_scanner_blob_is_pinned() -> None:
    repo_root = Path(__file__).resolve().parents[1]
    scanner = (
        repo_root
        / "scripts"
        / "spot_v4_bs_fresh_rotation_top10_v1.py"
    )
    client = repo_root / "screener_v33" / "client.py"
    assert MOD._git_blob(scanner) == MOD.EXPECTED_SCANNER_BLOB
    assert MOD._git_blob(client) == MOD.S8_EXPECTED_CLIENT_BLOB
    assert MOD.EXPECTED_CLIENT_BLOB == "b854d9364525b095bf88fa4557958aec87af88ed"
    assert MOD.DEFAULT_EXPECTED_CLIENT_BLOB == MOD.EXPECTED_CLIENT_BLOB


def test_scheduler_orders_fresh_rotation_before_phase1() -> None:
    source = (
        Path(__file__).resolve().parents[1]
        / "scripts"
        / "spot_v4_strategy_matrix_shadow_v1.py"
    ).read_text(encoding="utf-8")

    fresh_pos = source.index(
        "fresh_discovery_sidecar = _run_bs_fresh_rotation_sidecar"
    )
    phase1_pos = source.index("sidecar = _run_unified_opportunity_sidecar")
    assert fresh_pos < phase1_pos
    assert (
        'str(fresh_discovery_sidecar.get("status") or "") == "PASS"'
        in source
    )
