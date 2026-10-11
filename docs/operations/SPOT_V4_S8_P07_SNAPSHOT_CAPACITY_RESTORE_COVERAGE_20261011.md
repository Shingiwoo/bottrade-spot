# S8 P0.7 — Snapshot coverage and restore-capacity rehearsal (READ-ONLY)

Date: 2026-10-11. Change ID: `S8_P07_SNAPSHOT_CAPACITY_RESTORE_FIXTURE`. Owner: existing Unified BS/Signal Dev PAPER and S8 rollback safety. Status: **SOURCE-ONLY + VPS READ-ONLY METADATA, NOT A BACKUP; PRODUCTION FREEZE NO; S8 CUTOVER NO-GO**.

## Verified source of truth

- Git main at session start: `bf818ca6bdf6e6afd55e6a104d94506988f8e16e` (P0.6 postreceipt plus unrelated Macro W42 merges). P0.6 operator root receipt documented in `docs/operations/SPOT_V4_S8_P06_WRITER_CRON_CGROUP_FREEZE_RUNBOOK_20261011.md`. P0.6 cgroup survey read 18 cron files, no direct recognized references, but two processes each in active Unified BS and Signal Dev PAPER cgroups. Root and downstream writer ownership remain incomplete.
- Existing trusted release `/opt/bottrade-spot/releases/044de338988050e0f7628f5c7be5e564e1ae98b1` remains inert, production uses legacy root oneshot service. No stop/start or production file migration performed in this session.
- The existing ops file `scripts/ops/spot_v4_s8_transactional_rollback_synthetic_v1.py` already provides an offline test for five rollback sectors (units, timers, state, ledger, telegram). P0.7 complements it with **metadata-only production capacity and path coverage** plus a separate tiny isolated corruption/restore rehearsal; it is NOT a replacement for existing S8 rollback requirements.

## New read-only preflight

New script `scripts/ops/spot_v4_s8_p07_snapshot_capacity_restore_fixture_v1.py` runs **nonroot** and never invokes systemctl, changes state, opens state file content, creates backup, or enables production commands. Main entrypoint rejects flags, is NO-GO on any outcome (exit 4). It walks with `lstat` only, bounded by entries/depth; symlinks, special files, cross-device recursion and hardlinks are unsafe. Output comprises only named S8 domains, file counts, bytes and error reasons—no state JSON, ledger, tokens or dedup payload.

The scanner covers 12 declared legacy research domains from the existing S8 recursive inventory plus the separate protected micro-sonar state root. Counts `.tmp` separately so active-state backup planning cannot hide the size of preserved orphan evidence. Two **planning only** capacity budgets are calculated: at least two times active bytes and at least two times all bytes including temporaries, each also requiring an additional 4 GiB margin. Budgets are estimates, NOT verified actual disk allocation, backup consistency or proof that all underlying state roots were identified.

Fixture-only helper `restore_rehearsal_fixture` may copy/restore test data ONLY in a uniquely marked nonroot `/tmp/spot_s8_p07_fixture_*` directory (max 4 MiB); it compares SHA256 manifests for units, timers, state, ledger and telegram, rejects missing sectors, symlinks, root execution and tampered backups, and cleans only its synthetic copies. Tests never access production content; no production restore is claimed.

## Live VPS read-only receipt — 2026-10-11 11:37 UTC

| Field | Value |
|---|---:|
| Readable/scanned active file bytes | 1,487,752,754 |
| Historical `.tmp` file bytes within declared roots | 10,732,342,425 |
| Combined current apparent file bytes | 12,220,095,179 |
| Backup target reported available bytes | 197,864,873,984 |
| Planning requirement: 2x all bytes (including temp) | 24,440,190,358 |
| Capacity-only condition | Estimates fit |
| Every root complete/traversable | **FALSE** |
| Atomic snapshot / production restore | **FALSE** |

**Blocking gaps** (metadata only):

- `spot_v4_sonar_canonical_generation_bridge_v1`: legacy research path missing; not yet resolved whether retired, moved or omitted. Must not infer it is optional.
- `spot_v4_telegram_signal_lifecycle_v2`: legacy research path missing; not yet resolved where current Telegram lifecycle/dedup authority lives. Full recovery must cover actual dedup authority before freeze.
- `/opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1`: `DIRECTORY_UNREADABLE` for UID994; requires safely reviewed privileged metadata inventory, not permission weakening or speculative source-path remapping.

