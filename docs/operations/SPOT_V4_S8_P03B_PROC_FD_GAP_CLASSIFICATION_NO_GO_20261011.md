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
