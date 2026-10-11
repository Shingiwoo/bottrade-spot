# S8 P0.12B — Scoped PAPER continuity checkpoint and isolated restore

Date: 2026-10-11, repository Shingiwoo/bottrade-spot. Component owner: existing S8 PAPER migration/rollback operations. This is an operator-only MAINTENANCE transaction, not a S8 activation or Binance LIVE trading change.

## Purpose and exact limits

Follow P0.12A real 3-timer natural drain/resume PASS and operator root read-only writer census. Produce an actual *scoped* recovery checkpoint and test reconstruction into a distinct root-owned path while restoring the original timer states regardless of success/failure. The 46 observed research-root names are candidate identifiers, not an obligation to back up all 46; the user explicitly requested progress rather than repeated generic storage audits.

Git source: scripts/ops/spot_v4_s8_p012b_scoped_paper_checkpoint_restore_root_v1.py. Tests: tests/ops/test_spot_v4_s8_p012b_scoped_checkpoint_restore_v1.py.

## Exact data allowlist

18 specific existing legacy research roots: Signal Dev PAPER (all nested signals/triggers/trigger evaluations/event journals/statuses/Telegram routes+dedup), separate multi-strategy PAPER, Canonical BS READY plan, Unified Opportunity, Unified Attention Sonar, Sonar Entry Decision, Sonar Fast Qualification, Unified Generation Requalification, Sonar Generation Entry Timing, local Micro Sonar, Fast Strength Ingress, Unified Market Context, Final Qualification, Final Entry Policy, Final Target/Exit Plan, Weekly Macro Context, Pure BS refresh, Fresh Rotation refresh.

Plus protected UID980 Micro state pair at /opt/bottrade-spot/state/spot_v4_micro_sonar_observer_v1/{latest.json,state.json}, plus root-owned legacy migration Telegram files under /home/market-intelligence-research/fresh_rotation_signal_dev_runtime/telegram. Original state is never rewritten. The protected pair is snapshotted only after the Signal Dev PAPER producer drains. Active/old Sonar .tmp files are preserved untouched in source, but files ending .tmp or with .tmp. in their basename under *only* Unified Attention Sonar are excluded from checkpoint (the earlier live metadata showed 206 historical temp files ~10.7GB). All other selected files are retained, including logs/events; active lock files are copied as forensic bytes into an isolated restore tree, **not reinstalled as active locks**.

File/directory symlink, hardlink, unexpected type, source SHA drift, missing protected pair, insufficient space, missing independent failsafe, active services, actual writable file descriptors into selected paths, unreadable /proc and file modification during copy all fail closed. Root audit, not unprivileged script execution, is mandatory.

## Maintenance transaction

1. Precheck root execution (no arguments), root 0700 vault, exact legacy source SHA256, all three PAPER core timers active AND enabled, full allowlist accessible, capacity for snapshot + restore and 1GiB reserve.
2. Arm separate systemd-run 9-minute idempotent timer that starts *exactly* the three known core timers even if SSH/root Python crashes. A 450-second Python alarm and try/finally timer restoration provide independent bounds.
3. Stop only spot-v4-unified-bs-v1.timer, spot-v4-canonical-signal-dev-paper-v1.timer and spot-v4-storage-housekeeping.timer. Do not force-kill services, do not stop Web/FPI or independent A2. Wait up to 120 seconds for service natural idle.
4. Scan all /proc for writable open descriptors under exact backup roots. Abort if any writer or inaccessible process can compromise scope. Re-enumerate archive file paths to rule out structural races.
5. Copy files (root-only 0600, O_NOFOLLOW, O_EXCL) into /root/.spot-s8-p012b/<UTC>/snapshot and compute SHA256 with source inode/mtime/ctime rechecks. Hash-check checkpoint bytes.
6. Rescan writable descriptors, then restore *from the snapshot* into /root/.spot-s8-p012b/<UTC>/restore_test with another exact hash/length verification, storing a protected manifest.json.
7. In ALL cases restore three original timers; inspect them as active. An independent systemd-run resume timer remains as a redundant safety control. Results are printed without Telegram IDs, trade payloads or credentials.

Scope limitations: this is on the SAME filesystem unless infrastructure changes; it proves byte-for-byte isolated restoration but **does not** prove resilience to VPS disk loss. More importantly the P0.12A root cron scan had 20 configured entries and unresolved wrapper indirection; selected-domain writer ownership is not 100% closed. Therefore even if checkpoint and restore return PASS, the script explicitly sets full_writer_graph_closed=false and s8_paper_cutover_authorized=false. Treat it as a real continuity checkpoint, not unconditional S8 cutover authorization.

Never upload protected manifest.json, Signal Dev Telegram files, or the private dataset to GitHub. No web UI restart, BE activation, Binance account order, .tmp cleanup, or source deployment.

## Root execution / evidence

Operator executes only an exact SHA256-matched copy sourced from reviewed Git into /root/.spot-s8-p012b (0700). Source may be fetched using git -c safe.directory=<specific checkout> to avoid root dubious-ownership false block; never globally whitelist /mnt/spot.

The script is intentionally the privileged step, and SentinelX sudo:true was denied by host policy. A Git source/fixture test PASS is NOT evidence that an actual protected backup was taken. Report result JSON, source and report SHA256, exact count and bytes, original_timers_restored, isolated_restore_passed, and checkpoint_root privately; never publish raw manifest.

At PR authoring time, 10/10 isolated fixture tests PASS using stdlib unittest, no GitHub-hosted CI. The operator step is **PENDING** until executed in a root terminal. The production services and data were untouched in this source-only commit.

FINAL_STATUS=P012B_ROOT_TRANSACTION_SOURCE_ONLY__ISOLATED_FIXTURE_10_PASS__OPERATOR_EXECUTION_REQUIRED__REAL_BACKUP_PENDING__REAL_RESTORE_PENDING__S8_PAPER_NO_GO