Receipt on VPS `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/s8_p07_snapshot_capacity_readonly_20261011.json`, SHA256 `237505e6c7d5a073f128a8870090d4a8228a4796a249a224fabb9f484f16e432`. Source SHA256 at tested branch `e5de5799fef06d2f63179f4e5e3244efd370ef9a081fe3cb14dcbc6478f6c34a`; verify exact source hash again postmerge. **This receipt is not an independent backup or atomic forensic snapshot.** 17/17 isolated fixture tests passed after correcting a test expectation: two hardlinked names AND one symlink must count as three unsafe file entries.

## Required safe next actions — NOT EXECUTED

1. Resolve actual authoritative live location of Telegram dedup/lifecycle, canonical-generation bridge, micro-sonar protected state and any active research root omitted by the previous S8 domain list. Correlate source callsites and unit env without disclosing secrets. Until then coverage incomplete.
2. Re-run metadata coverage as root only if necessary using an audited, SHA256-pinned, **separate** root-private read-only tool; the current P0.7 script explicitly forbids root execution, and MUST NOT be elevated.
3. Review owner/completion evidence for all writers and timers (P0.6). Obtain operator approval for an exact maintenance window with minimal-producing-timer pause, natural full cgroup drain and repeated no-writer FD evidence. A transient zero FD count does not prove writer freeze.
4. Design verified **atomic/coherent** backup of all required state, ledger, dedup, generation and unit/timer evidence. Verify file hashes and storage capacity for actual backup, then rehearse restore from an independent *production-equivalent* copy, not only small synthetic files.
5. Only after all gates, review separate root-owned quarantine controller that can preserve each stale `.tmp` inode and hash with same-filesystem reversible moves. No active JSON/events/Telegram file removal, no delete-by-age, no root run of UID994-writable code.
6. Restore original timer state, verify natural scheduler and ledger/dedup parity. Abort and revert if any gate fails; PAPER/BE/LIVE authority and S8 cutover remain unchanged.

## Test requirements and current decision

All P0.7 code tests are nonroot fixture-only, including missing path, symlink/hardlink, no file-content read, backup-capacity math, corrupted backup, missing ledger/dedup, root/CLI rejection and NO-GO. Run local wider regressions and canonical governance with actual PR body at exact source SHA; no paid GitHub Actions.

`ACTIVE_WRITERS_DRAINED=NO; ALL_BACKUP_ROOTS_COVERED=NO; COHERENT_SNAPSHOT=NO; REAL_RESTORE=NO; QUARANTINE=NO; S8_PAPER_CUTOVER=NO_GO`.

## Postmerge acceptance / candidate path locations — 2026-10-11

- PR [#1107](https://github.com/Shingiwoo/bottrade-spot/pull/1107) MERGED application source SHA `56310b0566277a4edef3d4e861e7ff842fc95726`, Git tree `30c150fcbbb0362c38981aef26f8303499077ec7`. Original main base `bf818ca6bdf6e6afd55e6a104d94506988f8e16e`.
- On exact PR branch, selected S8/Sonar regression **571 passed, 1 deselected** (preexisting `test_internal_scanner_blob_is_pinned`, known stale hash in earlier branch and base). Genuine PR-body canonical governance PASS; documentation sync PASS; Git diff check PASS. No paid hosted GitHub Actions.
- On exact merged source, directly affected P0.1–P0.7 plus Sonar regression **113/113 PASS**, canonical governance PASS, documentation sync PASS and diff check PASS. **No new root runtime activation or production backup was performed.**
- Additional UID994 metadata-only discovery under legacy research root found possible Telegram-related subdirectory `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_signal_dev_paper_v1/telegram`, plus `spot_v4_telegram_dry_run_renderer_v1` and other Telegram directories. These are **only possible candidate locations**, not verified canonical dedup/lifecycle authority; verify the exact source and runtime paths in a future scoped audit before approving recovery coverage.
- Missing historical `spot_v4_sonar_canonical_generation_bridge_v1` and `spot_v4_telegram_signal_lifecycle_v2` root names remain unresolved. Protected micro-sonar remains unreadable from UID994. No change was made to permissions or symlinks.

FINAL_STATUS=P07_GIT_MERGED__QA_571_PASS_1_BASELINE_DESELECTED__MERGED_QA_113_PASS__CAPACITY_ESTIMATE_FITS__SNAPSHOT_COVERAGE_INCOMPLETE__REAL_RESTORE_NO__PRODUCTION_FREEZE_NO__QUARANTINE_NO__S8_NO_GO
