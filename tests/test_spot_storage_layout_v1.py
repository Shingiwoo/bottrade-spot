from __future__ import annotations

import os
from pathlib import Path
import subprocess


ROOT = Path(__file__).resolve().parents[1]
SETUP = ROOT / "scripts" / "setup_spot_storage_layout_v1.sh"
HYGIENE = ROOT / "scripts" / "check_spot_home_hygiene_v1.sh"


def run(script: Path, *, env: dict[str, str]) -> subprocess.CompletedProcess[str]:
    merged = os.environ.copy()
    merged.update(env)
    return subprocess.run(
        ["bash", str(script)],
        cwd=ROOT,
        env=merged,
        text=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        check=False,
    )


def test_setup_creates_expected_ext_and_backup_layout(tmp_path: Path) -> None:
    storage = tmp_path / "spot"
    result = run(SETUP, env={"SPOT_STORAGE_ROOT": str(storage)})
    assert result.returncode == 0, result.stdout
    for relative in (
        "ext/extract",
        "ext/packages",
        "ext/replay",
        "ext/tmp",
        "backup/acceptance",
        "backup/evidence",
        "backup/release",
        "backup/config",
        "backup/legacy",
    ):
        assert (storage / relative).is_dir()
    assert "LAYOUT_STATUS=PASS" in result.stdout


def test_home_hygiene_passes_with_only_active_spot_paths(tmp_path: Path) -> None:
    home = tmp_path / "home"
    runtime = home / "coin_screener_v3_3_35_package"
    git = home / "bottrade-spot-sync"
    runtime.mkdir(parents=True)
    git.mkdir()
    (home / "market-intelligence").mkdir()
    result = run(
        HYGIENE,
        env={
            "SPOT_HOME_ROOT": str(home),
            "SPOT_ACTIVE_RUNTIME": str(runtime),
            "SPOT_GIT_WORKSPACE": str(git),
        },
    )
    assert result.returncode == 0, result.stdout
    assert "VIOLATION_COUNT=0" in result.stdout
    assert "HOME_HYGIENE_STATUS=PASS" in result.stdout


def test_home_hygiene_fails_on_old_spot_runtime(tmp_path: Path) -> None:
    home = tmp_path / "home"
    runtime = home / "coin_screener_v3_3_35_package"
    git = home / "bottrade-spot-sync"
    runtime.mkdir(parents=True)
    git.mkdir()
    obsolete = home / "coin_screener_v3_3_34_package"
    obsolete.mkdir()
    result = run(
        HYGIENE,
        env={
            "SPOT_HOME_ROOT": str(home),
            "SPOT_ACTIVE_RUNTIME": str(runtime),
            "SPOT_GIT_WORKSPACE": str(git),
        },
    )
    assert result.returncode == 2
    assert f"UNCLASSIFIED_OR_OBSOLETE={obsolete}" in result.stdout
    assert "HOME_HYGIENE_STATUS=FAIL" in result.stdout


def test_home_hygiene_flags_legacy_audit_file(tmp_path: Path) -> None:
    home = tmp_path / "home"
    runtime = home / "coin_screener_v3_3_35_package"
    git = home / "bottrade-spot-sync"
    runtime.mkdir(parents=True)
    git.mkdir()
    legacy = home / "audit_ready_bottleneck_v1.py"
    legacy.write_text("# legacy\n", encoding="utf-8")
    result = run(
        HYGIENE,
        env={
            "SPOT_HOME_ROOT": str(home),
            "SPOT_ACTIVE_RUNTIME": str(runtime),
            "SPOT_GIT_WORKSPACE": str(git),
        },
    )
    assert result.returncode == 2
    assert f"UNCLASSIFIED_OR_OBSOLETE={legacy}" in result.stdout
