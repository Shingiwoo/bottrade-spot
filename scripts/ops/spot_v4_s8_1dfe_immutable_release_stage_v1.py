#!/usr/bin/env python3
"""Git-first, root-only S8 immutable release staging (NEVER activate a unit).

Source is pinned at SOURCE_SHA 1dfe...; old 51f13... stays untouched.
The release archive is unpacked only after validating Git tree entry modes;
all 2,825 Git blobs are independently SHA1/permissions checked before publish.
Venv is copied as a root-owned regular-file tree from accepted old release.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import pwd
import shutil
import stat
import subprocess
import tempfile

OLD_SHA = "51f13dc2d670b1c47974a1bd7d33e6bdf897aa46"
SOURCE_SHA = "1dfe2c311d9a24af351d9370028224529be1340f"
REPO = Path("/mnt/spot/ext/worktrees/chat-c-s8-main-baseline-20261011")
RELEASES = Path("/opt/bottrade-spot/releases")
BASE = RELEASES / OLD_SHA
FINAL = RELEASES / SOURCE_SHA
CUTOVER = Path("/etc/bottrade-spot-s8/APPROVED_FOR_PAPER_CUTOVER")
TIMERS = (
    "spot-v4-unified-bs-v1.timer",
    "spot-v4-canonical-signal-dev-paper-v1.timer",
    "spot-v4-storage-housekeeping.timer",
)
CANDIDATES = (
    "spot-s8-unified-bs-paper.service",
    "spot-s8-signal-dev-paper.service",
    "spot-s8-telegram-notifier.service",
)
CHANGED_SOURCE = "scripts/spot_v4_bs_fresh_rotation_refresh_v1.py"
CHANGED_SHA256 = "7e320a00d8691e1b864cb60a4a4a37472dee8d2485a6f7a1fb65eb43ce18e219"


def call(*argv: str, timeout: int = 30) -> subprocess.CompletedProcess:
    p = subprocess.run(argv, capture_output=True, text=True, timeout=timeout)
    if p.returncode:
        raise RuntimeError("tool_exit_" + Path(argv[0]).name)
    return p


def entries(commit: str) -> list[tuple[Path, str, int]]:
    raw = subprocess.run(
        ["git", "-c", "safe.directory=" + str(REPO), "-C", str(REPO),
         "ls-tree", "-rz", commit],
        capture_output=True, timeout=30, check=True,
    ).stdout
    result: list[tuple[Path, str, int]] = []
    for row in raw.split(b"\0"):
        if not row:
            continue
        meta, name = row.split(b"\t", 1)
        mode, typ, object_id = meta.split(b" ")
        if mode not in (b"100644", b"100755") or typ != b"blob":
            raise RuntimeError("nonregular_git_tree_entry")
        path = Path(name.decode("utf-8", "surrogateescape"))
        if path.is_absolute() or not path.parts or any(
                part in ("", ".", "..") for part in path.parts):
            raise RuntimeError("unsafe_git_tree_name")
        result.append((path, object_id.decode("ascii"),
                       0o755 if mode == b"100755" else 0o644))
    if len({path for path, _, _ in result}) != len(result):
        raise RuntimeError("duplicate_git_tree_path")
    return result


def verify_tree(directory: Path, manifest: list[tuple[Path, str, int]]) -> None:
    for path, expected, mode in manifest:
        full = directory / path
        st = full.lstat()
        if (not stat.S_ISREG(st.st_mode) or st.st_uid != 0 or
                st.st_nlink != 1 or stat.S_IMODE(st.st_mode) != mode):
            raise RuntimeError("source_mode_or_owner_invalid")
        data = full.read_bytes()
        observed = hashlib.sha1(
            b"blob " + str(len(data)).encode() + b"\0" + data
        ).hexdigest()
        if observed != expected:
            raise RuntimeError("source_blob_mismatch")
    if len(manifest) not in (2825, 2830):
        raise RuntimeError("unexpected_git_tree_count")


def normalize_new_archive_modes(
    directory: Path, manifest: list[tuple[Path, str, int]]
) -> None:
    """Normalize only *new private staging* files to exact Git 100644/100755.

    Git archive TAR preserves 0664/0775; root tar can retain group-write.
    Never chmod old immutable release, mutable PAPER ledger or any unit.
    Reject non-Git extra files, symlinks, nonroot owners and hardlinks first.
    """
    expected = {directory / path: mode for path, _, mode in manifest}
    parents = {directory}
    for path, _, _ in manifest:
        for ancestor in path.parents:
            if ancestor == Path("."):
                break
            parents.add(directory / ancestor)
    seen: set[Path] = set()
    for root, dirs, files in os.walk(directory, followlinks=False):
        parent = Path(root)
        meta = parent.lstat()
        if (parent not in parents or not stat.S_ISDIR(meta.st_mode)
                or meta.st_uid != 0):
            raise RuntimeError("staging_directory_identity_invalid")
        for name in dirs:
            child = parent / name
            meta = child.lstat()
            if (child not in parents or not stat.S_ISDIR(meta.st_mode)
                    or meta.st_uid != 0):
                raise RuntimeError("staging_directory_identity_invalid")
        for name in files:
            item = parent / name
            meta = item.lstat()
            if (item not in expected or not stat.S_ISREG(meta.st_mode)
                    or meta.st_uid != 0 or meta.st_nlink != 1):
                raise RuntimeError("staging_file_identity_invalid")
            os.chmod(item, expected[item], follow_symlinks=False)
            seen.add(item)
        if parent != directory:
            os.chmod(parent, 0o755, follow_symlinks=False)
    if seen != set(expected):
        raise RuntimeError("staging_git_entries_incomplete")


def check_venv(path: Path) -> None:
    for parent in (path, path / "bin", path / "lib"):
        st = parent.lstat()
        if not stat.S_ISDIR(st.st_mode) or st.st_uid != 0 or st.st_mode & 0o022:
            raise RuntimeError("venv_parent_untrusted")
    for directory, dirs, files in os.walk(path, followlinks=False):
        for name in dirs + files:
            item = Path(directory) / name
            st = item.lstat()
            if stat.S_ISLNK(st.st_mode) or st.st_uid != 0 or st.st_mode & 0o022:
                raise RuntimeError("venv_symlink_or_owner_denied")
    executable = path / "bin/python"
    st = executable.lstat()
    if not stat.S_ISREG(st.st_mode) or not st.st_mode & stat.S_IXUSR:
        raise RuntimeError("venv_python_untrusted")


def preflight() -> tuple[list, list]:
    if os.geteuid() != 0:
        raise RuntimeError("root_required")
    if CUTOVER.exists() or CUTOVER.is_symlink() or FINAL.exists() or FINAL.is_symlink():
        raise RuntimeError("cutover_or_release_target_exists")
    for unit in TIMERS:
        if (call("systemctl", "show", unit, "-p", "ActiveState", "--value").stdout.strip()
                != "active"):
            raise RuntimeError("legacy_timer_inactive")
        if (call("systemctl", "show", unit, "-p", "UnitFileState", "--value").stdout.strip()
                != "enabled"):
            raise RuntimeError("legacy_timer_disabled")
    # The new candidate is only staged; both BS/PAPER still target the
    # independently accepted previous 51f13 release at this stage.
    for unit in CANDIDATES[:2]:
        raw = call("systemctl", "show", unit, "-p",
                   "ExecStart,WorkingDirectory").stdout
        if OLD_SHA not in raw or SOURCE_SHA in raw:
            raise RuntimeError("candidate_unit_release_drift")
    for unit in CANDIDATES:
        p = call("systemctl", "show", unit, "-p",
                 "ActiveState,UnitFileState")
        fields = dict(row.split("=", 1) for row in p.stdout.splitlines() if "=" in row)
        if fields.get("ActiveState") != "inactive" or fields.get("UnitFileState") != "disabled":
            raise RuntimeError("candidate_active_or_enabled")

    for parent in (RELEASES, BASE, BASE / "app", BASE / "venv"):
        st = parent.lstat()
        if (not stat.S_ISDIR(st.st_mode) or st.st_uid != 0 or
                st.st_mode & 0o022 or parent.is_symlink()):
            raise RuntimeError("release_path_not_root_trusted")
    old_manifest = entries(OLD_SHA)
    new_manifest = entries(SOURCE_SHA)
    if len(old_manifest) != 2825 or len(new_manifest) != 2830:
        raise RuntimeError("git_scope_drift")
    changed = dict((str(p), h) for p, h, _ in new_manifest)[CHANGED_SOURCE]
    # No reliance on a floating ref, only on the requested Git object.
    if not changed:
        raise RuntimeError("changed_source_missing")
    verify_tree(BASE / "app", old_manifest)
    check_venv(BASE / "venv")
    return old_manifest, new_manifest


def extract_archive(target: Path) -> None:
    source = subprocess.Popen([
        "git", "-c", "safe.directory=" + str(REPO), "-C", str(REPO),
        "archive", "--format=tar", SOURCE_SHA,
    ], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    try:
        unpack = subprocess.run(
            ["tar", "-xf", "-", "-C", str(target)],
            stdin=source.stdout, stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL, timeout=65,
        )
        if source.stdout is not None:
            source.stdout.close()
        git_status = source.wait(timeout=15)
        if unpack.returncode or git_status:
            raise RuntimeError("git_archive_extract_failed")
    finally:
        if source.poll() is None:
            source.kill()
            source.wait()


def candidate_help(root: Path) -> None:
    python = root / "venv/bin/python"
    app = root / "app"
    for role, name in (
        ("bs", "spot_v4_strategy_matrix_shadow_v1.py"),
        ("paper", "spot_v4_canonical_signal_dev_paper_v1.py"),
    ):
        env = {
            "PATH": "/usr/bin:/bin", "HOME": "/nonexistent",
            "PYTHONPATH": str(app), "PYTHONNOUSERSITE": "1",
            "PYTHONDONTWRITEBYTECODE": "1",
            "SPOT_V4_S8_TRUSTED_CODE_ROOT": str(app),
            "SPOT_V4_S8_EXACT_MERGED_SHA": SOURCE_SHA,
            "SPOT_V4_S8_MUTABLE_RUNTIME_ROOT":
                "/var/lib/bottrade-spot-s8/" + role,
            "SPOT_V4_S8_TRUSTED_PYTHON": str(python),
            "BLOCK_LIVE_ORDER": "true",
            "LIVE_TRADING": "false",
        }
        p = subprocess.run([str(python), str(app / "scripts" / name), "--help"],
                           cwd=app, env=env, capture_output=True,
                           text=True, timeout=18)
        if p.returncode != 0 or "--help" not in p.stdout:
            raise RuntimeError("candidate_import_help_failed_" + role)
    p = subprocess.run([str(python), "-c",
                        "import sys;assert sys.prefix==sys.argv[1]",
                        str(root / "venv")],
                       cwd=app, env={"PATH": "/usr/bin:/bin"},
                       capture_output=True, timeout=9)
    if p.returncode:
        raise RuntimeError("relocated_venv_prefix_invalid")


def stage_release() -> dict:
    _, manifest = preflight()
    staging = Path(tempfile.mkdtemp(prefix=".s8-release-" + SOURCE_SHA[:8] + "-",
                                    dir=RELEASES))
    published = False
    try:
        app = staging / "app"
        app.mkdir(mode=0o700)
        extract_archive(app)
        normalize_new_archive_modes(app, manifest)
        verify_tree(app, manifest)
        if hashlib.sha256((app / CHANGED_SOURCE).read_bytes()).hexdigest() != CHANGED_SHA256:
            raise RuntimeError("pinned_native_fix_sha256_mismatch")
        subprocess.run(["cp", "-a", "--reflink=auto", str(BASE / "venv"),
                        str(staging / "venv")], timeout=90,
                       capture_output=True, check=True)
        check_venv(staging / "venv")
        app.chmod(0o755)
        staging.chmod(0o755)
        # No unit refers to FINAL: publish atomically, verify actual final path,
        # then on any failed import smoke delete ONLY the new release.
        if FINAL.exists() or FINAL.is_symlink() or CUTOVER.exists():
            raise RuntimeError("cutover_or_release_race")
        os.rename(staging, FINAL)
        published = True
        candidate_help(FINAL)
        return {
            "result": "PASS_S8_NEW_IMMUTABLE_RELEASE_STAGED_INERT",
            "source_git_sha": SOURCE_SHA,
            "source_blob_parity": len(manifest),
            "fresh_rotation_fix_sha256": CHANGED_SHA256,
            "relocated_python_import_smoke": "PASS_BS_PAPER_HELP_ONLY",
            "prior_release_unchanged": True,
            "candidate_units_changed": False,
            "candidate_started": False,
            "telegram_sent": False,
            "paper_cutover": False,
            "be_live_change": False,
        }
    except BaseException:
        if published and FINAL.is_dir() and not FINAL.is_symlink():
            shutil.rmtree(FINAL)
        if staging.exists() and staging.is_dir() and not staging.is_symlink():
            shutil.rmtree(staging)
        raise


def main() -> int:
    try:
        out = stage_release()
    except Exception as exc:
        cause = str(exc).split(":", 1)[0]
        if len(cause) > 95 or not cause.replace("_", "").isalnum():
            cause = type(exc).__name__
        print(json.dumps({"result": "BLOCKED_" + cause,
                          "release_stage_pass": False,
                          "candidate_started": False,
                          "paper_cutover": False, "be_live_change": False}))
        return 4
    print(json.dumps(out, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
