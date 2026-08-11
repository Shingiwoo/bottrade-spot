# SPOT storage layout V1

Status: operational policy for the Spot screener VPS.

## Goal

Keep `/home` limited to active Spot runtime/workspace paths and move all future
Spot staging/extraction and retained backup/evidence under `/mnt/spot`.

Canonical layout:

```text
/home/
  coin_screener_v3_3_35_package/   ACTIVE runtime; do not move while acceptance/P4 are active
  bottrade-spot-sync/              ACTIVE Git workspace; used by P4 cron

/mnt/spot/
  ext/                             TEMPORARY; safe to delete after a task is complete
    extract/
    packages/
    replay/
    tmp/
  backup/                          RETAINED Spot backup/evidence
    acceptance/
    evidence/
    release/
    config/
    legacy/
```

## `/home` policy

For the current v3.3.35/V4 research cycle, the only intended top-level Spot
paths in `/home` are:

```text
/home/coin_screener_v3_3_35_package
/home/bottrade-spot-sync
```

Do not create package extraction directories, ad-hoc research copies, ZIPs,
installer staging directories, or one-off backup directories in `/home`.

The active runtime stays in `/home/coin_screener_v3_3_35_package` until a
separate controlled cutover changes all absolute references. Current systemd
services and the 168h shadow acceptance use that path. The P4 collector uses
`/home/bottrade-spot-sync` as its code source.

## `/mnt/spot/ext`

`ext` is disposable scratch space. Use it for:

- extracting ZIP/tar packages;
- temporary deploy verification trees;
- one-off replay exports;
- temporary copied reports used during an audit;
- generated archives before they are either deleted or promoted to `backup`.

Anything under `/mnt/spot/ext` must be assumed deletable. No canonical evidence,
cutover state, production secret, or only copy of a report may live there.

Suggested task naming:

```text
/mnt/spot/ext/YYYYMMDDTHHMMSSZ_<purpose>/
```

Delete the task directory after completion.

## `/mnt/spot/backup`

`backup` is for Spot data that is intentionally retained outside `/home`.
Recommended categories:

```text
acceptance/   final acceptance summaries, manifests, terminal evidence

evidence/     forensic reports, frozen audit bundles, comparison reports

release/      final release manifests/checksums or release-only rollback material

config/       explicit service/config backups before a controlled change

legacy/       one-off legacy files removed from `/home` but not yet safe to discard
```

Do not copy the complete `.venv`, Git checkout, package caches, `__pycache__`, or
all transient `shadow_acceptance_v3335/run_*` directories into backup by
default. Code is already versioned in Git, environments are reproducible, and
blindly duplicating scan runs only moves disk growth elsewhere.

A retained backup directory should be timestamped:

```text
/mnt/spot/backup/<category>/YYYYMMDDTHHMMSSZ_<purpose>/
```

Where practical, include a small `MANIFEST.txt` containing source path, Git SHA,
UTC timestamp, reason for retention, and checksums for copied files.

## Important distinction: organization vs disk backup

Before assuming `/mnt` frees root-disk capacity, verify the filesystem:

```bash
findmnt -T /home
findmnt -T /mnt
findmnt -T /mnt/spot

df -hT / /home /mnt /mnt/spot
```

If `/home` and `/mnt` resolve to the same block device/filesystem, moving data
from `/home` to `/mnt` improves directory hygiene but does **not** free space on
`/`. In that case `/mnt/spot/backup` is also not protection against failure of
that device; it is only a local retained-copy area.

Validated on VPS 2026-08-11:

```text
ROOT_SOURCE=/dev/sda1
HOME_SOURCE=/dev/sda1
MNT_SOURCE=/dev/sda1
FSTYPE=ext4
HOME_AND_MNT_SAME_FILESYSTEM=TRUE
```

Therefore `/mnt/spot` is currently an organizational namespace, not a separate
capacity or disaster-recovery volume. A true durable backup must eventually be
copied to a separate block device or external/off-host storage.

## Current v3.3.35 acceptance/P4 protection

While the current acceptance and P4 collector are active, do not move, rename,
or prune these paths:

```text
/home/coin_screener_v3_3_35_package/shadow_acceptance_v3335
/home/coin_screener_v3_3_35_package/research/spot_v4_forward_shadow_p4_v2
/home/bottrade-spot-sync
```

The P4 state contains immutable cutover/frozen/settlement evidence. The shadow
acceptance directory is also the canonical READY source consumed by sidecars.
Retention cleanup for those directories must be a separate post-acceptance
change, not part of general `/home` housekeeping.

## Legacy file policy

A Spot-related file found in `/home` that is not represented in Git and whose
future value is uncertain should be moved to:

```text
/mnt/spot/backup/legacy/<timestamp>_<purpose>/
```

before being removed permanently. Example from the 2026-08-11 cleanup:
`/home/audit_ready_bottleneck_v1.py` and its checksum were not found in the Spot
Git repository, so the conservative action is to retain them once under
`backup/legacy` rather than leave them at `/home` root.

Validated legacy backup:

```text
/mnt/spot/backup/legacy/20260811T010523Z_ready_bottleneck_home_cleanup/
```

The backup contains the source script, its original checksum, `MANIFEST.txt`,
and `MANIFEST.sha256` before the original `/home` files were removed.

## Orphan v3.3.34 systemd metadata

After v3.3.34 is confirmed inactive/disabled and its runtime is deleted, remove
its obsolete unit/drop-in metadata as well:

```bash
rm -f /etc/systemd/system/coin-screener-shadow3334.service
rm -rf /etc/systemd/system/coin-screener-shadow3334.service.d
systemctl daemon-reload
systemctl reset-failed
```

Then verify no v3.3.34 reference remains:

```bash
grep -Rni '/home/coin_screener_v3_3_34_package' \
  /etc/systemd/system /etc/cron.d /etc/crontab 2>/dev/null || true
```

The 2026-08-11 VPS cleanup confirmed the v3.3.34 service was already
`inactive` and `disabled` before this metadata was retired.

## Validation evidence 2026-08-11

Storage-policy implementation was validated from Git SHA:

```text
b625b5b571ec937d9aca2502dc280c31f295e3b3
```

Observed regression results:

```text
storage policy tests = 4 passed
full repository      = 603 passed
```

Observed Spot home hygiene after cleanup:

```text
SPOT_LIKE_TOP_LEVEL_COUNT=2
VIOLATION_COUNT=0
HOME_HYGIENE_STATUS=PASS
```

The only Spot-like top-level paths remaining in `/home` were:

```text
bottrade-spot-sync
coin_screener_v3_3_35_package
```

Disk utilization improved from approximately:

```text
169G used / 25G free / 88%
```

to approximately:

```text
130G used / 64G free / 68%
```

after retiring obsolete Spot runtimes/staging artifacts. The remaining active
runtime was approximately 54G and must not be pruned until the active acceptance
and P4 evidence dependencies are handled separately.

## Verification

Repository helpers:

```bash
bash scripts/setup_spot_storage_layout_v1.sh
bash scripts/check_spot_home_hygiene_v1.sh
```

The hygiene checker fails when Spot-like top-level paths remain in `/home`
outside the current allowlist.

## Future release rule

For future Spot work:

```text
Git source/worktree               -> /home/bottrade-spot-sync
active runtime                    -> /home/<single-active-runtime>
temporary extraction/replay       -> /mnt/spot/ext
retained evidence/backup          -> /mnt/spot/backup
```

Do not reintroduce version-by-version runtime copies under `/home` after a
release has been retired.
