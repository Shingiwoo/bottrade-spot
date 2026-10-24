from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile

import pytest


def _load(path: Path, name: str):
    spec = importlib.util.spec_from_file_location(name, path)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


@pytest.fixture
def repo_root() -> Path:
    # Direct pytest execution of the historical Phase9C script assertions.
    return Path(__file__).resolve().parents[1]


@pytest.fixture
def mod(repo_root: Path):
    # Reuse the same exact source loader as historical run_all(), but keep
    # every test local and isolated. No runtime scheduler is called.
    return _load(
        repo_root / "scripts" / "spot_v4_bs_pure_discovery_refresh_v1.py",
        "spot_v4_bs_pure_discovery_refresh_v1_tested",
    )


def _obs(symbol: str, now: datetime, *, watch=False, armed=False, move=0.0, peak=0.0):
    return {
        "symbol": symbol,
        "first_discovered_at": (now - timedelta(minutes=20)).isoformat(),
        "last_observed_at": (now - timedelta(minutes=1)).isoformat(),
        "checkpoint_price": 1.0,
        "last_forward_return_pct": move,
        "max_forward_return_pct": peak,
        "first_watch_at": (now - timedelta(minutes=10)).isoformat() if watch else None,
        "first_armed_at": (now - timedelta(minutes=5)).isoformat() if armed else None,
    }


def test_selection_semantics(mod, tmp_path: Path):
    now = datetime(2026, 9, 23, 0, 0, tzinfo=UTC)
    tracker = tmp_path / "state" / "forward_high_mover_v4.json"
    tracker.parent.mkdir(parents=True)
    tracker.write_text("{}\n", encoding="utf-8")

    original_rows = mod.tracker_rows
    original_obs = mod.canonical_continuation_observations
    original_excluded = mod.is_excluded_spot_symbol
    try:
        mod.tracker_rows = lambda _: [{"dummy": True}]
        mod.canonical_continuation_observations = lambda _: {
            "AAAUSDT": _obs("AAAUSDT", now, armed=True, move=1.0),
            "BBBUSDT": _obs("BBBUSDT", now, watch=True, move=8.0),
            "CCCUSDT": _obs("CCCUSDT", now, move=20.0),
        }
        mod.is_excluded_spot_symbol = lambda _: False
        snap = mod._selection_snapshot(
            runtime_root=tmp_path,
            now=now,
            active_hours=8,
            max_symbols=2,
        )
    finally:
        mod.tracker_rows = original_rows
        mod.canonical_continuation_observations = original_obs
        mod.is_excluded_spot_symbol = original_excluded

    selected = [x for x in snap["candidates"] if x["selected"]]
    assert [x["symbol"] for x in selected] == ["AAAUSDT", "BBBUSDT"]
    assert snap["selection_policy"] == "PURE_BS_TWO_PASS_PRE_EXPANSION_PROXY_THEN_EXISTING_ACTIVE"
    assert snap["discovery_owner"] == "SPOT_V4_UNIFIED_BS"
    assert all(x["generation_episode_id"] is None for x in snap["candidates"])


