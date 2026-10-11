# W42 Offline Recovery Incident — 12 October 2026

## Verified production incident at 06:03 WIB
Root transient W42 timer (00:02) and M2 adapters timer (00:08) both failed
with exit 128. Log: fatal: could not read Username for https://github.com:
No such device or address. The systemd root environment has no
unattended HTTPS credentials. Existing exact Git commits are already on disk.
No modules or active Macro baseline changed before the failures.
Production is still W41 and STALE. Web/Unified BS/Paper remain active;
HTTP /health and /api/v3/live-root returned 200.

## Offline recovery
No new credentials. Use exact local Git commit blobs and content hashes.
This branch adds three root-only scripts:
- deploy/spot_macro_w42/recover_w42_offline.sh
- deploy/spot_macro_w42/rollover_offline_recovery.sh
- deploy/spot_macro_w42_official_actual/cutover_offline_recovery.sh

All have matching staged copies under /mnt/spot/ext/tmp.
Do not use git fetch in a root deployment. Offline Git worktree location:
 /home/sentinelx-bot-worktrees/spot-macro-w42-offline-recovery-20261012

Authorized operator command after Git merge:
 sudo bash /mnt/spot/ext/tmp/spot-macro-w42-offline-recovery-20261012.sh RECOVERY_GIT_SHA

Ordering: W42 frozen M1 + immutable NAR/Fed schedule addendum first,
verify W41 history isolation and W42 receipt. CPI/PPI/retail M2 adapters
only after W42 PASS. The original receipt filenames and formats remain
consistent. Phase 1 rollback restores W41 pointer, modules and addendum
pointer. Phase 2 rollback restores M2 modules but leaves valid W42
baseline active. No code writes to READY/BS/trading or auto-reforecast.

PASS_W42_OFFLINE_RECOVERY means both phases complete.
FAIL_W42_RECOVERY_ROLLOVER means phase 1 failed.
PARTIAL_W42_ACTIVE_ADAPTERS_FAILED means W42 is active but adapters failed.

Existing failed transient timers must NOT be rearmed.
