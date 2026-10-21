#!/usr/bin/env python3
"""S8 P0.12B: root-private scoped PAPER checkpoint + isolated restore rehearsal.

Operator-only maintenance transaction. Never deploys S8, rewinds ledgers, sends
orders, modifies original state contents, or deletes historical temp files.
This is a SAME-FILESYSTEM recovery checkpoint, NOT a disk-independent backup.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import time
from datetime import datetime, timezone

APP = Path("/home/coin_screener_v4_0_0_rc1_1")
R = APP / "research"
PROTECTED = Path("/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1")
LEGACY = Path("/home/market-intelligence-research/fresh_rotation_signal_dev_runtime/telegram")
VAULT = Path("/root/.spot-s8-p012b")
SOURCES = {
    "spot_v4_strategy_matrix_shadow_v1.py": "82ad4b4d9d0327289e5f9f73b213a77c39de32c11f5975a146c95fffffb41b18",
    "spot_v4_canonical_signal_dev_paper_v1.py": "db41daaa202d18733ec2b6f7a98cf186bbcf7d221abb83c988273e65562813e3",
}
# All three observed state writers must be quiesced together: Unified BS,
# Signal Dev PAPER, and Macro Daily (weekly macro context output owner).
# Disabled housekeeping remains separately asserted dormant and never started.
TIMERS = (
    "spot-v4-unified-bs-v1.timer",
    "spot-v4-canonical-signal-dev-paper-v1.timer",
    "spot-v4-macro-daily-0700-v1.timer",
)
SERVICES = tuple(x.removesuffix(".timer") + ".service" for x in TIMERS)
HOUSEKEEPING_TIMER = "spot-v4-storage-housekeeping.timer"
HOUSEKEEPING_SERVICE = "spot-v4-storage-housekeeping.service"
# Explicitly scoped continuity checkpoint. NOT all 46 source-referenced
# research names and NOT a final S8 cutover allowlist.
DOMAINS = (
    "spot_v4_signal_dev_paper_v1",
    # Signal Dev PAPER invokes Capital Rotation shadow, which persists
    # state.json and appends events.jsonl outside the canonical PAPER root.
    # Preserve telemetry through a scoped checkpoint; never rewind live state.
    "spot_v4_capital_rotation_v1",
    "spot_v4_multi_strategy_paper_v1",
    "spot_v4_canonical_bs_plan_ready_v1",
    "spot_v4_unified_opportunity_v1",
    "spot_v4_unified_attention_sonar_v1",
    "spot_v4_sonar_entry_decision_v1",
    "spot_v4_sonar_fast_qualification_v1",
    "spot_v4_unified_generation_requalification_v1",
    "spot_v4_sonar_generation_entry_timing_v1",
    "spot_v4_micro_sonar_observer_v1",
    "spot_v4_fast_strength_ingress_v1",
    "spot_v4_unified_market_context_v1",
    "spot_v4_unified_final_qualification_v1",
    "spot_v4_final_entry_policy_v1",
    "spot_v4_final_target_exit_plan_v1",
    "spot_v4_weekly_macro_context_v1",
    "spot_v4_bs_pure_discovery_refresh_v1",
    "spot_v4_bs_fresh_rotation_refresh_v1",
    # Direct Unified BS subprocess --state-root targets, source-backed on the
    # pinned production orchestrator. Include their persisted latest/history
    # in the same quiescent checkpoint; no new writer or trading authority.
    "spot_v4_unified_invalidation_research_v1",
    "spot_v4_final_qualification_inputs_v1",
    "spot_v4_lane_parent_thesis_lifecycle_v1",
    "spot_v4_lane_entry_timing_v1",
    "spot_v4_lane_regime_remaining_move_v1",
    "spot_v4_research_continuation_lane_v1",
    "spot_v4_research_conversion_evidence_v1",
    "spot_v4_blocker_taxonomy_research_v1",
    "spot_v4_market_mover_forward_evidence_v1",
    "spot_v4_market_pressure_resilience_evidence_v2_1",
    "spot_v4_strategy_forward_validation_v1",
    "spot_v4_lane_native_target_exit_v1",
)
# Historical Sonar temp products are NOT deleted, renamed, archived or restored.
# They are excluded ONLY from the new isolated checkpoint.
EXCLUDE_TMP_ONLY_DOMAIN = "spot_v4_unified_attention_sonar_v1"
HASH_RE = re.compile(r"^[a-f0-9]{64}$")
TIME_LIMIT_SECONDS = 900  # 15m hard ceiling including SHA-verified restore
DRAIN_SECONDS = 600  # a legitimate Unified BS oneshot can take nearly 10m


def command(*parts: str, check: bool = True) -> subprocess.CompletedProcess[str]:
    p = subprocess.run(parts, capture_output=True, text=True, timeout=20)
    if check and p.returncode != 0:
        raise RuntimeError("COMMAND_FAILED:" + parts[0])
    return p


def src_hashes() -> None:
    for name, expected in SOURCES.items():
        p = APP / "app/scripts" / name
        s = p.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1:
            raise RuntimeError("SOURCE_NOT_PLAIN")
        if hashlib.sha256(p.read_bytes()).hexdigest() != expected:
            raise RuntimeError("LIVE_SOURCE_DRIFT:" + name)


def safe_tree_items() -> list[tuple[Path, Path]]:
    rows: list[tuple[Path, Path]] = []
    for domain in DOMAINS:
        root = R / domain
        if not root.is_dir() or root.is_symlink():
            raise RuntimeError("MISSING_OR_LINKED_DOMAIN:" + domain)
        for base, dirs, files in os.walk(root, topdown=True, followlinks=False):
            for d in dirs:
                p = Path(base) / d
                if not stat.S_ISDIR(p.lstat().st_mode):
                    raise RuntimeError("UNSAFE_SUBDIR")
            for f in files:
                p = Path(base) / f
                if (domain == EXCLUDE_TMP_ONLY_DOMAIN and
                        (f.endswith(".tmp") or ".tmp." in f)):
                    continue
                s = p.lstat()
                if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1:
                    raise RuntimeError("UNSAFE_FILE_TYPE_OR_HARDLINK")
                rows.append((p, Path("research") / p.relative_to(R)))
    for name in ("latest.json", "state.json"):
        p = PROTECTED / name
        s = p.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1 or s.st_size <= 0:
            raise RuntimeError("UNSAFE_PROTECTED_PAIR")
        rows.append((p, Path("protected_micro") / name))
    if not LEGACY.is_dir() or LEGACY.is_symlink():
        raise RuntimeError("MISSING_LEGACY_TELEGRAM")
    for p in sorted(LEGACY.iterdir()):
        s = p.lstat()
        if not stat.S_ISREG(s.st_mode) or s.st_nlink != 1:
            raise RuntimeError("UNSAFE_LEGACY_TELEGRAM")
        rows.append((p, Path("migration_telegram") / p.name))
    if not rows:
        raise RuntimeError("EMPTY_ALLOWLIST")
    paths = [str(rel) for _, rel in rows]
    if len(paths) != len(set(paths)):
        raise RuntimeError("DUPLICATE_ARCHIVE_PATH")
    return sorted(rows, key=lambda x: str(x[1]))


def reserve_bytes(rows: list[tuple[Path, Path]]) -> int:
    need = sum(p.stat().st_size for p, _ in rows)
    st = os.statvfs(VAULT.parent)
    free = st.f_bavail * st.f_frsize
    # 2 full copies: checkpoint + isolated restore; 1 GiB reserve.
    if free < need * 2 + (1 << 30):
        raise RuntimeError("INSUFFICIENT_RESTORE_CAPACITY")
    return need


def quiescent_checkpoint_rows() -> list[tuple[Path, Path]]:
    """Only call after all scoped services drain and writable FD check passes.

    The pre-drain file set is not a stable checkpoint boundary: a finishing
    producer may create final state files while its oneshot is still active.
    The post-drain set, twice enumerated, is the checkpoint authority.
    """
    entries = safe_tree_items()
    reserve_bytes(entries)
    current = [(str(src), str(rel)) for src, rel in entries]
    refreshed = [(str(src), str(rel)) for src, rel in safe_tree_items()]
    if current != refreshed:
        raise RuntimeError("STATE_STRUCTURE_CHANGED_DURING_QUIESCENT_WINDOW")
    return entries


def writable_scope_fds(roots: tuple[Path, ...]) -> tuple[int, int]:
    """Fails closed on unreadable /proc; process exit races are benign."""
    prefixes = tuple(str(r) + "/" for r in roots)
    matches = 0
    perms = 0
    for proc in Path("/proc").iterdir():
        if not proc.name.isdecimal():
            continue
        try:
            fds = list((proc / "fd").iterdir())
        except FileNotFoundError:
            continue
        except PermissionError:
            perms += 1
            continue
        for fd in fds:
            try:
                target = os.readlink(fd)
                if not target.startswith(prefixes):
                    continue
                info = (proc / "fdinfo" / fd.name).read_text()
                match = re.search(r"^flags:\s+([0-7]+)", info, re.M)
                if match is None:
                    perms += 1
                elif int(match.group(1), 8) & os.O_ACCMODE:
                    matches += 1
            except FileNotFoundError:
                continue
            except PermissionError:
                perms += 1
    return matches, perms


def idle() -> bool:
    return all(command("systemctl", "is-active", x, check=False).stdout.strip()
               not in ("active", "activating", "deactivating", "reloading")
               for x in SERVICES)


def assert_housekeeping_dormant() -> None:
    """Fail closed if previously disabled housekeeping unexpectedly starts."""
    for unit in (HOUSEKEEPING_TIMER, HOUSEKEEPING_SERVICE):
        if command("systemctl", "is-active", unit, check=False).stdout.strip() != "inactive":
            raise RuntimeError("HOUSEKEEPING_NOT_INACTIVE:" + unit)
    if (command("systemctl", "is-enabled", HOUSEKEEPING_TIMER,
                check=False).stdout.strip() != "disabled"):
        raise RuntimeError("HOUSEKEEPING_TIMER_NOT_DISABLED")


# Four separately-owned Spot schedulers write outside the 31 checkpoint roots.
# This exception is SOURCE + SYSTEMD UNIT ATTESTED, never timer-name only.
# Any drift, new timer, untrusted unit/drop-in, or symlink retarget => NO-GO.
DISJOINT_SPOT_TIMER_FILE_PINS = {
    "spot-v4-custom-signal-v1.timer": {
        "/etc/systemd/system/spot-v4-custom-signal-v1.service": "088e4110dcc9b9fdf14a56bb8001af9e1c4222994f0d9ebd2694305af5515580",
        "/etc/systemd/system/spot-v4-custom-signal-v1.timer": "f141819def18f14f14958bcd39cdbb96d8231e7fa28ca0551e0bc61fa798da87",
        "/home/coin_screener_v4_0_0_rc1_1/custom_signal/current/scripts/spot_v4_custom_signal_tracker_v1.py": "50778daf0579b5376af7bdda7e92c99f32f7f8ab321e0cedc2d5d80000e982aa"
    },
    "spot-v4-custom-signal-healthcheck.timer": {
        "/etc/systemd/system/spot-v4-custom-signal-healthcheck.service": "07e773882c169a716e9df008659db4a11570d36fdc93f994c33458dd76d04490",
        "/etc/systemd/system/spot-v4-custom-signal-healthcheck.timer": "0db5e2e8237c97209607d1be9553b650ae42bbff7608ff26cf72cb5767a6a661",
        "/usr/local/libexec/spot-v4-custom-signal-healthcheck.py": "017bef4c59ceb7c50b3e5e29e2c7d03352c6a114e4d1ec6873bb6934b1788859"
    },
    "spot-v4-etf-institutional-flow-v1.timer": {
        "/etc/systemd/system/spot-v4-etf-institutional-flow-v1.service": "fb1db0a5075d16ead2107574d3bb8c1eecd4db12b0d8861bac98ce6fbca52043",
        "/etc/systemd/system/spot-v4-etf-institutional-flow-v1.timer": "98f4ba5cd2ffdf6824ad542d9ae513767095e9e13c9cc5c17172c1985fbacaf4",
        "/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_etf_flow_radar_v1.py": "6fab5252e6dc8348e2c464d6d45e099f4a1dd655e47a4f3fbc84a6d25c23dc31",
        "/home/coin_screener_v4_0_0_rc1_1/app/spot_v4_web/etf_flow_radar.py": "efc8549318e181cf02a0b31e3af79cb001f7d715bacdc55b7db7f5993cab42be"
    },
    "spot-v4-fred-daily-v1.timer": {
        "/etc/systemd/system/spot-v4-fred-daily-v1.service": "81c920080a5f92a172732efcdf5b33eb992acaf4904074707701fad14dfbe4ab",
        "/etc/systemd/system/spot-v4-fred-daily-v1.timer": "2ca8d56f68e3e1b4df82b823d103ed27c22f296a6dca9c4e900f0607da8771c2",
        "/opt/spot-v4-macro-fred-daily-v1/scripts/spot_v4_macro_fred_daily_refresh_v1.py": "76bc0c7f759eb2f376a547c21d2879dc3f04e8f47daa4981379a1dcd1ae8ab3e",
        "/opt/spot-v4-macro-fred-daily-v1/screener_v33/spot_v4/macro_fred_daily_cache_v1.py": "a52696bd29bb7b48e1343f0c499bfa5684cec94f827108c5d388498c7f34f607"
    }
}
# Two reviewed Custom Signal timers use precise, root-owned scheduling drop-ins.
# Pin their location/content rather than blanket-allow any unit override.
DISJOINT_SPOT_TIMER_UNIT_DROPINS = {
    "spot-v4-custom-signal-healthcheck.timer": "/etc/systemd/system/spot-v4-custom-signal-healthcheck.timer.d/fast-check.conf",
    "spot-v4-custom-signal-v1.timer": "/etc/systemd/system/spot-v4-custom-signal-v1.timer.d/scheduled-minute.conf",
}
DISJOINT_SPOT_TIMER_DROPIN_PINS = {
    "/etc/systemd/system/spot-v4-custom-signal-healthcheck.timer.d/fast-check.conf": "5152ee658c9a42cc524274c17ce39a55f0b0fd90d603c73cab3b803c1ecf742e",
    "/etc/systemd/system/spot-v4-custom-signal-v1.timer.d/scheduled-minute.conf": "a0a2c09aab5ec5105d4306c9e96ce8ec3a2d0301a08e68713f72a2b719df2ce7",
}
CUSTOM_SIGNAL_CURRENT = Path("/home/coin_screener_v4_0_0_rc1_1/custom_signal/current")
CUSTOM_SIGNAL_CURRENT_PIN = Path(
    "/home/coin_screener_v4_0_0_rc1_1/custom_signal/releases/b6d970054fa7012ebe23d7b2bb9a1a2232fb5277"
)


def attest_disjoint_spot_timer(timer: str) -> None:
    """Fail closed on all unit/source changes for the four disjoint owners."""
    pins = DISJOINT_SPOT_TIMER_FILE_PINS.get(timer)
    if pins is None:
        raise RuntimeError("OUTSIDE_SCOPE_ACTIVE_SPOT_TIMER:" + timer)
    svc = timer.removesuffix(".timer") + ".service"
    for unit in (timer, svc):
        fields = command(
            "systemctl", "show", unit,
            "-p", "FragmentPath", "-p", "DropInPaths",
            "-p", "NeedDaemonReload", "-p", "LoadState",
        ).stdout
        values = dict(row.split("=", 1) for row in fields.splitlines() if "=" in row)
        expected_fragment = "/etc/systemd/system/" + unit
        if (values.get("FragmentPath") != expected_fragment
                or values.get("DropInPaths", "") != DISJOINT_SPOT_TIMER_UNIT_DROPINS.get(unit, "")
                or values.get("NeedDaemonReload") != "no"
                or values.get("LoadState") != "loaded"):
            raise RuntimeError("DISJOINT_UNIT_RUNTIME_DRIFT:" + unit)
    if timer == "spot-v4-custom-signal-v1.timer":
        link_stat = CUSTOM_SIGNAL_CURRENT.lstat()
        if (not stat.S_ISLNK(link_stat.st_mode) or link_stat.st_uid != 0
                or CUSTOM_SIGNAL_CURRENT.resolve(strict=True) != CUSTOM_SIGNAL_CURRENT_PIN):
            raise RuntimeError("DISJOINT_CUSTOM_SIGNAL_LINK_DRIFT")
    all_files = dict(pins)
    for unit in (timer, svc):
        dropin = DISJOINT_SPOT_TIMER_UNIT_DROPINS.get(unit)
        if dropin:
            all_files[dropin] = DISJOINT_SPOT_TIMER_DROPIN_PINS[dropin]
    for name, expected in all_files.items():
        path = Path(name)
        metadata = path.lstat()
        if (not stat.S_ISREG(metadata.st_mode) or metadata.st_uid != 0
                or metadata.st_mode & 0o022 or metadata.st_nlink != 1):
            raise RuntimeError("DISJOINT_UNTRUSTED_FILE:" + path.name)
        if sha_file(path) != expected:
            raise RuntimeError("DISJOINT_SOURCE_OR_UNIT_DRIFT:" + path.name)


def assert_no_uncontrolled_spot_timers(owned_failsafe: str | None = None) -> tuple[str, ...]:
    """Reject other active resume timers; allow only this transaction's own.

    Initial admission has owned_failsafe=None. Once arm_failsafe() returns the
    exact newly created timer, subsequent integrity checks must recognize it
    without allowing any preexisting or second independent resume timer.

    Fail before maintenance side effects if other Spot schedulers remain live.

    An inactive oneshot service does NOT make its active timer harmless:
    the timer can launch another writer during the multi-GiB checkpoint.
    This intentionally rejects unknown Spot timers rather than pausing them.
    It cannot prove cron/at/foreign-service process closure.
    """
    listing = command(
        "systemctl", "list-timers", "--all", "--no-legend",
        "--plain", "--no-pager",
    ).stdout
    found = set(re.findall(
        r"(?<![A-Za-z0-9_.-])(spot-v4-[A-Za-z0-9_.-]+\.timer)(?![A-Za-z0-9_.-])",
        listing,
    ))
    if not set(TIMERS).issubset(found):
        raise RuntimeError("SPOT_TIMER_ENUMERATION_INCOMPLETE")
    # A previous maintenance transaction can leave an independently armed
    # auto-resume timer running after its three primary timers are rearmed.
    # Starting another multi-GiB checkpoint would let that stale failsafe
    # unexpectedly relaunch a writer while the new checkpoint is copying.
    # This is a pre-stop read-only admission check; never cancel or steal it.
    pending_resumes = set(re.findall(
        r"(?<![A-Za-z0-9_.-])(spot-s8-p012b-resume-[A-Za-z0-9_.-]+\.timer)(?![A-Za-z0-9_.-])",
        listing,
    ))
    if owned_failsafe is not None:
        # arm_failsafe() returns this exact transient timer name. Never
        # treat caller-supplied arbitrary names as blanket exemptions.
        if not re.fullmatch(r"spot-s8-p012b-resume-[0-9]{14}\\.timer", owned_failsafe):
            raise RuntimeError("P012B_OWNED_FAILSAFE_INVALID_NAME")
        if owned_failsafe not in pending_resumes:
            raise RuntimeError("P012B_OWNED_FAILSAFE_NOT_LISTED")
    for resume_timer in sorted(pending_resumes):
        result = command("systemctl", "is-active", resume_timer, check=False)
        state = result.stdout.strip()
        if resume_timer == owned_failsafe:
            if state != "active":
                raise RuntimeError("P012B_OWNED_FAILSAFE_NOT_ACTIVE")
            continue
        if state in ("active", "activating", "deactivating", "reloading"):
            raise RuntimeError("P012B_PENDING_PRIOR_AUTO_RESUME:" + resume_timer)
        if state not in ("inactive", "failed"):
            raise RuntimeError("P012B_AUTO_RESUME_STATE_UNKNOWN:" + resume_timer)
    for timer in sorted(found - set(TIMERS) - {HOUSEKEEPING_TIMER}):
        state = command("systemctl", "is-active", timer, check=False).stdout.strip()
        if state in ("active", "activating", "deactivating", "reloading"):
            attest_disjoint_spot_timer(timer)
        elif state not in ("inactive", "failed"):
            raise RuntimeError("SPOT_TIMER_STATE_UNKNOWN:" + timer)
    return tuple(sorted(found))


def timer_state() -> dict[str, dict[str, str]]:
    d = {}
    for x in TIMERS:
        state = command("systemctl", "is-active", x, check=False).stdout.strip()
        enabled = command("systemctl", "is-enabled", x, check=False).stdout.strip()
        if state != "active" or enabled != "enabled":
            raise RuntimeError("UNEXPECTED_TIMER_BASELINE:" + x)
        d[x] = {"active_before": state, "enabled_before": enabled}
    assert_housekeeping_dormant()
    d[HOUSEKEEPING_TIMER] = {
        "active_before": "inactive",
        "enabled_before": "disabled",
        "maintenance_action": "NONE",
    }
    return d


def restore_timers() -> bool:
    """Resume only timers we paused; never activate disabled housekeeping."""
    ok = True
    for x in TIMERS:
        if command("systemctl", "start", x, check=False).returncode:
            ok = False
    time.sleep(2)
    for x in TIMERS:
        if command("systemctl", "is-active", x, check=False).stdout.strip() != "active":
            ok = False
    try:
        assert_housekeeping_dormant()
    except RuntimeError:
        ok = False
    return ok


def arm_failsafe() -> str:
    # Independent systemd timer keeps working if script dies (SIGKILL, SSH drop).
    unit = "spot-s8-p012b-resume-" + datetime.now(timezone.utc).strftime("%Y%m%d%H%M%S")
    p = command(
        "systemd-run", "--quiet", "--collect", "--unit", unit, "--on-active=18m",
        "/usr/bin/systemctl", "start", *TIMERS, check=False,
    )
    if p.returncode:
        raise RuntimeError("FAILSAFE_NOT_ARMED")
    if command("systemctl", "is-active", unit + ".timer", check=False).stdout.strip() != "active":
        raise RuntimeError("FAILSAFE_TIMER_NOT_ACTIVE")
    return unit + ".timer"


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        while True:
            data = stream.read(1024 * 1024)
            if not data:
                return h.hexdigest()
            h.update(data)


def private_copy(src: Path, dest: Path) -> dict:
    dest.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    before = src.lstat()
    if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1:
        raise RuntimeError("SOURCE_FILE_TYPE_CHANGED")
    digest = hashlib.sha256()
    flags = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | os.O_CLOEXEC
    f = os.open(src, flags)
    try:
        checked = os.fstat(f)
        if (checked.st_ino, checked.st_size, checked.st_mtime_ns) != (
                before.st_ino, before.st_size, before.st_mtime_ns):
            raise RuntimeError("SOURCE_CHANGED_BEFORE_COPY")
        out = os.open(dest, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o600)
        try:
            while True:
                buf = os.read(f, 1024 * 1024)
                if not buf:
                    break
                digest.update(buf)
                view = memoryview(buf)
                while len(view):
                    count = os.write(out, view)
                    if count <= 0:
                        raise RuntimeError("SHORT_BACKUP_WRITE")
                    view = view[count:]
            os.fsync(out)
        finally:
            os.close(out)
        after = os.fstat(f)
        current = src.lstat()
        for s in (after, current):
            if (s.st_ino, s.st_size, s.st_mtime_ns, s.st_ctime_ns) != (
                    before.st_ino, before.st_size, before.st_mtime_ns, before.st_ctime_ns):
                raise RuntimeError("SOURCE_CHANGED_DURING_COPY")
        if sha_file(dest) != digest.hexdigest():
            raise RuntimeError("CHECKPOINT_HASH_MISMATCH")
        return {
            "sha256": digest.hexdigest(), "bytes": before.st_size,
            "uid": before.st_uid, "gid": before.st_gid,
            "mode": stat.S_IMODE(before.st_mode),
        }
    finally:
        os.close(f)


def isolated_restore(snapshot: Path, restored: Path, manifest: dict) -> None:
    for rel, fields in manifest.items():
        src = snapshot / rel
        dest = restored / rel
        if not src.is_file() or src.is_symlink():
            raise RuntimeError("INVALID_BACKUP_COPY")
        fields2 = private_copy(src, dest)
        if (fields2["sha256"], fields2["bytes"]) != (
                fields["sha256"], fields["bytes"]):
            raise RuntimeError("ISOLATED_RESTORE_DIFFERENT")
    if len(manifest) == 0:
        raise RuntimeError("EMPTY_RESTORE_MANIFEST")


def sig_alarm(_sig, _frame) -> None:
    raise RuntimeError("BOUNDED_MAINTENANCE_TIMEOUT")


def main() -> int:
    if os.geteuid() != 0 or len(sys.argv) != 1:
        print("BLOCKED_ROOT_OR_ARGS")
        return 40
    os.umask(0o077)
    start = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    code = "BLOCKED_PRECHECK"
    snapshot_count = 0
    snapshot_bytes = 0
    restored = False
    resumed = False
    stopped = False
    watchdog = "not_armed"
    checkpoint = VAULT / start
    try:
        if VAULT.exists() and (VAULT.is_symlink() or VAULT.stat().st_uid != 0):
            raise RuntimeError("UNTRUSTED_ROOT_VAULT")
        VAULT.mkdir(mode=0o700, parents=True, exist_ok=True)
        if stat.S_IMODE(VAULT.stat().st_mode) != 0o700:
            raise RuntimeError("WEAK_VAULT_PERMISSIONS")
        src_hashes()
        before_states = timer_state()
        # Guard every active Spot timer BEFORE any failsafe, pause or copy.
        # Other timer-owning components are not part of this maintenance.
        assert_no_uncontrolled_spot_timers()
        # Inventory and capacity are provisional while writers are still
        # active. The authoritative manifest is captured AFTER natural drain.
        pre_drain_entries = safe_tree_items()
        reserve_bytes(pre_drain_entries)
        if checkpoint.exists():
            raise RuntimeError("CHECKPOINT_COLLISION")
        # Keep irreversible work impossible unless independent failsafe exists.
        watchdog = arm_failsafe()
        signal.signal(signal.SIGALRM, sig_alarm)
        signal.alarm(TIME_LIMIT_SECONDS)
        stopped = True
        for timer in TIMERS:
            command("systemctl", "stop", timer)
        drain_start = time.monotonic()
        drain_by = drain_start + DRAIN_SECONDS
        previous_report = -1
        while time.monotonic() < drain_by:
            if idle():
                break
            elapsed = int(time.monotonic() - drain_start)
            bucket = elapsed // 30
            if bucket > previous_report:
                previous_report = bucket
                # Only service-state metadata, not signal payloads or secrets.
                pending = [
                    x for x in SERVICES
                    if command("systemctl", "is-active", x, check=False).stdout.strip()
                    in ("active", "activating", "deactivating", "reloading")
                ]
                print(json.dumps({
                    "phase": "NATURAL_DRAIN", "elapsed_seconds": elapsed,
                    "limit_seconds": DRAIN_SECONDS,
                    "pending_services": pending,
                }, sort_keys=True), flush=True)
            time.sleep(2)
        if not idle():
            raise RuntimeError("PRODUCERS_DID_NOT_DRAIN")
        assert_housekeeping_dormant()
        targets = tuple([R / x for x in DOMAINS] + [PROTECTED, LEGACY])
        matches, inaccessible = writable_scope_fds(targets)
        if matches or inaccessible:
            raise RuntimeError("SCOPED_WRITER_OR_UNREADABLE_PROC")
        # Files can legitimately appear during the natural drain. Rebuild the
        # checkpoint manifest only AFTER writer quiescence, and compare two
        # inventories taken inside that bounded quiet window.
        entries = quiescent_checkpoint_rows()
        # Verify disjoint-timer fingerprints again after potentially long drain.
        assert_no_uncontrolled_spot_timers(watchdog)
        snapshot = checkpoint / "snapshot"
        restore = checkpoint / "restore_test"
        snapshot.mkdir(parents=True, mode=0o700)
        restore.mkdir(parents=True, mode=0o700)
        manifest = {}
        for p, rel in entries:
            manifest[str(rel)] = private_copy(p, snapshot / rel)
        matches, inaccessible = writable_scope_fds(targets)
        if matches or inaccessible:
            raise RuntimeError("POSTCOPY_WRITER_OR_UNREADABLE_PROC")
        # Catch changed timer configurations and unrelated rearmed failsafes
        # during multi-GiB copying, while allowing exactly our own timer.
        assert_no_uncontrolled_spot_timers(watchdog)
        assert_housekeeping_dormant()
        isolated_restore(snapshot, restore, manifest)
        snapshot_count = len(manifest)
        snapshot_bytes = sum(x["bytes"] for x in manifest.values())
        payload = {
            "model": "S8_P012B_SCOPED_PAPER_RECOVERY_CHECKPOINT_V1",
            "created_utc": start,
            "original_timer_states": before_states,
            "checkpoint_files": manifest,
            "isolated_restore_completed": True,
            "same_device_as_live": os.stat(snapshot).st_dev == os.stat(R).st_dev,
            "disk_failure_independent": os.stat(snapshot).st_dev != os.stat(R).st_dev,
            "full_writer_graph_closed": False,
            "cron_indirection_resolved": False,
            "s8_paper_cutover_authorized": False,
            "binance_live_order_action": False,
        }
        (checkpoint / "manifest.json").write_text(
            json.dumps(payload, sort_keys=True, indent=2) + "\n", encoding="utf-8")
        restored = True
        code = "CHECKPOINT_AND_ISOLATED_RESTORE_PASS__S8_NO_GO"
    except Exception as exc:
        code = "BLOCKED_" + type(exc).__name__ + "_" + str(exc).split(":")[0][:70]
    finally:
        signal.alarm(0)
        if stopped:
            resumed = restore_timers()
        print(json.dumps({
            "result": code, "checkpoint_root": str(checkpoint) if restored else "INCOMPLETE",
            "manifest_files": snapshot_count, "checkpoint_bytes": snapshot_bytes,
            "original_timers_restored": resumed if stopped else "UNCHANGED",
            "failsafe_armed": watchdog != "not_armed",
            "isolated_restore_passed": restored,
            "live_order_sent": False, "s8_cutover": False,
        }, sort_keys=True))
    return 0 if restored and (not stopped or resumed) else 4


if __name__ == "__main__":
    raise SystemExit(main())