def test_early_armed_candidates_receive_existing_slot_without_losing_active(mod, tmp_path: Path):
    # Same 60-slot production cap: one third previously unreachable early
    # candidates are admitted, while historical active leaders stay present.
    now = datetime(2026, 10, 24, 3, 0, tzinfo=UTC)
    tracker = tmp_path / "state" / "forward_high_mover_v4.json"
    tracker.parent.mkdir(parents=True)
    tracker.write_text("{}\\n", encoding="utf-8")
    rows = {}
    for i in range(60):
        row = _obs(f"ACTIVE{i:02d}USDT", now, armed=True,
                   move=25.0 - i * 0.15, peak=70.0 - i * 0.5)
        row["first_discovered_at"] = (now - timedelta(days=3)).isoformat()
        rows[row["symbol"]] = row
    for i in range(25):
        row = _obs(f"EARLY{i:02d}USDT", now, armed=True,
                   move=0.5, peak=1.0)
        row["first_discovered_at"] = (
            now - timedelta(minutes=1+i)).isoformat()
        rows[row["symbol"]] = row

    original_rows = mod.tracker_rows
    original_obs = mod.canonical_continuation_observations
    original_excluded = mod.is_excluded_spot_symbol
    try:
        mod.tracker_rows = lambda _: [{"dummy": True}]
        mod.canonical_continuation_observations = lambda _: rows
        mod.is_excluded_spot_symbol = lambda _: False
        snap = mod._selection_snapshot(
            runtime_root=tmp_path, now=now, active_hours=8, max_symbols=60)
    finally:
        mod.tracker_rows = original_rows
        mod.canonical_continuation_observations = original_obs
        mod.is_excluded_spot_symbol = original_excluded

    selected = [row for row in snap["candidates"] if row["selected"]]
    assert len(selected) == 60
    assert len([row for row in selected
                if row["symbol"].startswith("EARLY")]) == 20
    assert len([row for row in selected
                if row["symbol"].startswith("ACTIVE")]) == 40
    assert [row["symbol"] for row in selected[:3]] == [
        "EARLY00USDT", "EARLY01USDT", "EARLY02USDT",
    ]
    assert "ACTIVE00USDT" in {row["symbol"] for row in selected}
    assert selected[0]["ranking_move_pct"] == 1.0
    assert all(row["generation_episode_id"] is None for row in selected)
    assert snap["max_symbols"] == 60
    assert snap["selected_count"] == 60
    assert snap["production_gate_change"] == "NO"


def test_unarmed_nonmover_does_not_displace_existing_watch(mod, tmp_path: Path):
    now = datetime(2026, 10, 24, 3, 0, tzinfo=UTC)
    tracker = tmp_path / "state" / "forward_high_mover_v4.json"
    tracker.parent.mkdir(parents=True)
    tracker.write_text("{}\\n", encoding="utf-8")
    original_rows = mod.tracker_rows
    original_obs = mod.canonical_continuation_observations
    original_excluded = mod.is_excluded_spot_symbol
    try:
        mod.tracker_rows = lambda _: [{"dummy": True}]
        mod.canonical_continuation_observations = lambda _: {
            "UNARMEDUSDT": _obs("UNARMEDUSDT", now, move=0.0, peak=0.0),
            "WATCHUSDT": _obs("WATCHUSDT", now, watch=True, move=3.0, peak=3.0),
            "ARMEDUSDT": _obs("ARMEDUSDT", now, armed=True, move=10.0, peak=12.0),
        }
        mod.is_excluded_spot_symbol = lambda _: False
        snap = mod._selection_snapshot(
            runtime_root=tmp_path, now=now, active_hours=8, max_symbols=2)
    finally:
        mod.tracker_rows = original_rows
        mod.canonical_continuation_observations = original_obs
        mod.is_excluded_spot_symbol = original_excluded
    assert [r["symbol"] for r in snap["candidates"] if r["selected"]] == [
        "WATCHUSDT", "ARMEDUSDT",
    ]
    assert all(r["symbol"] != "UNARMEDUSDT" or not r["selected"]
               for r in snap["candidates"])


def test_source_mismatch_fails_closed(mod, tmp_path: Path):
    original = mod._source_parity
    try:
        mod._source_parity = lambda _: (False, {"x": {"pass": False}})
        result = mod.run(
            app_root=tmp_path,
            runtime_root=tmp_path,
            state_root=tmp_path / "out",
            now=datetime(2026, 9, 23, 0, 0, tzinfo=UTC),
        )
    finally:
        mod._source_parity = original
    assert result["status"] == "FAIL_CLOSED_SOURCE_BLOB_MISMATCH"


def test_fresh_tracker_reused_without_refresh(mod, tmp_path: Path):
    now = datetime(2026, 9, 23, 0, 0, tzinfo=UTC)
    tracker = tmp_path / "state" / "forward_high_mover_v4.json"
    tracker.parent.mkdir(parents=True)
    tracker.write_text("{}\n", encoding="utf-8")
    called = {"refresh": 0}

    originals = (
        mod._source_parity,
        mod._tracker_fresh,
        mod._selection_snapshot,
    )
    try:
        mod._source_parity = lambda _: (True, {"ok": {"pass": True}})
        mod._tracker_fresh = lambda *a, **k: (True, 5.0)
        mod._selection_snapshot = lambda **k: {
            "model": "SPOT_V4_SCHEDULER_POINT_IN_TIME_LEDGER_V1",
            "eligible_count": 3,
            "selected_count": 2,
        }

        def refresh_fn(**kwargs):
            called["refresh"] += 1
            return subprocess.CompletedProcess(args=[], returncode=0, stdout="", stderr="")

        result = mod.run(
            app_root=tmp_path,
            runtime_root=tmp_path,
            state_root=tmp_path / "out",
            now=now,
            refresh_fn=refresh_fn,
        )
    finally:
        mod._source_parity, mod._tracker_fresh, mod._selection_snapshot = originals

    assert result["status"] == "PASS"
    assert result["refreshed"] is False
    assert called["refresh"] == 0


