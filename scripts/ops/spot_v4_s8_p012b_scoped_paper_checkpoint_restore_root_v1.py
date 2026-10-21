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


def assert_no_uncontrolled_spot_timers() -> tuple[str, ...]:
    """Fail before maintenance side effects if other Spot schedulers remain live.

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
    for resume_timer in sorted(pending_resumes):
        result = command("systemctl", "is-active", resume_timer, check=False)
        state = result.stdout.strip()
        if state in ("active", "activating", "deactivating", "reloading"):
            raise RuntimeError("P012B_PENDING_PRIOR_AUTO_RESUME:" + resume_timer)
        if state not in ("inactive", "failed"):
            raise RuntimeError("P012B_AUTO_RESUME_STATE_UNKNOWN:" + resume_timer)
    extras = []
    for timer in sorted(found - set(TIMERS) - {HOUSEKEEPING_TIMER}):
        state = command("systemctl", "is-active", timer, check=False).stdout.strip()
        if state in ("active", "activating", "deactivating", "reloading"):
            extras.append(timer)
        elif state not in ("inactive", "failed"):
            raise RuntimeError("SPOT_TIMER_STATE_UNKNOWN:" + timer)
    if extras:
        raise RuntimeError("OUTSIDE_SCOPE_ACTIVE_SPOT_TIMER:" + ",".join(extras))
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
