# SPOT storage layout V1

Status: **current operational storage policy for the Spot screener VPS**.

## Goal

Keep `/home` limited to active/retained Spot runtimes and the Git workspace, while all temporary staging/extraction and retained backup/evidence live under `/mnt/spot`.

## Current layout after V4 RC1.1 cutover

```text
/home/
  coin_screener_v4_0_0_rc1_1/     ACTIVE frozen V4 runtime
  coin_screener_v4_0_0_rc1/       previous RC1 runtime / rollback history
  coin_screener_v3_3_35_package/   historical acceptance/evidence runtime
  bottrade-spot-sync/              ACTIVE mutable Git workspace

/mnt/spot/
  ext/                             TEMPORARY; deletable after task completion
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

Current active scheduler/runtime ownership belongs to:

```text
/home/coin_screener_v4_0_0_rc1_1
```

The previous RC1 runtime and v3.3.35 runtime are not active decision owners. They remain only while rollback/evidence retention is still intentional.

## `/home` policy

Do not create ad-hoc package extractions, research copies, ZIP staging trees, temporary replay directories, or one-off backups under `/home`.

Allowed Spot top-level categories are:

```text
active frozen runtime
reviewed predecessor runtime retained for rollback/history
historical evidence runtime retained intentionally
single mutable Git workspace
```

The active frozen app is:

```text
/home/coin_screener_v4_0_0_rc1_1/app
```

The mutable Git workspace is:

```text
/home/bottrade-spot-sync
```

Advancing Git HEAD does not modify the active runtime. Future strategy/runtime changes require a reviewed prepare/preflight/cutover path.

## Protected current runtime files

Do not edit or delete active RC1.1 ownership/evidence files manually:

```text
/home/coin_screener_v4_0_0_rc1_1/CUTOVER_AT
/home/coin_screener_v4_0_0_rc1_1/PRESENTATION_CUTOVER_AT
/home/coin_screener_v4_0_0_rc1_1/ACTIVE_OWNER.json
/home/coin_screener_v4_0_0_rc1_1/SOURCE_GIT_SHA
/home/coin_screener_v4_0_0_rc1_1/SOURCE_TREE_SHA
/home/coin_screener_v4_0_0_rc1_1/APP_MANIFEST.sha256
/home/coin_screener_v4_0_0_rc1_1/state/
/home/coin_screener_v4_0_0_rc1_1/paper/
```

The strategy cohort cutover must remain:

```text
2026-08-13T08:08:14Z
```

The presentation-only patch has its separate cutover:

```text
2026-08-13T09:53:46Z
```

Do not reset the strategy cohort clock when working only on presentation or documentation.

## Historical evidence protection

Retained v3.3.35 evidence must not be deleted as incidental housekeeping while it is still used as historical comparison/audit material, including:

```text
/home/coin_screener_v3_3_35_package/shadow_acceptance_v3335
/home/coin_screener_v3_3_35_package/research/spot_v4_forward_shadow_p4_v2
```

Important immutable P4 evidence includes cutover locks, frozen snapshots and settlements. Cleanup of historical evidence must be a separate reviewed retention decision.

The previous V4 RC1 runtime:

```text
/home/coin_screener_v4_0_0_rc1
```

is also retained as rollback/history after the RC1.1 presentation cutover. It must not regain active cron ownership unless an explicit rollback is performed.

## `/mnt/spot/ext`

`/mnt/spot/ext` is disposable scratch space. Use it for:

- package/tar/ZIP extraction;
- temporary deploy verification trees;
- preflight staging;
- one-off replay exports;
- temporary copied reports;
- generated artifacts awaiting deletion or promotion to retained backup.

Canonical temporary paths:

```text
/mnt/spot/ext/extract
/mnt/spot/ext/packages
/mnt/spot/ext/replay
/mnt/spot/ext/tmp
```

Anything under `/mnt/spot/ext` must be assumed deletable. No only-copy cutover evidence, secret, canonical state, or retained report may live there.

For Python/pytest temporary files use:

```bash
TMPDIR=/mnt/spot/ext/tmp
```

Do not use project-owned `/tmp`, `/root`, `/usr`, or arbitrary top-level paths for temporary Spot artifacts.

## `/mnt/spot/backup`

Use retained backup namespaces:

```text
acceptance/   final acceptance summaries/manifests

evidence/     forensic reports, frozen comparisons, audit bundles

release/      release manifests/checksums/rollback packages

config/       crontab/service/config backups before controlled change

