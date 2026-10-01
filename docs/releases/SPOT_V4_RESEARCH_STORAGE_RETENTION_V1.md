# Spot V4 — Research Storage Retention V1

Date: 2026-10-02

Status: **IMPLEMENTED / PREDEPLOY**

## Objective

Prevent normal BS research growth from repeatedly pushing A2 below its unchanged
120 GiB disk guard, without deleting canonical state or losing research history.

This extends the existing hourly `spot-v4-storage-housekeeping.timer`; it does
not add a scheduler.

## Policy

### FAST strength admission audit log

Source:

```text
research/spot_v4_signal_dev_paper_v1/events/fast_strength_first.jsonl
```

Runtime code search confirms this path is append-only in the active application;
no runtime consumer reads it as an input.

When the active file reaches 512 MiB:

1. acquire the existing Signal Dev `.runner.lock`;
2. atomically rename the current JSONL;
3. immediately recreate an empty file with the same ownership/mode;
4. release the Signal Dev lock;
5. gzip the rotated evidence at compression level 1;
6. record source/archive SHA256, source bytes and line count in a manifest;
7. delete the uncompressed staged copy only after the compressed archive exists.

Archive root:

```text
/mnt/spot/backup/evidence/spot_v4_research_retention_v1/
fast_strength_first/
```

No automatic expiry of compressed evidence is introduced in V1.

### Explicit stale scheduler logs

These four historical scheduler logs have not changed since 22 September and
have no current cron/systemd/process ownership:

```text
spot_v4_p3_p4_shadow_intake_v1/scheduler.log
spot_v4_causal_provenance_gate_v1/scheduler.log
spot_v4_final_qualification_v1/scheduler.log
spot_v4_swing_timing_adapter_v1/scheduler.log
```

A listed log is archived only when all conditions hold:

```text
size >= 64 MiB
age  >= 7 days
not open by any process
```

The compressed original is retained with checksum manifest and the original path
is recreated empty with its prior ownership/mode.

## Production dry-run — 2026-10-01 UTC

```text
free_bytes = 128431263744

fast_strength_first.jsonl
  bytes  = 1480665648
  action = DRY_RUN_ROTATE_REQUIRED

p3_p4_shadow_intake scheduler.log
  bytes  = 338310957
  action = DRY_RUN_ARCHIVE_REQUIRED

causal_provenance_gate scheduler.log
  bytes  = 189540262
  action = DRY_RUN_ARCHIVE_REQUIRED

final_qualification scheduler.log
  bytes  = 112034872
  action = DRY_RUN_ARCHIVE_REQUIRED

swing_timing_adapter scheduler.log
  bytes  = 108392842
  action = DRY_RUN_ARCHIVE_REQUIRED
```

The FAST audit JSONL sample compressed to about 6.4% of source size with gzip
level 1, so rotation preserves full row-level evidence while materially reducing
disk consumption.

## Safety

```text
DECISION_AUTHORITY     = NONE
STRATEGY_CHANGE        = NO
ADMISSION_CHANGE       = NO
READY_CHANGE           = NO
PAPER_CHANGE           = NO
TELEGRAM_CHANGE        = NO
BE_CHANGE              = NO
LIVE_ORDER_CHANGE      = NO
NEW_SCHEDULER          = NO
A2_DISK_GUARD_CHANGE   = NO
CANONICAL_STATE_DELETE = NO
EVIDENCE_LOSS_POLICY   = NO
```

Retired P0 research roots, v3.3.35 protected evidence, active Signal Dev state,
A2, paper state, and current evidence registry producers are not deletion
targets in V1.

## Validation

```text
py_compile                         PASS
wrapper bash -n                    PASS
retention unit/direct tests        5/5 PASS
git diff --check                   PASS
production dry-run                 PASS
```

## Binance documentation check

The official Binance Spot API changelog was checked before implementation. Its
current page reports Last Updated 2026-07-27. This retention repair does not
change any Binance API endpoint, market-data request, weight, signing behavior,
or order semantics.

## Deployment plan

1. merge exact Git SHA;
2. deploy only `scripts/spot_v4_research_storage_retention_v1.py` to the
   frozen runtime;
3. root-install the reviewed V2 housekeeping wrapper at
   `/usr/local/sbin/spot-v4-storage-housekeeping`;
4. run one controlled housekeeping execution;
5. verify archives/manifests, reclaimed bytes, A2 FRESH, Signal Dev healthy;
6. verify the following hourly natural housekeeping cycle;
7. document production closeout.

Rollback restores the prior root housekeeping wrapper. Compressed archives are
evidence and are not removed during rollback.


## Scheduler recurrence repair — 2026-10-02

During first production cutover, retention/archive execution succeeded, but the
existing timer entered:

```text
ActiveState = active
SubState    = elapsed
NextElapse  = infinity
```

The legacy timer used `OnBootSec=10min` plus `OnUnitActiveSec=1h`. After
restoring the previously disabled timer, that combination did not establish a
future monotonic trigger on this host.

The existing scheduler owner is retained and its timer contract is corrected to:

```ini
[Timer]
OnActiveSec=10min
OnUnitInactiveSec=1h
AccuracySec=1min
Persistent=true
Unit=spot-v4-storage-housekeeping.service
```

This is not a new scheduler. It guarantees a first trigger after activation and
then schedules the next run one hour after the housekeeping service becomes
inactive.

The first cutover already archived the eligible evidence and logs successfully;
the acceptance failure was caused only by A2 freshness exceeding its threshold
before the manual recovery refresh.


A2 was recovered immediately after the failed freshness assertion using the
existing F3 incremental refresher and unchanged 120 GiB guard:

```text
previous rows       = 1178
current rows        = 1225
new anchors         = 47
identity drift      = 0
status              = PASS
finished_at         = 2026-10-01T22:19:01.427362Z
dataset_sha256      = d46adcbd373974ce982bd6c7649691dbb1cf44d15c1d641ba07ff570340240ea
```

Post-recovery registry returned to `14 FRESH / 0 STALE / 0 BROKEN`.
