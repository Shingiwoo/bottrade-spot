# S8 P0.5 — Writer-freeze readiness, pinned systemd manifest and synthetic timer restoration

Date: 2026-10-11.
Status: **SOURCE-ONLY + READ-ONLY VPS MANIFEST; NO REAL TIMER FREEZE / NO PRODUCTION SNAPSHOT / S8 NO-GO**.
Change ID: `SPOT_V4_S8_P05_FREEZE_READINESS_AND_RESTORE_FIXTURE`.
Owner: existing Unified BS, Canonical Signal Dev PAPER and Storage Housekeeping ops boundary. No extra decision owner or service.

## Verified Git/source checkpoint

- Current Git base main before repair: `77bf8b0ea131a9cfe28ecdea40dcdc63fd0e79e8`. Source-only P0.4 timeout observability was merged as `26f96f9e516ab6bccd34ecad2d25f02ac3553159`; it was not deployed.
- Installed root-owned release `044de338988050e0f7628f5c7be5e564e1ae98b1` remains inert. Active systemd services use legacy Python in `/home/coin_screener_v4_0_0_rc1_1/.venv/bin/python`.
- Previous Sonar P0.2 evidence classified 148 old-file candidates from a 201-file cohort; P0.4 rechecked 203 temporary entries. Neither number is a production-safe quarantine allowlist.

## Live read-only systemd and writer context

- `spot-v4-unified-bs-v1.timer`: active/enabled, `OnCalendar=*-*-* *:00/5:00`, `Persistent=true`, `RandomizedDelaySec=10`. Its oneshot service runs root legacy Unified BS and starts Sonar as a subprocess. Service can remain `activating` for the whole job.
- `spot-v4-canonical-signal-dev-paper-v1.timer`: active/enabled, `OnCalendar=*-*-* *:*:45`, `Persistent=true`, `RandomizedDelaySec=3`. Root legacy Signal Dev remains a candidate transitive writer until verified otherwise.
- `spot-v4-storage-housekeeping.timer`: active/enabled, `OnActiveSec=10min`, `AccuracySec=1min`, `Persistent=true`; executes a separate housekeeping helper. Housekeeping action scope was **not** fully proven, so its state must be preserved.
- Six corresponding unit fragments currently exist under `/etc/systemd/system`, owned by root with no drop-ins at time of inspection. Source hashes are explicitly pinned in the P0.5 read-only diagnostic; any fragment change causes `every_known_fragment_matches_pin=false`.
- Nine active Spot timers total at inspection. In addition to the three above: A2 refresh, account-performance reconcile, account-performance, custom signal, FRED daily, and taker-flow. Other active writers and non-systemd launchers are still an explicit coverage gap; never stop all nine as a group.
- Root P0.3b receipt showed one transient `FD_ENTRY_FD_ENTRY_VANISHED` during each scan, with no currently visible temp FD. This is not writer-freeze proof.

## New source behavior: NO control-plane mutation

Added `scripts/ops/spot_v4_s8_p05_writer_freeze_readonly_manifest_rehearsal_v1.py` with a strict **nonroot** entrypoint. It uses `systemctl show` and `systemctl list-timers` only; checks exact root-owned pinned six unit fragment hashes and absence of drop-ins. It never calls `systemctl stop/start`, disables/starts a timer, changes ACL, reads state payload or touches Sonar files. The CLI rejects arguments; every run returns exit `4` and `NO_GO_PRODUCTION_FREEZE_AND_ROLLBACK_UNATTESTED` or explicit incomplete failure.

An **in-memory synthetic fixture** models staging the inactive timer state and reversing timer changes in reverse order back to their EXACT prior `active`/`inactive` values. Failure injection at every stage proves restoration. The synthetic fixture does not call systemd and **does NOT attest a real service drain, timer freeze, snapshot, quarantine or restore**.

## Live VPS receipt (no root, metadata only)

- As-of 2026-10-11 P0.5 observation, two read-only systemd manifests matched: `two_pass_metadata_stable=true`, six pinned fragments `every_known_fragment_matches_pin=true`, all **9** expected active Spot timers accounted for and `unknown_active_spot_timers=[]`.
- Snapshot unit states: all three reviewed timer units active; Unified BS service `activating`, Signal Dev and Housekeeping service `inactive` during the sampled window. Dynamic status may change at any time.
- Synthetic fixture result: `all_prior_timer_states_restored=true`; `production_timers_touched=false`.
- Receipt: `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/s8_p05_readonly_freeze_readiness_20261011.json`; SHA256 `98d0e1ddc56e011a7cd3e26894c59873331f932d10392921d68bb0abf7f7b27e`. This receipt is NOT a real backup and proves neither full writer coverage nor actual restoration.
- Diagnostic source SHA256 `f8786f406f25d95086920ba7fd033a27fedbef7eefc054d203a00acfd6d37f80` from the original tested PR development head; after merge verify exact merged source again.

