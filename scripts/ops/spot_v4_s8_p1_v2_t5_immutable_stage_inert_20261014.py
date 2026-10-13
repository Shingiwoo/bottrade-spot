#!/usr/bin/env python3
"""S8 P1.1 Stage V2 T5 NEW immutable reviewed-source candidate (UNRUN).

Adapted from unconsumed P1 inert-source candidate, distinct from consumed Phase78 scripts. Source SHA is supplied as an
EXACT merged-main commit CLI argument because embedding it would be cyclic. Git HEAD, base and file allowlist are checked before staging.
All Git blobs, owner/modes, immutable base and venv are verified; failed new
staging is removed without changing the previous release.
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
import sys
import re
import tempfile

OLD_SHA = "0e90dfb0889684d185f97d5e8097c054d04e7258"
# Reviewed old 80f source/venv != effective BS unit pointer after rollback.
BS_POINTER_SHA = "1dfe2c311d9a24af351d9370028224529be1340f"
PAPER_SHA = "51f13dc2d670b1c47974a1bd7d33e6bdf897aa46"
BROKER_SHA = "3b433d6758c152d1a01166e0ae2fd08971e51303"
BASE_MAIN = "aaa0fb2b82ee18145e4a07fff2fb1d928e73fac6"
P1_REVIEW_BRANCH_HEAD = "2748d767650b23ac066686e9d56daba4580c8bf1"
WIRE_REVIEW_BRANCH_HEAD = "b7232c6c508ae55e51405fde3916734958539af4"
PREVIEW_REVIEW_BRANCH_HEAD = "435662fac7c4d96b8dbd7164d162ea784eb1d6d8"
T2_REVIEW_BRANCH_HEAD = "65ab3c612e242d1d4cd5d90cdae817cd8ce80b4d"
T3_REVIEW_BRANCH_HEAD = "f54482e46ae0163f5a5da98cf21a2444f41e3dfb"
T4_REVIEW_BRANCH_HEAD = "a50eda6ba7a71825a50b483cb0711ab565e2b8bd"
EXPECTED_NEW_TREE_COUNT = 2954
EXPECTED_CHANGED_PATHS = 69
SOURCE_SHA = ""  # only reviewed merged-main SHA via --source-sha; never PR HEAD
REPO = Path("/nonexistent-unconfigured-repo")  # set only by --repo-root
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
    "spot-s8-public-market-bs.service",
    "spot-s8-public-market-paper.service",
    "spot-s8-telegram-notifier.service",
)
# Five public Social Radar Shadow source files merged in main PR #1182.
# Preserve exact reviewed blobs and deny source drift when staging P1.
SOCIAL_RADAR_BLOBS = {
    "docs/SPOT_SOCIAL_INTELLIGENCE_SOURCE_RADAR_SHADOW_V1_20261013.md": "b77bbff69de8b6ad542d2d6064a45b17d204422a",
    "screener_v33/spot_v4/public_social_source_radar_v1.py": "c11cc22196cc95e7b7e4278a6873e1866c1c79a0",
    "scripts/ops/run_public_social_source_radar_shadow_v1.sh": "626f949d2e32258d325f1391042c1f06b0b6ab51",
    "scripts/spot_v4_public_social_source_radar_v1.py": "9256b4ad8041fb781a27208e8a328538f3266353",
    "tests/test_spot_v4_public_social_source_radar_v1.py": "f14cfe5546dddd73a9df6e8d1c9ab2c317b2a1e3",
}

# T5 pins exact tested T4 source. Any code change needs new review.
PINNED_STAGE_V2_T4_BLOBS = {
    "scripts/spot_v4_strategy_matrix_shadow_v1.py": "df4d06c82a88c20b34e851008296fe43ac320ac0",
    "scripts/spot_v4_unified_opportunity_v1.py": "aebd9ac10acaddeb86ea0c756b37e57730976f90",
    "screener_v33/spot_v4/stage_episode_continuity_v2.py": "2e7ed9c90cc469fbf48d446752079443dce923bd",
    "screener_v33/spot_v4/stage_episode_owner_ledger_v2.py": "6de5b0355c979f74eea2e47139c7272eb8970156",
    "screener_v33/spot_v4/stage_episode_transition_writer_v2.py": "08de5ecb4f76db447c9ea28d8235451c98f1a734",
    "scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py": "6f1801841306359de11b141161a7c112415ea48e",
    "tests/test_spot_v4_stage_v2_existing_owner_wiring_20261013.py": "9be53418725fbf34bc2c45c8525449e343f051e3",
    "tests/test_spot_v4_stage_v2_natural_owner_opt_in_20261013.py": "ea39d799664c3f6031b80cc3130291a0238e2c0b",
    "tests/test_spot_v4_stage_v2_natural_once_operator_20261013.py": "4abe1b85ee1024a655a9d591e7746a4f9ef8ae35",
    "tests/test_spot_v4_stage_v2_t4_natural_receipt_guard_20261013.py": "34df15a60f6200ba7e9536046beffcf801891ed8",
}

# Named mandatory paths, never templated placeholders.
REQUIRED_CHANGED = frozenset({
    "screener_v33/smc.py",
    "screener_v33/spot_v4/unified_opportunity_v1.py",
    "screener_v33/spot_v4/lane_parent_thesis_lifecycle_v1.py",
    "scripts/spot_v4_unified_opportunity_v1.py",
    "scripts/spot_v4_strategy_matrix_shadow_v1.py",
    "scripts/ops/spot_v4_s8_p1_immutable_stage_inert_20261013.py",
    "tests/ops/test_spot_v4_s8_p1_immutable_stage_inert_20261013.py",
    "docs/operations/SPOT_V4_P1_NEW_IMMUTABLE_RELEASE_STAGING_GATE_20261013.md",
    "scripts/ops/spot_v4_s8_p1_v2_immutable_stage_inert_20261013.py",
    "tests/ops/test_spot_v4_s8_p1_v2_new_immutable_preview_20261013.py",
    "docs/operations/SPOT_V4_P1_V2_NEW_IMMUTABLE_RELEASE_PREP_20261013.md",
    "scripts/ops/spot_v4_s8_p1_v2_t3_immutable_stage_inert_20261013.py",
    "tests/ops/test_spot_v4_s8_p1_v2_t3_immutable_manifest_20261013.py",
    "docs/operations/SPOT_V4_P1_V2_T3_RELEASE_MANIFEST_GATE_20261013.md",
    "scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py",
    "tests/test_spot_v4_stage_v2_natural_owner_opt_in_20261013.py",
    "tests/test_spot_v4_stage_v2_natural_once_operator_20261013.py",
    "tests/test_spot_v4_stage_v2_t4_natural_receipt_guard_20261013.py",
    "docs/operations/SPOT_V4_P1_STAGE_V2_T4_NATURAL_LEDGER_RECEIPT_GUARD_20261013.md",
    "docs/operations/SPOT_V4_P1_V2_T5_IMMUTABLE_MANIFEST_GATE_20261014.md",
    "scripts/ops/spot_v4_s8_p1_v2_t5_immutable_stage_inert_20261014.py",
    "tests/ops/test_spot_v4_s8_p1_v2_t5_immutable_manifest_20261014.py",
    "screener_v33/spot_v4/stage_episode_owner_ledger_v2.py",
    "screener_v33/spot_v4/stage_episode_transition_writer_v2.py",
    "tests/test_spot_v4_stage_v2_existing_owner_wiring_20261013.py",
})

ALLOWED_CHANGED = frozenset((
    "docs/operations/SPOT_V4_P1_V2_T5_IMMUTABLE_MANIFEST_GATE_20261014.md",
    "scripts/ops/spot_v4_s8_p1_v2_t5_immutable_stage_inert_20261014.py",
    "tests/ops/test_spot_v4_s8_p1_v2_t5_immutable_manifest_20261014.py",
    "docs/operations/SPOT_V4_P1_STAGE_V2_T4_NATURAL_LEDGER_RECEIPT_GUARD_20261013.md",
    "tests/test_spot_v4_stage_v2_t4_natural_receipt_guard_20261013.py",
    "docs/operations/SPOT_V4_P1_V2_NEW_IMMUTABLE_RELEASE_PREP_20261013.md",
    "docs/operations/SPOT_V4_P1_STAGE_EPISODE_CONTINUITY_V2_RESEARCH_GATE_20261013.md",
    "docs/plans/BOTTRADE_SPOT_MASTER_PLAN_P1_V2_WIRE01_20261013.md",
    "scripts/ops/spot_v4_s8_p1_v2_immutable_stage_inert_20261013.py",
    "screener_v33/spot_v4/stage_episode_continuity_v2.py",
    "screener_v33/spot_v4/stage_episode_owner_ledger_v2.py",
    "screener_v33/spot_v4/stage_episode_transition_writer_v2.py",
    "tests/ops/test_spot_v4_s8_p1_v2_new_immutable_preview_20261013.py",
    "tests/test_spot_v4_stage_episode_continuity_v2_contract_20261013.py",
    "tests/test_spot_v4_stage_episode_owner_ledger_v2_20261013.py",
    "tests/test_spot_v4_stage_episode_transition_writer_v2_20261013.py",
    "tests/test_spot_v4_stage_v2_existing_owner_wiring_20261013.py",
    "CHANGELOG.md",
    "docs/operations/SPOT_V4_P1_STAGE_V2_NATURAL_BS_ONLY_ONCE_SOURCE_GATE_20261013.md",
    "scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py",
    "tests/test_spot_v4_stage_v2_natural_owner_opt_in_20261013.py",
    "tests/test_spot_v4_stage_v2_natural_once_operator_20261013.py",
    "docs/operations/SPOT_V4_P1_V2_T3_RELEASE_MANIFEST_GATE_20261013.md",
    "scripts/ops/spot_v4_s8_p1_v2_t3_immutable_stage_inert_20261013.py",
    "tests/ops/test_spot_v4_s8_p1_v2_t3_immutable_manifest_20261013.py",
    "docs/operations/SPOT_V4_CHATC_L3L4_S8_EXACT_MAIN_SOURCE_RECONCILIATION_20261012.md",
    "docs/operations/SPOT_V4_P1_NEW_IMMUTABLE_RELEASE_STAGING_GATE_20261013.md",
    "docs/operations/SPOT_V4_P1_STAGE_PATTERN_LANE_INTEGRATION_GATE_20261013.md",
    "docs/operations/data/CHAT_C_L3_POST_T0_EXISTING_REPLAY_RECEIPT_20261011.json",
    "docs/operations/data/CHAT_C_L3_T1_EVENT_COVERAGE_RECEIPT_20261011.json",
    "screener_v33/smc.py",
    "screener_v33/spot_v4/lane_parent_thesis_lifecycle_v1.py",
    "screener_v33/spot_v4/native_htf_structure_v1.py",
    "screener_v33/spot_v4/unified_generation_requalification_v1.py",
    "screener_v33/spot_v4/unified_invalidation_research_v1.py",
    "screener_v33/spot_v4/unified_opportunity_v1.py",
    "scripts/ops/spot_v4_s8_p1_immutable_stage_inert_20261013.py",
    "scripts/spot_v4_strategy_matrix_shadow_v1.py",
    "scripts/spot_v4_unified_opportunity_v1.py",
    "tests/ops/test_spot_v4_s8_p1_immutable_stage_inert_20261013.py",
    "tests/research/spot_v4_l3_four_coin_natural_t0_preflight_v1.py",
    "tests/test_smc_cup_pennant_l2_2.py",
    "tests/test_smc_double_reversal_l1_1.py",
    "tests/test_smc_flags_l1_2.py",
    "tests/test_smc_head_shoulders_l2_1.py",
    "tests/test_smc_symmetric_l2_3.py",
    "tests/test_smc_triangles_l1_3.py",
    "tests/test_smc_wedges_l1_4.py",
    "tests/test_spot_v4_fast_15m_pattern_evidence_v1.py",
    "tests/test_spot_v4_l3_existing_replay_decision_audit_v1.py",
    "tests/test_spot_v4_l3_four_coin_natural_t0_asof_v1.py",
    "tests/test_spot_v4_l3_phase3_generation_event_provenance_additive_v1.py",
    "tests/test_spot_v4_l3_stage_cycle_diagnostics_owner_v1.py",
    "tests/test_spot_v4_l3_stage_provenance_existing_owner_writer_v1.py",
    "tests/test_spot_v4_l3_stage_provenance_owner_receipt_v1.py",
    "tests/test_spot_v4_l3_t1_archive_provenance_gate_v1.py",
    "tests/test_spot_v4_l4_parent_child_attestation_watch_v1.py",
    "tests/test_spot_v4_l4_three_lane_pattern_confluence_watch_v1.py",
    "tests/test_spot_v4_movement_episode_snapshot_join_l3_5.py",
    "tests/test_spot_v4_movement_stage_provenance_l3_6.py",
    "tests/test_spot_v4_native_htf_structure_v1.py",
    "tests/test_spot_v4_p1_eight_stage_fourteen_pattern_three_lane_contract_20261013.py",
    "tests/test_spot_v4_ready_starvation_s7_causal_replay_v1.py",
    "tests/test_spot_v4_s8_candidate_credential_child_boundary_v1.py",
    "tests/test_spot_v4_s8_hotpath_opt_in_v1.py",
    "tests/test_spot_v4_unified_opportunity_movement_stage_l3_1.py",
    "tests/test_spot_v4_unified_opportunity_phase_facts_l3_4.py",
    "tests/test_spot_v4_unified_opportunity_stage_facts_l3_2.py",
    "tests/test_spot_v4_unified_opportunity_stage_projection_l3_3.py",
))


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
    if len(manifest) != EXPECTED_NEW_TREE_COUNT:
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


def assert_candidate_unit_pointers() -> None:
    """Exact effective pointers, never infer BS runtime from release source."""
    expected = {
        CANDIDATES[0]: BS_POINTER_SHA,
        CANDIDATES[1]: PAPER_SHA,
        CANDIDATES[2]: BROKER_SHA,
        CANDIDATES[3]: BROKER_SHA,
        CANDIDATES[4]: BROKER_SHA,
    }
    for unit, pinned in expected.items():
        raw = call("systemctl", "show", unit, "-p",
                   "ExecStart,WorkingDirectory").stdout
        fields = dict(row.split("=", 1) for row in raw.splitlines()
                      if "=" in row)
        exe = fields.get("ExecStart", "")
        directory = fields.get("WorkingDirectory", "")
        root = "/opt/bottrade-spot/releases/" + pinned
        if (directory != root + "/app"
                or "path=" + root + "/venv/bin/python" not in exe
                or SOURCE_SHA in exe
                or SOURCE_SHA in directory):
            raise RuntimeError("candidate_unit_release_drift")


def preflight() -> tuple[list, list]:
    if os.geteuid() != 0:
        raise RuntimeError("root_required")
    if (not re.fullmatch(r"[0-9a-f]{40}", SOURCE_SHA)
            or SOURCE_SHA in (OLD_SHA, PAPER_SHA, BROKER_SHA,
                              P1_REVIEW_BRANCH_HEAD, WIRE_REVIEW_BRANCH_HEAD,
                              PREVIEW_REVIEW_BRANCH_HEAD, T2_REVIEW_BRANCH_HEAD,
                              T3_REVIEW_BRANCH_HEAD, T4_REVIEW_BRANCH_HEAD,
                              BASE_MAIN)):
        raise RuntimeError("bad_new_exact_sha")
    if call("git", "-c", "safe.directory=" + str(REPO), "-C", str(REPO),
            "rev-parse", "HEAD").stdout.strip() != SOURCE_SHA:
        raise RuntimeError("git_head_drift")
    if call("git", "-c", "safe.directory=" + str(REPO), "-C", str(REPO),
            "cat-file", "-t", SOURCE_SHA).stdout.strip() != "commit":
        raise RuntimeError("source_sha_not_commit")
    # Never accept a Draft feature branch or dirty checkout for root staging.
    if call("git", "-c", "safe.directory=" + str(REPO), "-C", str(REPO),
            "rev-parse", "HEAD").stdout.strip() != SOURCE_SHA:
        raise RuntimeError("worktree_head_not_exact_source")
    if call("git", "-c", "safe.directory=" + str(REPO), "-C", str(REPO),
            "rev-parse", "refs/remotes/origin/main").stdout.strip() != SOURCE_SHA:
        raise RuntimeError("not_approved_merged_main_commit")
    if call("git", "-c", "safe.directory=" + str(REPO), "-C", str(REPO),
            "status", "--porcelain").stdout.strip():
        raise RuntimeError("dirty_checkout")
    # Local origin/main can be forged by an untrusted checkout. Require the
    # actual GitHub main ref to equal the exact staged source commit.
    remote = call("git", "-c", "safe.directory=" + str(REPO), "-C", str(REPO),
                  "remote", "get-url", "origin").stdout.strip()
    if remote != "https://github.com/Shingiwoo/bottrade-spot.git":
        raise RuntimeError("untrusted_git_origin")
    latest = call("git", "-c", "safe.directory=" + str(REPO), "-C", str(REPO),
                  "ls-remote", "--heads", "origin", "refs/heads/main",
                  timeout=25).stdout.split()
    if len(latest) != 2 or latest != [SOURCE_SHA, "refs/heads/main"]:
        raise RuntimeError("remote_main_not_exact_source")
    call("git", "-c", "safe.directory=" + str(REPO), "-C", str(REPO),
         "merge-base", "--is-ancestor", BASE_MAIN, SOURCE_SHA)
    changed = call("git", "-c", "safe.directory=" + str(REPO), "-C",
                   str(REPO), "diff", "--name-only", BASE_MAIN, SOURCE_SHA)
    paths = frozenset(changed.stdout.splitlines())
    mandatory = REQUIRED_CHANGED
    # Require the FULL exact reviewed source delta, not only a subset: a
    # missing required research/test/doc path is a changed release contract.
    if (not mandatory.issubset(paths) or paths != ALLOWED_CHANGED
            or len(paths) != EXPECTED_CHANGED_PATHS):
        raise RuntimeError("unreviewed_source_delta")
    if CUTOVER.exists() or CUTOVER.is_symlink() or FINAL.exists() or FINAL.is_symlink():
        raise RuntimeError("cutover_or_release_target_exists")
    for unit in TIMERS:
        if (call("systemctl", "show", unit, "-p", "ActiveState", "--value").stdout.strip()
                != "active"):
            raise RuntimeError("legacy_timer_inactive")
        if (call("systemctl", "show", unit, "-p", "UnitFileState", "--value").stdout.strip()
                != "enabled"):
            raise RuntimeError("legacy_timer_disabled")
    # A prior failed d230 BS transient cycle intentionally rolled its unit
    # pointer back to 1dfe. d230 is still the immutable source/venv base.
    # Pin each effective unit separately and require both executable+workdir.
    assert_candidate_unit_pointers()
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
    if len(old_manifest) != 2888 or len(new_manifest) != EXPECTED_NEW_TREE_COUNT:
        raise RuntimeError("git_scope_drift")
    # Do not permit collateral edits to the canonical public client or Fresh pin:
    # preserve Chat B's reviewed exact Git blob from the historical S8 source.
    new_blobs = {str(path): blob for path, blob, _ in new_manifest}
    for pinned_path, pinned_blob in PINNED_STAGE_V2_T4_BLOBS.items():
        if new_blobs.get(pinned_path) != pinned_blob:
            raise RuntimeError("reviewed_stage_v2_wire_blob_drift")
    for radar_path, radar_blob in SOCIAL_RADAR_BLOBS.items():
        if new_blobs.get(radar_path) != radar_blob:
            raise RuntimeError("social_radar_main_blob_drift")
    old_blobs = {str(path): blob for path, blob, _ in old_manifest}
    for preserved in (
        "screener_v33/client.py",
        "scripts/spot_v4_bs_fresh_rotation_refresh_v1.py",
        "scripts/spot_v4_bs_pure_discovery_refresh_v1.py",
        "scripts/spot_v4_s8_native_subprocess_v1.py",
        "scripts/spot_v4_unified_market_context_v1.py",
        "scripts/ops/spot_v4_s8_public_market_unix_broker_v1.py",
        "screener_v33/spot_v4/s8_public_market_uds_client_v1.py",
        "scripts/ops/spot_v4_s8_phase78_immutable_stage_20261013.py",
        "scripts/ops/spot_v4_s8_phase78_bs_only_once_20261013.py",
        "scripts/spot_v4_canonical_signal_dev_paper_v1.py",
    ):
        if new_blobs.get(preserved) != old_blobs.get(preserved):
            raise RuntimeError("security_pin_or_broker_drift")
    # All source and test paths are Git blob verified as a single exact tree.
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
            "result": "PASS_S8_P1_V2_T5_INTEGRATED_IMMUTABLE_RELEASE_STAGED_INERT",
            "source_git_sha": SOURCE_SHA,
            "source_blob_parity": len(manifest),
            "candidate_source_changed_exact_allowlist": True,
            "p1_stage_pattern_lane_source_candidate": True,
            "stage_v2_source_review_pins_preserved": True,
            "t5_exact_delta_reviewed": True,
            "client_git_blob_pin_unchanged": True,
            "social_radar_reviewed_blob_pin_unchanged": True,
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
    import argparse
    global SOURCE_SHA, REPO, FINAL
    parser = argparse.ArgumentParser()
    parser.add_argument("--source-sha", required=True)
    parser.add_argument("--repo-root", type=Path, required=True)
    args = parser.parse_args()
    SOURCE_SHA = args.source_sha
    REPO = args.repo_root
    FINAL = RELEASES / SOURCE_SHA
    if (not re.fullmatch(r"[0-9a-f]{40}", SOURCE_SHA)
            or REPO.is_symlink() or not REPO.is_dir()
            or REPO.resolve(strict=False).is_relative_to(Path("/var/lib/bottrade-spot-s8"))
            or REPO.resolve(strict=False).is_relative_to(Path("/mnt/spot"))):
        print(json.dumps({"result": "BLOCKED_INVALID_SOURCE_OR_REPO"}))
        return 4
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
