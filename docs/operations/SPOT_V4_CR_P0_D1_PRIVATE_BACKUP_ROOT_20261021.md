# Capital Rotation P0 — Root-only backup default closure

Date: 2026-10-21 WIB
Change ID: `SPOT_V4_CR_P0_D1_PRIVATE_BACKUP_DIRECTORY_20261021`

## Audit (real VPS)

The existing guarded D1 operator uses `BACKUP_PREFIX=/var/backups/spot-v4-cr-d1-tranches`. That receipt parent is root-owned but mode **0755**, while `_backup()` correctly requires a root-owned, private directory with no group/world permissions. During the explicitly authorized one-shot BTC recovery Oct 6–9, first attempt failed closed `UNTRUSTED_BACKUP_ROOT` before any downloader/market mutation. A scoped one-off root-only `0700` backup child solved the issue and BTC and ETH Oct 6–9 subsequently passed complete four-day normalized D1 archive/manifest and continuity verification with per-symbol recovery receipts.

Leaving the default path unchanged would cause future **normal-gated** D1 recovery to fail after otherwise passing resource checks, requiring unreviewed per-run path fixes. This PR fixes only the operator's default backup location.

## Repair
- Change `BACKUP_PREFIX` to a **dedicated** private subdirectory `/var/backups/spot-v4-cr-d1-tranches/d1-operator-private-backups-v1` within the existing backup parent.
- On first actual execution, create the private child with requested mode 0700; reject any existing symlink, non-root owner or group/world permissions.
- Do **not** chmod the existing shared 0755 receipts parent, modify backup contents, copy/symlink existing one-shot exceptions, or bypass resource policies.
- Keep original resource gates unchanged (load1 <=1.5, free disk >=120GiB, MemAvailable >=3GiB), exact root-only Git SHA/protected producer, 1–4-day chunks, canonical monthly before-image backup and rollback, independent SHA/metadata verification.
- Do not touch READY, PAPER, BE, Telegram, live orders, original Web 8877, scanner, Binance source data, or any current historical archive. No new collector, scheduler or background job.

## Test
70 focused tests and 3 subtests PASS across original D1 operator, tranche planner, historical reader, DQ1B preflight/capacity and canonical backfill dry-run. New tests cover dedicated default child, permissive 0755 preexisting child rejection without chmod/writes, and existing symlink rejection without following/writes.

## Deploy / verify
Merge under canonical governance + docs sync. Stage exact reviewed source in **new immutable root-only** release and validate Git SHA plus operator import. Independently verify new backup child is not yet created by preview and that active original PAPER and Web 8877 remain unchanged. A dedicated root-only child can only be made when an actual resource-gated recovery is authorized; don't run a D1 writer purely to test directory creation.

Historical BTC/ETH after first recovery ends 2026-10-09; remaining windows Oct 10–13, Oct 14–17, Oct 18–20 still pending. User-authorized temporary waiver for Oct6–9 does not alter global thresholds. Creation of further ad hoc waiver scripts was denied by safety checks; do not attempt alternate paths around that denial. Pending windows remain on standard guarded execution until separate approved safe resolution.
