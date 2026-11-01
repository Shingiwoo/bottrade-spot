# Safe scratch automatic cleanup — 1 November 2026

## Ownership and safety
Git policy docs/SPOT_STORAGE_LAYOUT_V1.md describes /mnt/spot/ext as disposable scratch. This cleaner only targets /mnt/spot/ext/tmp. No BS discovery/producer, READY, PAPER, Telegram, Web, rollback evidence, active Git worktrees, /mnt/spot/backup or immutable artifacts are eligible.

November 1 inspection: S8 discovery 784 runs, earliest October 12; legacy discovery 457 runs, earliest October 15. **Zero discovery runs older than September 1, 2026.** A 60-day discovery retention rule would free ZERO disk space. Root ext4 was 94% used with ~27GiB free. S8 still generates about 8–10GiB/day. The old housekeeping timer is INACTIVE and hardcodes the legacy root with a keep-24 rm -rf; must not be enabled.

Read-only scratch inspection: 592 candidates with no changes for 14 days, 2.38GB allocated, including 38 Git worktrees with .git markers representing ~1.44GB that must NOT be deleted. Other candidate scratch accounted for ~928MB. No open process FD/cwd was observed under /mnt/spot/ext/tmp.

## Strict automatic cleanup
Source scripts/ops/spot_v4_safe_scratch_retention_v1.py is dry-run by default and requires --execute to mutate. It hardcodes the only allowed root /mnt/spot/ext/tmp. 14-day inactivity applies to every descendant as well as the root entry; active, recently changed, Git markers (.git), symlinks, hardlinks, cross-device mounts and unusual special files are excluded. A full /proc cwd/fd scan prevents cleanup of files currently held open. Proc scan permission failure blocks cleanup. At most 500 items or 1GiB allocated bytes per invocation; checks are repeated just before deletion.

Source-controlled deploy/systemd/spot-v4-safe-scratch-retention.service runs once under root with ProtectSystem=strict, ProtectHome=read-only, PrivateNetwork and narrow ReadWritePaths=/mnt/spot/ext/tmp only. A separate daily timer at 03:35 VPS local time does not alter existing S8 or legacy housekeeping timers. Results appear as JSON journald log entries, not push notifications. Removal of disposable scratch is not reversible; the safety gate deliberately excludes any only-copy evidence and all Git worktrees.

## Evidence, acceptance and rollback
Eight fixture tests cover dry-run, fresh/stale separation, Git markers, symlinks, busy FD, hardlinks, recently modified descendants and path restriction. Production preflight must verify no open handles, original/final disk and endpoint health, and ensure active BS/Web PIDs and Git worktree references are preserved. Add actual cleanup measurements only after verified deployment.

Rollback means disabling ONLY the new scratch timer and removing its unit/script after operator review; previously deleted scratch cannot be restored. Do not turn on the old legacy housekeeping service or delete S8 data based solely on age. S8 archive-aware reader, independent backup and retention remain separate unresolved tasks.

## Production deployment and two bounded cleanup passes — PASS

Source PR #1861 merged to main at 7bb1d939f0a67fb2387777ec1d6e8c27c5a5b23b.

The exact reviewed Python script was installed at /usr/local/libexec/spot-v4-safe-scratch-retention-v1.py (root-owned and executable) and the unit/timer deployed to /etc/systemd/system. systemd-analyze verify and eight unit tests PASS. Production dry-run found 500 first-pass scratch entries, estimating 517,201,920 allocated bytes. No Web or BS restart was performed.

**Controlled run 1:** 500 scratch entries, zero failures, 517,201,920 allocated bytes accounted for; df available bytes increased by 517,173,248 (differences from accounting and concurrent activity are expected). No canonical or discovery files were eligible.

**Controlled run 2:** 47 entries, zero failures, 4,640,768 allocated bytes; df available bytes increased by 4,640,768. The following dry-run returned 0 eligible processed and zero estimated bytes, with 102 remaining entries skipped by the safety gates (Git markers, recent changes, or other protections).

Combined removed allocation reported by the tool = 521,842,688 bytes (~497.67 MiB). Root disk status improved from ~94% / 27GiB free to ~93% / 28GiB free in the final rounded df output. Do not attribute the entire one-GiB rounded free-space change to this cleanup.

Timer spot-v4-safe-scratch-retention.timer is ACTIVE and enabled, scheduled next for Monday **2 November 2026 03:43:57 CET (09:43:57 WIB)**, then daily ~03:35 CET plus up to 10 minutes randomized delay. Executed via scoped, strict systemd oneshot; journald preserves structured JSON receipts.

Post-run: public health, live-root and market-movers all HTTP 200; Web and BS PIDs unchanged; legacy spot-v4-storage-housekeeping.timer stays inactive; no Git worktree, S8 source, READY/PAPER/Telegram, BE/LIVE, retained backups, frozen releases, or original order data were modified.

**Important limitation:** This cleaner does not reduce the current S8 ~8–10GiB/day discovery growth, because the requested 60-day cutoff matches zero S8 or legacy runs as of 1 Nov 2026. S8 archiver is still intentionally NO_GO on the only /dev/sda1 device, and independently backed-up archive/restore or additional storage remains urgent.
