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
