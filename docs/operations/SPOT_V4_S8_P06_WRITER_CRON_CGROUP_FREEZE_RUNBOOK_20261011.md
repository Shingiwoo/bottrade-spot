# S8 P0.6 — Writer/cron/cgroup owner closure and controlled freeze runbook

Date: 2026-10-11. Status: **SOURCE-ONLY ROOT OWNER AUDIT PREPARED / UNPRIVILEGED PARTIAL EVIDENCE / NO PRODUCTION FREEZE / S8 NO-GO**.
Change ID: `SPOT_V4_S8_P06_WRITER_CRON_CGROUP_OWNER_CLOSURE`.
Existing owner: Unified BS and Unified Attention Sonar, Canonical Signal Dev PAPER, Storage Housekeeping and related existing systemd/cron. No new strategy, component, scheduler, or trading authority.

## Verified provenance

- Starting Git main `abab842c927267749e030a66ceaa40530f434453` (P0.5 postmerge docs). The P0.5 source merge was `3f617f9c4e315c523060b11be301e9f39a790953`. Installed trusted root release `044de338988050e0f7628f5c7be5e564e1ae98b1` is inert and untouched. Active BS/Signal Dev use legacy source and root services.
- P0.5 fixture: six pinned unit SHA matches, 9 active Spot timers and in-memory exact prior-state restoration PASS; NO real freeze or recovery. P0.3b root user receipt identified one vanished FD race; it did NOT attest idle writers. S8 remains NO-GO.
- At **2026-10-11 10:58:59 UTC**, `spot-v4-unified-bs-v1.service` was activating with PID 1737955, `spot-v4-canonical-signal-dev-paper-v1.service` was activating with PID 1739080; both corresponding timers active and `spot-v4-storage-housekeeping.timer` active. The Sonar root contained **205** hidden `.tmp` entries at this observation. Dynamic PID values are observations only, not freeze tokens.

## Confirmed writer/scheduler graph — source-backed scope

```text
spot-v4-unified-bs-v1.timer (root, five-minute OnCalendar)
  -> spot-v4-unified-bs-v1.service (root legacy Python)
     -> spot_v4_strategy_matrix_shadow_v1.py
        -> _run_unified_attention_sonar_sidecar(...)
           -> spot_v4_unified_attention_sonar_v1.py
              -> research/spot_v4_unified_attention_sonar_v1/{state,latest,forward_*,events,pulse_events}

spot-v4-canonical-signal-dev-paper-v1.timer (root, each minute at :45)
  -> spot-v4-canonical-signal-dev-paper-v1.service (root legacy Python)
     -> Canonical Signal Dev PAPER sidecars (transitive Sonar writes NOT fully ruled out)

spot-v4-storage-housekeeping.timer (root, approximately ten-minute interval)
  -> spot-v4-storage-housekeeping.service
     -> /usr/local/sbin/spot-v4-storage-housekeeping
        -> discovery run retention + spot_v4_research_storage_retention_v1.py --execute
        (confirmed mutating housekeeping; DIRECT Sonar temp deletion not demonstrated)
```

**Do not infer these three are the only owners.** Other active timers include A2 incremental refresh, account-performance reconcile/performance, custom signal, FRED daily and taker-flow. Systemd timers may also start nested processes. Root and non-root crontabs and any external orchestrator need independent inspection, including indirect wrapper commands. The existing P0.5 candidate timer scope is a review starting point, not an approved global stop list.

## Source hash and protection evidence

Known unit SHA256 fingerprints remain pinned to six entries in `scripts/ops/spot_v4_s8_p06_root_writer_cron_cgroup_readonly_v1.py`. The housekeeping shell helper hash observed `7b71ae0e3cdde599ed0e01271bd9851ac7b5b56989955487e69e25063c7fd098`. It contains an `rm -rf --one-file-system` branch for older discovery runs and invokes research retention in `--execute` mode. No function from that helper was executed during this session.

`/etc/crontab` and `/etc/cron.d` were screened without relevant direct token matches by UID994, but `/var/spool/cron/crontabs/root` reported **PermissionError**; no claim of complete root or user crontab coverage is possible.

## New root-only NO-GO owner inventory

