from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
from pathlib import Path


def load_script():
    path = Path(__file__).resolve().parents[1] / "scripts" / "spot_v4_discovery_cycle_rc1.py"
    spec = importlib.util.spec_from_file_location("spot_v4_discovery_retention_contract_v1_tested", path)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _run_dir(root: Path, stamp: datetime) -> Path:
    path = root / f"run_{stamp.astimezone(UTC).strftime('%Y%m%dT%H%M%SZ')}"
    path.mkdir(parents=True)
    (path / "diagnostic.json").write_text("{}\n", encoding="utf-8")
    return path


def test_retention_contract_is_six_hours_with_24_run_floor() -> None:
    mod = load_script()
    assert mod.DISCOVERY_RUN_RETENTION_MODEL == "SPOT_V4_DISCOVERY_RUN_RETENTION_V1"
    assert mod.DISCOVERY_RUN_RETENTION_HOURS == 6
    assert mod.DISCOVERY_RUN_RETENTION_MIN_RUNS == 24


def test_retention_prunes_only_old_runs_outside_newest_24(tmp_path: Path) -> None:
    mod = load_script()
    now = datetime(2026, 9, 4, 10, 0, tzinfo=UTC)
    discovery = tmp_path / "discovery"
    discovery.mkdir()

    runs = [_run_dir(discovery, now - timedelta(minutes=15 * i)) for i in range(40)]
    unrelated = discovery / "canonical_evidence_do_not_touch"
    unrelated.mkdir()
    (unrelated / "keep.txt").write_text("keep\n", encoding="utf-8")

    result = mod.apply_discovery_run_retention(discovery, retention_now=now)

    remaining = sorted(p for p in discovery.iterdir() if mod.parse_discovery_run_timestamp(p.name) is not None)
    assert result["retention_status"] == "PASS_PRUNED"
    assert result["retention_valid_run_count_before"] == 40
    assert result["retention_candidate_count"] == 15
    assert result["retention_deleted_count"] == 15
    assert result["retention_delete_failed_count"] == 0
    assert result["retention_retained_count"] == 25
    assert len(remaining) == 25
    assert unrelated.is_dir()
    assert (unrelated / "keep.txt").read_text(encoding="utf-8") == "keep\n"
    # Newest 24 are always protected, plus the run exactly at six hours because
    # only timestamps strictly older than the cutoff are removable.
    assert all(path.exists() for path in runs[:25])
    assert all(not path.exists() for path in runs[25:])


def test_retention_keeps_more_than_24_when_still_inside_six_hour_window(tmp_path: Path) -> None:
    mod = load_script()
    now = datetime(2026, 9, 4, 10, 0, tzinfo=UTC)
    discovery = tmp_path / "discovery"
    discovery.mkdir()

    # 30 runs in a 145-minute window. Age gate must preserve all of them even
    # though the minimum floor is only 24.
    runs = [_run_dir(discovery, now - timedelta(minutes=5 * i)) for i in range(30)]
    result = mod.apply_discovery_run_retention(discovery, retention_now=now)

    assert result["retention_status"] == "PASS_NOOP"
    assert result["retention_candidate_count"] == 0
    assert result["retention_deleted_count"] == 0
    assert result["retention_retained_count"] == 30
    assert all(path.exists() for path in runs)


def test_retention_ignores_noncanonical_names_files_and_symlinks(tmp_path: Path) -> None:
    mod = load_script()
    now = datetime(2026, 9, 4, 10, 0, tzinfo=UTC)
    discovery = tmp_path / "discovery"
    discovery.mkdir()

    invalid_dir = discovery / "run_not_a_timestamp"
    invalid_dir.mkdir()
    ordinary_file = discovery / "run_20260801T000000Z"
    ordinary_file.write_text("not a directory\n", encoding="utf-8")
    target = tmp_path / "outside"
    target.mkdir()
    symlink = discovery / "run_20260802T000000Z"
    symlink.symlink_to(target, target_is_directory=True)

    result = mod.apply_discovery_run_retention(discovery, retention_now=now)

    assert result["retention_valid_run_count_before"] == 0
    assert result["retention_candidate_count"] == 0
    assert invalid_dir.is_dir()
    assert ordinary_file.is_file()
    assert symlink.is_symlink()
    assert target.is_dir()


def test_parse_discovery_run_timestamp_is_fail_closed() -> None:
    mod = load_script()
    assert mod.parse_discovery_run_timestamp("run_20260904T100000Z") == datetime(2026, 9, 4, 10, 0, tzinfo=UTC)
    assert mod.parse_discovery_run_timestamp("run_20260904T100000") is None
    assert mod.parse_discovery_run_timestamp("run_20269999T999999Z") is None
    assert mod.parse_discovery_run_timestamp("other_20260904T100000Z") is None
