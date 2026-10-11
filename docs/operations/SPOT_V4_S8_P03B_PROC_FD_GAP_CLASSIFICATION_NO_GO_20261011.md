# S8 P0.3b — Classify unreadable proc FD gaps without relaxing quarantine NO-GO

Status: SOURCE-ONLY ROOT PREFLIGHT IMPROVEMENT / ROOT RE-RUN PENDING / PRODUCTION QUARANTINE NO / S8 NO-GO.
Date: 2026-10-11. Owner: existing Unified Attention Sonar / Unified BS research writer safety.

## Operator P0.3 receipt verified by user output, not independently opened

- Root operator's pinned script reported OK, exit code 4 as designed, verdict BLOCKED_WRITER_FREEZE_AND_RECOVERY_NOT_ATTESTED.
- Two observation passes: temp file count **201**, temp file bytes **10,624,339,097**, legacy age/UID candidate count **148**, temp and state FD counts **0 observed**, but **one /proc FD directory or entry unreadable/racing in EACH pass**, therefore `complete=false`.
- Metadata fingerprint stable between scans. Report SHA256 supplied by operator: `e620550c718ea249a7abab4c825f533558da0abeb3aa0e1a26c4c24bf76a85f8`; private root receipt remains operator-held. This SHA is transcribed from supplied output, not independently rehashed by the assistant.
- Nine Spot timers active, including Unified BS and Signal Dev. `WRITERS_FROZEN=false`, `QUARANTINE_PERFORMED=false`, `S8_CUTOVER=false`.
- **Zero observed current open file descriptors is NOT a freeze proof.** A single unreadable process/FD leaves the coverage incomplete. Even a future scan with zero gaps cannot prove no new writer will start while timers run.

## Source analysis / defect

The existing root-only read-only survey in `scripts/ops/spot_v4_s8_p03_writer_fd_scheduler_root_readonly_gate_v1.py` counted `unreadable_or_raced_entries` but did not distinguish whether the loss happened while listing a process FD directory or reading/stat-ing an individual FD, nor whether the OS signaled permissions, vanished process or other race. Thus the one incomplete entry cannot be triaged using the old summarized receipt alone.

## Minimal change

Add only diagnostic counters: `fd_error_categories`, `cwd_error_categories`, and `fd_survey_zero_gap`. Categories separate `ACCESS_DENIED`, `PROCESS_VANISHED`, `FD_ENTRY_VANISHED`, `OTHER_OS_ERROR` and whether the failure occurred at `FD_DIRECTORY` or `FD_ENTRY`. No PID, cmdline, environ, open file contents, credentials, or private paths are printed. Permission and scan-race cases remain counted, and `complete` stays false whenever any FD error remains. CWD diagnostics are explicitly auxiliary: they do not claim FD coverage, and even successful FD scans leave `open_fd_zero_claim=false`.

Root script remains read-only, root-only, refuses any extra CLI arguments, emits JSON and always exits 4. No modification to production Sonar state, existing temp files, event ledgers, Telegram dedup, services, timers, READY, PAPER, BE or LIVE. Root privileges only enable metadata access, not state changes.

## Targeted QA and governance

New tests cover access denied, disappeared process, FD directory gap, disappearing per-FD stat, CWD permission and unchanged fail-closed semantics. Run existing P0.3/P0.2/P0.1, Sonar regression, canonical governance and documentation-sync locally from exact source SHA; no paid GitHub Actions. Update postmerge test counts and SHA in this document.

## Root-only operator step — subsequent explicit check

Use the exact source from the merged commit. Compare SHA256 to the approved hash after copying into `/root` with mode 0700, using a separate root-private receipt. Never execute a script directly from UID994-writable staging as root. Expected exit 4, even if all FD checks pass. Do not stop schedulers or quarantine based solely on this check.

## Next safety work

Identify each writer and all timer/cron/sidecar owners, design a bounded coordinated writer-freeze and state safety receipt and explicitly approved restore/quarantine procedure. Only a separate future controlled session may implement actual movement. `PRODUCTION_QUARANTINE=NO`, `WRITERS_FROZEN=NO`, `ROLLBACK_RESTORE_TESTED=NO`, `S8_PAPER_CUTOVER=NO_GO`.

## Postmerge verification — 2026-10-11

