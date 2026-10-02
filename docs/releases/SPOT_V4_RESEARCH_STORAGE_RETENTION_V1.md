# Spot V4 — Research Storage Retention V1

Date: 2026-10-02

Status: **PRODUCTION ACTIVE / NATURAL HOUSEKEEPING ACCEPTANCE PASS**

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


## Production closeout — 2026-10-02

Implementation and scheduler repair provenance:

```text
Retention implementation PR  = #584
Retention implementation SHA = cdab0779c1ea9aa890f711c79e3521192bce8c4a

Timer recurrence PR          = #587
Timer recurrence SHA         = 09cef8d298f42091d06717b50a6141f4091d4f36
```

Runtime parity at closeout:

```text
retention script SHA256 = 06dc171445b27669d07a46ca52a540d3ae0c3d4d40edc0afb5cbb91cdb101757
housekeeping wrapper     = 7b71ae0e3cdde599ed0e01271bd9851ac7b5b56989955487e69e25063c7fd098
housekeeping timer       = 29bf1018cf1198e2de99f9c2af846c1b85568ed49a1eb9d0f6278a41c2ecf072
```

The first controlled retention run archived five evidence/log sources:

```text
source bytes total      = 2,351,611,525
compressed bytes total  =   219,054,298
compression savings     = 2,132,557,227
preserved source lines  = 1,813,044
archive count           = 5
manifest count          = 5
archive integrity       = 5/5 PASS
```

Integrity verification decompressed every archive and matched each manifest's:

```text
source SHA256
archive SHA256
source byte count
line count
```

The filesystem free-space measurement increased from
`126,539,771,904` bytes before the first controlled housekeeping run to about
`241,241,026,560` bytes at final acceptance (~224.67 GiB free). Only
`2,132,557,227` bytes are independently attributable to the new compression
policy. The larger whole-housekeeping delta also includes the pre-existing
discovery retention step and concurrent filesystem activity; it is not
misattributed to compression.

The active FAST audit stream resumed normally after rotation. At final
acceptance it was ~69 MB, below the 512 MiB rotate threshold.

### A2 recovery

The first retention acceptance assertion saw A2 as STALE because its prior
sample exceeded the Evidence Registry freshness window. The retention archives
were valid; this was not evidence corruption.

A2 was refreshed with the existing F3 incremental refresher and unchanged
120 GiB guard:

```text
1178 -> 1225 rows
new anchors     = 47
identity drift  = 0
status          = PASS
dataset SHA256  = d46adcbd373974ce982bd6c7649691dbb1cf44d15c1d641ba07ff570340240ea
```

A later natural A2 refresh advanced the live registry to 1236 rows while
remaining FRESH.

### Natural timer acceptance

The repaired existing timer fired naturally without any manual service start:

```text
natural trigger       = 2026-10-02 02:04:02 CEST
housekeeping service  = success
ExecMainStatus        = 0

timer active          = active
timer substate        = waiting
next trigger          = 2026-10-02 03:04:02 CEST

discovery run count   = 24
gzip archives         = 5
manifests             = 5
FAST active bytes     = 68,999,764
```

Post-natural-cycle evidence health:

```text
Evidence Registry = 14 FRESH / 0 STALE / 0 BROKEN
A2                = FRESH
A2 rows           = 1236
free disk         ~= 224.67 GiB
```

This proves recurrence, not merely timer activation. The same existing
`spot-v4-storage-housekeeping.timer` remains the owner; no second scheduler
was added.

Runtime evidence:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_RESEARCH_STORAGE_RETENTION-cdab0779-20261001T185307Z/
  root-cutover.receipt.txt
  recovery.receipt.txt

/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_STORAGE_HOUSEKEEPING_TIMER_RECURRENCE-09cef8d2-20261001T222148Z/
  root-timer-cutover.receipt.txt
  natural-timer-acceptance.txt
  rollback.sh
```

Final production status:

```text
PASS_RESEARCH_STORAGE_RETENTION_V1
PASS_STORAGE_HOUSEKEEPING_TIMER_RECURRENCE_CUTOVER
NATURAL_HOUSEKEEPING_ACCEPTANCE=PASS
```

Safety remains unchanged:

```text
DECISION_AUTHORITY   = NONE
STRATEGY_CHANGE      = NO
ADMISSION_CHANGE     = NO
READY_CHANGE         = NO
PAPER_CHANGE         = NO
TELEGRAM_CHANGE      = NO
BE_CHANGE            = NO
LIVE_ORDER_CHANGE    = NO
NEW_SCHEDULER        = NO
A2_DISK_GUARD_CHANGE = NO
```