`scripts/ops/spot_v4_s8_p06_root_writer_cron_cgroup_readonly_v1.py` is a **read-only** diagnostic. It inventories all readable `/etc/crontab`, `/etc/cron.d`, available `/etc/anacrontab`, `/etc/cron.{hourly,daily,weekly,monthly,yearly}` and per-user spool files, reporting file hashes and literal reference counts only (never cron command text); pins unit fragment SHA, source paths and active/substate; inspects process membership via `/proc/<pid>/cgroup` without reading cmdline, environ, file content, credentials or file descriptors. Cgroup matching uses exact path segment boundaries to avoid cross-unit matches. All disappearing processes or inaccessible files are recorded as incomplete. The diagnostic may report `cron_files_accessible_in_scanned_scopes=true`, but it **always** reports `cron_inventory_complete=false` and `service_source_writer_mapping_complete=false`, because cron wrappers, at jobs and third-party orchestrators remain outside proof. This does not resolve indirection inside cron wrappers or third-party orchestrators.

Security: MUST run only after copying Git-exact reviewed bytes to a root-owned mode-0700 private path and checking SHA256 on that copy. **Never execute a script directly from UID994-writable staging using root.** Root is necessary for protected cron spool; no root mutation. Source has no stop/start/reload/freeze/move/delete operation, accepts no arguments, always exits 4 (expected NO-GO); nonroot exits 40.

## Proposed controlled future production maintenance (NOT EXECUTED)

**Gates before any operator approval:**

1. Complete root and user cron inventory, inspect all wrapper/indirect launch paths, confirm every process cgroup owner and full transitive writer coverage. Resolve any cron/proc read gap; validate pinned unit/script hashes and no unexpected dropins.
2. Authorize a maintenance window and maximum disruption duration. Capture root-private baseline with exact enabled/active/substate, timer and service unit hashes, full root/user cron provenance, original timer states and backup availability. Do not stop unrelated timers.
3. Only in a separately approved root-owned transactional controller, temporarily pause the MINIMUM confirmed producing timers, never blanket-disable all nine or run `pkill`. Drain already-active oneshot services and their subprocess cgroups naturally. If a writer is still active, abort before any file movement. A timer stop does not stop an already running service.
4. Verify a bounded no-writer/zero Sonar FD/quiescence interval twice; include all potential scheduled restarts and root/user cron paths. An instantaneous `lsof`/proc zero does not prove ongoing freeze.
5. Verify independent backup storage capacity and an atomic/coordinated manifest of active state + ledger + dedup/generation roots; SHA256 each actual backed-up file, and rehearse restore to a separate protected location before touching orphan files.
6. Only after that, use a DIFFERENT reviewed root-only quarantine controller that validates exact manifest and individually renames approved stale `.tmp` to a protected same-filesystem vault with per-file content SHA256, inode/dev/mtime and reverse receipt. No direct deletion, no ledger/dedup/state mutation, no globbed mass cleanup.
7. On failure, first roll back changes using actual receipts, restore the **original** state of each timer (do not enable historically disabled ones), then verify natural scheduler executions, service health and untouched ledger/state parity. If writer drain, snapshot, FD checks or restore fail, no quarantine and NO-GO.

**This runbook is descriptive; it does not authorize executing a freeze command now.** Avoid a timer stop during a running Unified BS or Signal Dev cycle, avoid shutdown/start of orphaned processes and avoid running mutable UID994 code as root.

## Tests and acceptance

- New isolated fixture tests cover cron token SHA/count with no command disclosure; symlink and oversized cron rejection; incomplete spool; root unit ownership and hash; unreadable PID, cgroup descendant/exact group matching; root/CLI denial; and invariant that owner reports never permit freeze/quarantine/cutover.
- Run actual Python pytest, canonical governance with PR body, and documentation sync locally on Git exact SHA; no paid GitHub Actions.

**P0.6 decision: WRITER_OWNER_COVERAGE=INCOMPLETE, PRODUCTION_FREEZE=NO, REAL_SNAPSHOT=NO, RESTORE=NOT_ATTESTED, QUARANTINE=NO, S8_CUTOVER=NO_GO.**