def test_stale_tracker_refreshes(mod, tmp_path: Path):
    now = datetime(2026, 9, 23, 0, 0, tzinfo=UTC)
    calls = {"fresh": 0, "refresh": 0}
    originals = (
        mod._source_parity,
        mod._tracker_fresh,
        mod._selection_snapshot,
    )
    try:
        mod._source_parity = lambda _: (True, {"ok": {"pass": True}})

        def fresh(*args, **kwargs):
            calls["fresh"] += 1
            return (False, 30.0) if calls["fresh"] == 1 else (True, 1.0)

        mod._tracker_fresh = fresh
        mod._selection_snapshot = lambda **k: {
            "model": "SPOT_V4_SCHEDULER_POINT_IN_TIME_LEDGER_V1",
            "eligible_count": 8,
            "selected_count": 8,
        }

        def refresh_fn(**kwargs):
            calls["refresh"] += 1
            return subprocess.CompletedProcess(args=[], returncode=0, stdout="ok", stderr="")

        result = mod.run(
            app_root=tmp_path,
            runtime_root=tmp_path,
            state_root=tmp_path / "out",
            now=now,
            refresh_fn=refresh_fn,
        )
    finally:
        mod._source_parity, mod._tracker_fresh, mod._selection_snapshot = originals

    assert result["status"] == "PASS"
    assert result["refreshed"] is True
    assert calls["refresh"] == 1


def test_phase1_uses_bs_owned_snapshot(repo_root: Path):
    src = (repo_root / "scripts" / "spot_v4_unified_opportunity_v1.py").read_text()
    assert "spot_v4_bs_pure_discovery_refresh_v1/latest.json" in src
    assert 'suffix.lower() == ".jsonl"' in src


def test_unified_scheduler_orders_both_discovery_modules(repo_root: Path):
    src = (repo_root / "scripts" / "spot_v4_strategy_matrix_shadow_v1.py").read_text()
    pure = src.index("pure_discovery_sidecar = _run_bs_pure_discovery_sidecar")
    fresh = src.index("fresh_discovery_sidecar = _run_bs_fresh_rotation_sidecar")
    fast_strength = src.index("fast_strength_ingress_sidecar = _run_fast_strength_ingress_sidecar")
    phase1 = src.index("sidecar = _run_unified_opportunity_sidecar")
    assert pure < fresh < fast_strength < phase1
    assert 'str(pure_discovery_sidecar.get("status") or "") == "PASS"' in src
    assert 'str(fresh_discovery_sidecar.get("status") or "") == "PASS"' in src


def run_all(repo_root: Path):
    mod = _load(
        repo_root / "scripts" / "spot_v4_bs_pure_discovery_refresh_v1.py",
        "spot_v4_bs_pure_discovery_refresh_v1_tested",
    )
    with tempfile.TemporaryDirectory() as d:
        test_selection_semantics(mod, Path(d))
    with tempfile.TemporaryDirectory() as d:
        test_source_mismatch_fails_closed(mod, Path(d))
    with tempfile.TemporaryDirectory() as d:
        test_fresh_tracker_reused_without_refresh(mod, Path(d))
    with tempfile.TemporaryDirectory() as d:
        test_stale_tracker_refreshes(mod, Path(d))
    test_phase1_uses_bs_owned_snapshot(repo_root)
    test_unified_scheduler_orders_both_discovery_modules(repo_root)


if __name__ == "__main__":
    run_all(Path(__file__).resolve().parents[1])
    print("PHASE9C_UNIFIED_DISCOVERY_TARGETED_TESTS=6/6 PASS")