legacy/       uncertain legacy files removed from active namespaces
```

A retained backup directory should be timestamped:

```text
/mnt/spot/backup/<category>/YYYYMMDDTHHMMSSZ_<purpose>/
```

Where practical include a `MANIFEST.txt` containing:

- UTC timestamp;
- source path;
- source Git SHA where applicable;
- reason for retention;
- checksum list.

Do not blindly copy complete `.venv`, Git checkout, caches, `__pycache__`, or every transient scan directory into backup.

## Current rollback/config evidence

The RC1.1 presentation cutover recorded its prior crontab under:

```text
/mnt/spot/backup/config/crontab_before_spot_v4_rc1_1_20260813T095259Z.txt
```

Treat reviewed cutover backups as retained configuration evidence until the successor runtime is considered stable and rollback retention is intentionally revised.

## `/mnt` is not currently a separate disaster-recovery disk

Validated VPS topology on 2026-08-11 showed:

```text
ROOT_SOURCE=/dev/sda1
HOME_SOURCE=/dev/sda1
MNT_SOURCE=/dev/sda1
FSTYPE=ext4
HOME_AND_MNT_SAME_FILESYSTEM=TRUE
```

Therefore moving files from `/home` to `/mnt/spot` improves organization but does not protect against failure of `/dev/sda1` and does not itself add physical capacity.

A true durable backup requires separate/off-host storage.

## Legacy file policy

A Spot-related file whose future value is uncertain and which is not represented in Git should be moved once to:

```text
/mnt/spot/backup/legacy/<timestamp>_<purpose>/
```

with manifest/checksum evidence before permanent removal.

## Cleanup rule

Do not combine general disk cleanup with active runtime changes or evidence retention changes.

Before deleting a retained runtime/evidence directory verify:

1. it is not active in cron/systemd;
2. no in-flight process references it;
3. no current report/rollback process consumes it;
4. required evidence is retained elsewhere;
5. the cleanup is documented in `CHANGELOG.md` and this storage policy if the canonical layout changes.

## Future release rule

For future Spot work:

```text
Git source/worktree               -> /home/bottrade-spot-sync
single active frozen runtime      -> /home/<reviewed-active-runtime>
retained immediate predecessor    -> /home/<previous-runtime> only while rollback retention is intentional
temporary extraction/replay       -> /mnt/spot/ext
retained evidence/backup          -> /mnt/spot/backup
```

Do not accumulate abandoned version-by-version active-like copies under `/home`.

## Documentation rule

Any material storage/path/runtime-topology change must update this file, `README.md`, `RELEASE_MANIFEST.md`, and `CHANGELOG.md` in the same branch/PR before deployment or cleanup.

See [`DOCUMENTATION_SYNC_POLICY.md`](DOCUMENTATION_SYNC_POLICY.md).


## Research evidence retention V1 — 2026-10-02

The hourly `spot-v4-storage-housekeeping.timer` also owns bounded BS research
storage retention. It does **not** change research/trading decisions.

Current rules:

```text
fast_strength_first.jsonl
  rotate at >= 512 MiB
  acquire Signal Dev runner lock for atomic rename/recreate
  preserve full rotated JSONL as gzip + SHA256 manifest
  compressed archive expiry: NONE in V1

explicit stale scheduler logs
  archive only if >= 64 MiB
  and >= 7 days old
  and not open by any process
  preserve gzip + SHA256 manifest
```

Archives live under:

```text
/mnt/spot/backup/evidence/spot_v4_research_retention_v1/
```

Because `/mnt/spot` is on the same filesystem, space is reclaimed by
compression, not by the path move itself.

V1 does not delete canonical state, active evidence datasets, A2 data, Paper
state, protected v3.3.35 evidence, or compressed archives. Future archive expiry
requires a separate reviewed retention decision.


## Unified S8 discovery retention — 1 November 2026

The existing spot-v4-storage-housekeeping.timer is the single storage scheduler. Canonical S8 discovery path is /var/lib/bottrade-spot-s8/bs/discovery; the retired legacy discovery root is removed. S8 runs remain raw for >=24h. Older historical runs are archived losslessly using gzip level1 tar under /mnt/spot/backup/evidence/spot_v4_research_retention_v1/s8_discovery_runs/ with per-file SHA256 and full streamed restore verification before raw source removal. Catch-up is bounded to max 96 runs/16GiB source per housekeeping invocation. Verified archives normally expire at >=60d. While root free space is below the 50% operating target, verified archives whose original run timestamp is >=7d may expire oldest-first after manifest/archive SHA validation; <7d archives are protected. Target shortfall is emitted in housekeeping receipts and never bypasses integrity checks.

Temporary parallel scratch/S8-derived-CSV timers are superseded by calls from this existing housekeeping owner. No new scheduler is part of the canonical layout.