- PR [#1094](https://github.com/Shingiwoo/bottrade-spot/pull/1094) MERGED; application source SHA `a81ea5b97fdd53b10e66d445ea8b50882d3946f3`, tree `44d66d5220d5b808df504589c68bf8dad38c90ea`.
- Exact PR HEAD `011ead4f52cc76f2682432ea96efc31232dd5f2a` from verified base `479ac45230736c1cf2bd4bf0f5c6c31049efdf3d` ran **503/503 selected regressions PASS** with installed root release `044de` Python interpreter and Git checkout source, not runtime deployment.
- Exact merged source **59/59 PASS**, canonical governance with actual PR body PASS, docs-sync PASS, `git diff --check` PASS, zero-paid-GitHub-Actions gate PASS.
- Merged script byte parity with staged root-only diagnostic PASS. Source staged at `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/s8_p03b_fd_visibility_root_readonly_operator_20261011.py`; SHA256 `b5f8fea2500108d7d63f1e4085281e6ee284a2559d85e772c24ce34c32d1f8d1`.
- Running staged script as UID994 yields `BLOCKED_ROOT_REQUIRED` and exit 40; operator root rerun not yet performed. The new fields can classify whether the earlier one unreadable FD relates to denied access, a vanished process, a vanished FD entry, or another OS failure. This does NOT remove the requirement for coordinated writer freeze.
- No Sonar historical temp was moved, written, quarantined or deleted; no legacy service/timer was restarted, no root script was executed by assistant, no S8 PAPER/LIVE cutover.

FINAL_STATUS=P03B_GIT_MERGED__503_REGRESSION_PASS__EXACT_MERGE_59_PASS__ROOT_PRODUCTION_DIAGNOSTIC_PENDING__NO_QUARANTINE__S8_NO_GO

## Operator P0.3b result received — 2026-10-11; no quarantine authorization

Operator supplied the output of the SHA256-pinned root-private copy `/root/.spot-s8-p03b-AP0uzsLL/gate.py`: script SHA verification `OK`; expected `READONLY_EXIT=4`; verdict `BLOCKED_WRITER_FREEZE_AND_RECOVERY_NOT_ATTESTED`; temp metadata stable in the sampled scans. This is a user-provided receipt excerpt; the private report file was NOT independently opened or rehashed by the assistant.

Operator-reported first FD scan: `fds_pointing_to_temp_inodes=0`, `unreadable_or_raced_entries=1`, `fd_error_categories={"FD_ENTRY_FD_ENTRY_VANISHED":1}`, `cwd_error_categories={}`, `complete=false`. Second scan **identical**. `WRITERS_FROZEN=false`, `QUARANTINE=false`, `S8_CUTOVER=false`.

Reported private root receipt `/root/.spot-s8-p03b-AP0uzsLL/report.json`, SHA256 `8aaec860e0fc5ec657c01a0a08a53c466a2d251c95d662ba1d47d9eed89cc22e` (not independently rehashed). FD_ENTRY_VANISHED is consistent with a race (the file descriptor is no longer present when metadata is checked); it does not show PermissionError, identify a particular writer, or prove safe freeze. The survey is an instantaneous observation and cannot guarantee that systemd/cron cannot start new writers.

### Fresh read-only source and runtime corroboration

- Git starting `main` verified at `529f209cb7fb41e37be720d9e7f57337bad8e12a`; installed immutable runtime `/opt/bottrade-spot/releases/044de338988050e0f7628f5c7be5e564e1ae98b1` remains inert. Unified BS/Signal Dev legacy executables were still referenced on VPS; the respective timers plus storage-housekeeping timer active as of 09:39 UTC.
- Verified caller `scripts/spot_v4_strategy_matrix_shadow_v1.py::_run_unified_attention_sonar_sidecar` invokes Sonar via `subprocess.run(..., timeout=15)`; on timeout Python's subprocess.run terminates the child. Sonar legacy `atomic_json()` writes full JSON temp, then `os.replace()`. A forced child termination during large writes can bypass Python cleanup, consistent with persistent orphan `.tmp` files. **This is a plausible mechanism, not confirmed event attribution.** The limited accessible journal grep returned no confirming TimeoutExpired line.
- Snapshot metadata as of 09:42 UTC: `forward_state.json` 211,198,436 bytes and `forward_latest.json` 209,407,039 bytes; large writes are a performance risk worth separately measuring. No timeout parameter, write logic, or runtime settings were changed in this session.

### Next controlled freeze and quarantine prerequisites

1. Map **all** writers and scheduler entries, including parent Unified BS, its nested Sonar subprocess, Signal Dev, storage-housekeeping, root and relevant user crontabs, and any standalone invocation. Confirm actual `systemd` unit fragments, active jobs, child Cgroups and ownership, not merely file PID suffixes.
2. Prepare a reversible, operator-approved maintenance window: record exact timer enable/active state and unit file hashes; pause only the confirmed producing scheduler timers (not globally); drain currently running services and descendants without killing state writers mid-rename; obtain a complete no-writer and process FD receipt. Quiescence is a **coordinated state**, not inferred from two observational scans.
3. Snapshot required active state/ledger/dedup with a bounded, atomic/recovery-aware manifest, verify backup mount and capacity, and rehearse restoration on a separate copy before any quarantining. Preserve all existing state, Telegram and append-only events.
4. Only after explicit review of a SHA-pinned root-private quarantine implementation and a real freeze receipt, move **individually approved** stale `.tmp` files to a protected same-filesystem quarantine with inode/mtime/dev and content SHA256 receipt. Do not delete, truncate or batch-move 201 files based solely on age/FD observation. Verify forward state and ledger parity before and after; restore in case of failure.
5. Restore original approved scheduler configuration and verify natural subsequent runs separately; rollback production quarantine if any acceptance fails. Handle Sonar's 15-second subprocess deadline as a **separate source/QA issue** (measure timeout frequencies and partial temp growth before changing runtime).

**POST_OPERATOR_STATUS=FD_GAP_CLASSIFIED_AS_VANISHED_RACE__ROOT_READONLY_PASS_AS_DIAGNOSTIC__WRITER_FREEZE_NOT_ATTESTED__PRODUCTION_QUARANTINE_NO__S8_PAPER_NO_GO.**