## Gates before any production maintenance

1. Enumerate root and relevant user crontabs, standalone runners, timers, transient processes, cgroups and all transitive Sonar/state writers. Preserve exact unit active/enabled state, fragment SHA, environment provenance without leaking credentials, and job provenance. A read-only timer manifest alone is insufficient.
2. Operator-approved maintenance window: coordinate just the **confirmed** producing timers, wait for ongoing oneshot services AND children to drain naturally, verify no active writer PID/cgroup or Sonar file FD, and attest no modification across a bounded quiescence period. Never kill a child in the middle of atomic temp/rename.
3. Produce consistent verified snapshot of all active state, event ledger, Telegram dedup and generation roots. Verify backup filesystem free space, exact file bytes and content hashes. Rehearse full restore from an independent copy BEFORE moving any orphan.
4. Only a separately reviewed SHA-pinned root-private quarantine tool may move individually verified stale files to same-filesystem protected quarantine, with per-file source inode/dev/mtime/size/hash and reversible receipt. No blanket age-only deletion.
5. Restore each timer to its **original** state, verify natural scheduler cycles, forward state/ledger integrity and no new orphan growth. Roll back quarantine and preserve forensic receipts if acceptance fails.

## Boundaries and QA

Changed only a new ops diagnostic, tests, CHANGELOG and this handoff. No trading strategy/entry/paper/live/BE or service runtime change. No paid GitHub Actions.
QA: unit fragment SHA, metadata stability, unknown timer and drop-in detection, ownership/perms, synthetic prior inactive preservation, stage fault injection, root/CLI rejection, NO-GO invariants; run local scoped regressions and canonical governance from exact Git SHA.

**PRODUCTION_FREEZE=NO; REAL_WRITER_DRAIN=NO; SNAPSHOT_ATOMIC=NO; RESTORE_REHEARSAL_REAL=NO; QUARANTINE=NO; S8_CUTOVER=NO_GO.**

## Exact Git postmerge verification — 2026-10-11

- PR [#1100](https://github.com/Shingiwoo/bottrade-spot/pull/1100) merged at source commit `3f617f9c4e315c523060b11be301e9f39a790953`, tree `f9aa4a289e8c6a8bc20ff6599621c8cb4146fec2`, 2761 tracked blobs. Verified pre-change base main `77bf8b0ea131a9cfe28ecdea40dcdc63fd0e79e8`.
- Exact PR head QA: **539 tests passed, 1 deselected**. The only deselected test is the existing `test_spot_v4_bs_fresh_rotation_refresh_v1.py::test_internal_scanner_blob_is_pinned`, proven to fail at the unchanged pre-P0.4 base. This test is NOT claimed passed or fixed by P0.5.
- Exact merged SHA: **81/81** scoped P0.1/P0.2/P0.3/P0.4/P0.5 plus Sonar tests PASS. Canonical governance with actual PR body PASS; documentation sync PASS; `git diff --check` PASS; zero-paid-GitHub-Actions guard PASS. No hosted workflows invoked.
- Read-only VPS source-head receipt: `/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/s8_p05_readonly_freeze_readiness_20261011.json`, SHA256 `98d0e1ddc56e011a7cd3e26894c59873331f932d10392921d68bb0abf7f7b27e`. Six unit fragments matched pinned hashes; 9 expected active timers accounted for, metadata stable, synthetic in-memory prior-timer restoration PASS. One sampled Unified BS service was activating; **not a quiescent writer state**.
- The installed root-owned trusted release `044de338988050e0f7628f5c7be5e564e1ae98b1` and legacy services/timers remain unchanged. This Git merge and its test receipt are **not** a production backup, real timer stop/drain, real rollback or S8 PAPER cutover.

FINAL_STATUS=P05_SOURCE_MERGED__GOVERNANCE_PASS__QA_539_PASS_1_BASELINE_DESELECTED__EXACT_MERGE_81_PASS__RUNTIME_UNCHANGED__PRODUCTION_FREEZE_NO__QUARANTINE_NO__S8_NO_GO
