from __future__ import annotations

from pathlib import Path
import shutil
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
GUARD = ROOT / "deploy" / "fpi8_focused_events_live_alert" / "provenance_guard.py"
SCRIPT_REL = "deploy/fpi8_focused_events_live_alert/cutover.sh"
GUARD_REL = "deploy/fpi8_focused_events_live_alert/provenance_guard.py"


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
    )
    return proc.stdout.strip()


def _init_repo(tmp_path: Path) -> tuple[Path, str]:
    repo = tmp_path / "repo"
    repo.mkdir()
    _git(repo, "init")
    _git(repo, "config", "user.email", "test@example.com")
    _git(repo, "config", "user.name", "Test")

    (repo / "spot_v4_web").mkdir()
    (repo / "spot_v4_web" / "app.py").write_text("VALUE = 1\n", encoding="utf-8")
    deploy = repo / "deploy" / "fpi8_focused_events_live_alert"
    deploy.mkdir(parents=True)
    (deploy / "cutover.sh").write_text("#!/usr/bin/env bash\necho cutover\n", encoding="utf-8")
    shutil.copy2(GUARD, deploy / "provenance_guard.py")
    (repo / "CHANGELOG.md").write_text("initial\n", encoding="utf-8")
    _git(repo, "add", ".")
    _git(repo, "commit", "-m", "initial")
    return repo, _git(repo, "rev-parse", "HEAD")


def _run(repo: Path, sha: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            sys.executable,
            str(GUARD),
            "--repo",
            str(repo),
            "--sha",
            sha,
            "--current-ref",
            "HEAD",
            "--scope-tree",
            "spot_v4_web",
            "--required-path",
            SCRIPT_REL,
            "--required-path",
            GUARD_REL,
        ],
        check=False,
        capture_output=True,
        text=True,
    )


def test_exact_current_main_passes(tmp_path: Path) -> None:
    repo, sha = _init_repo(tmp_path)
    proc = _run(repo, sha)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "SOURCE_MAIN_RELATION=EXACT_CURRENT_MAIN" in proc.stdout


def test_ancestor_with_docs_only_change_passes(tmp_path: Path) -> None:
    repo, sha = _init_repo(tmp_path)
    (repo / "CHANGELOG.md").write_text("docs only\n", encoding="utf-8")
    _git(repo, "add", "CHANGELOG.md")
    _git(repo, "commit", "-m", "docs only")

    proc = _run(repo, sha)
    assert proc.returncode == 0, proc.stdout + proc.stderr
    assert "SOURCE_MAIN_RELATION=ANCESTOR_DEPLOY_SCOPE_IDENTICAL" in proc.stdout
    assert "DEPLOY_SCOPE_TREE_IDENTICAL=spot_v4_web" in proc.stdout
    assert f"DEPLOY_REQUIRED_PATH_IDENTICAL={SCRIPT_REL}" in proc.stdout
    assert f"DEPLOY_REQUIRED_PATH_IDENTICAL={GUARD_REL}" in proc.stdout


def test_ancestor_with_runtime_tree_change_fails_closed(tmp_path: Path) -> None:
    repo, sha = _init_repo(tmp_path)
    (repo / "spot_v4_web" / "app.py").write_text("VALUE = 2\n", encoding="utf-8")
    _git(repo, "add", "spot_v4_web/app.py")
    _git(repo, "commit", "-m", "runtime change")

    proc = _run(repo, sha)
    assert proc.returncode == 80
    assert "SOURCE_SCOPE_TREE_CHANGED:spot_v4_web" in proc.stdout


def test_ancestor_with_cutover_script_change_fails_closed(tmp_path: Path) -> None:
    repo, sha = _init_repo(tmp_path)
    script = repo / SCRIPT_REL
    script.write_text("#!/usr/bin/env bash\necho changed\n", encoding="utf-8")
    _git(repo, "add", SCRIPT_REL)
    _git(repo, "commit", "-m", "script change")

    proc = _run(repo, sha)
    assert proc.returncode == 80
    assert f"SOURCE_REQUIRED_PATH_CHANGED:{SCRIPT_REL}" in proc.stdout
