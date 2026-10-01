# Spot V4 — Sonar Atomic Temp Hygiene V1

Date: 2026-10-01

Status: **PREDEPLOY / STORAGE-HYGIENE REPAIR**

## Scope

Repair recurring orphan atomic temp files produced by the research-only Sonar
forward writers:

```text
scripts/spot_v4_sonar_forward_validation_v1.py
scripts/spot_v4_sonar_clean_forward_cohort_v2.py
```

The parent Signal Dev runner remains the existing scheduler owner. No new timer
or service is introduced.

## Root cause

Both writers persist large JSON state through PID-named atomic temp files:

```text
.<target>.<pid>.tmp
os.replace(temp, target)
```

The Signal Dev sidecar runner had a fixed five-second subprocess timeout.

At diagnosis, canonical state size had grown to roughly:

```text
Sonar Forward Validation:
  state.json  ~96 MiB
  latest.json ~96 MiB

Sonar Clean Forward Cohort:
  state.json  ~85 MiB
  latest.json ~90 MiB
```

All observed orphan temp names carried dead PIDs. This is consistent with the
parent terminating a child during a large atomic write.

## Repair

### 1. Compact atomic JSON

Large state/latest files now use compact JSON serialization rather than
indentation + sorted pretty-printing.

Semantic JSON content is unchanged.

Read-only benchmark against current production-size state:

```text
Forward Validation:
  previous source size  ~95.41 MiB
  compact size          ~67.7 MiB
  patched full run      ~4.60 s

Clean Forward Cohort:
  previous source size  ~84.71 MiB
  compact size          ~58.9 MiB
  patched full run      ~4.90 s
```

### 2. Dead-PID stale-temp cleanup

Before writing an exact target, the writer scans only:

```text
.<same-target>.<numeric-pid>.tmp
```

A temp file is deleted only when:

```text
age >= 30 seconds
PID != current writer PID
PID is not running
```

Unknown/non-numeric temp names and live-PID temps are preserved.

### 3. Finally cleanup

Normal Python exceptions remove the current temp in `finally`. SIGKILL cannot
run `finally`, therefore the next invocation's dead-PID cleanup is still
required.

### 4. Bounded sidecar budget

Only the two large-state sidecars move from five to eight seconds:

```text
SONAR_LARGE_STATE_SIDECAR_TIMEOUT_SECONDS = 8
```

The normal patched benchmark remains below five seconds. The additional three
seconds are failure/variance headroom, not a deliberate per-cycle sleep.

## Safety

```text
DECISION_AUTHORITY = NONE
STRATEGY_CHANGE     = NO
ADMISSION_CHANGE    = NO
READY_CHANGE        = NO
PAPER_CHANGE        = NO
TELEGRAM_CHANGE     = NO
BE_CHANGE           = NO
LIVE_ORDER_CHANGE   = NO
NEW_SCHEDULER       = NO
A2_DISK_GUARD       = UNCHANGED_120_GIB
```

## Validation

The VPS does not currently provide pytest in the available project Python
environments, so pytest is not claimed.

Executed with the Spot runtime Python:

```text
py_compile                                      = PASS
new atomic-temp hygiene direct tests            = 3/3 PASS
clean-forward existing zero-arg regression      = 5/5 PASS
entry-decision/forward existing regression      = 15/15 PASS
total executed zero-arg tests                   = 23/23 PASS
fixture-dependent canonical-signal tests        = NOT RUN (pytest unavailable)
git diff --check                                = PASS
```

Functional benchmark using copied production-size state:

```text
Forward writer patched full run = 4.602 s / TMP_LEFT=0
Clean writer patched full run   = 4.901 s / TMP_LEFT=0
```

## Binance scope

Official Binance Spot API changelog was rechecked before this repair. Its current
page is last updated 2026-07-27. This repair changes no Binance endpoint,
market-data semantics, request weight, signing, order, or execution behavior.

## Deployment acceptance

After exact-SHA deployment require:

1. exact runtime blob parity for the three changed scripts;
2. no service/timer restart;
3. next natural Signal Dev cycle remains successful;
4. both Sonar sidecars return PASS rather than timeout FAIL_OPEN;
5. large state/latest remain valid JSON;
6. dead-PID orphan temp files are removed on subsequent writes;
7. no new orphan accumulation across at least two natural cycles;
8. A2 remains FRESH and its 120 GiB disk guard remains unchanged;
9. documentation closeout records runtime evidence.


## Production closeout

Status: **PRODUCTION ACTIVE / NATURAL ACCEPTANCE PASS**

Exact merged/deployed SHA:

```text
PR        = #576
DEPLOY_SHA= c9d6be39dc6bbd411110bf02dea97f6d9a6ec06a
```

Runtime parity:

```text
changed runtime files = 3
hash parity           = 3/3 PASS
runtime py_compile    = PASS
service restart       = NO
timer restart         = NO
new scheduler         = NO
```

Pre-cutover orphan state observed by the natural-cycle monitor:

```text
Forward Validation:
  dead temp count = 2
  dead temp size  = 95.41 MiB

Clean Forward Cohort:
  dead temp count = 15
  dead temp size  = 610.78 MiB
```

First two natural Signal Dev cycles after deployment:

```text
cycle 1 = 2026-10-01T17:22:47.198044Z
cycle 2 = 2026-10-01T17:23:47.374767Z

Signal Dev status             = PASS_WITH_BLOCKED_ROWS
lifecycle_error_count         = 0

Forward Validation dead temp = 0 after cycle 1
Forward Validation dead temp = 0 after cycle 2

Clean Forward dead temp      = 0 after cycle 1
Clean Forward dead temp      = 0 after cycle 2
```

Post-cutover compact state sizes:

```text
Forward Validation state ~= 67.82 MiB
Forward Validation latest ~= 67.48 MiB

Clean Forward state ~= 59.04 MiB
Clean Forward latest ~= 58.60 MiB
```

All four state/latest files parsed as valid JSON after cycle 2.

Evidence health remained:

```text
total            = 14
fresh            = 14
stale            = 0
broken           = 0
ready_for_review = 4

A2 health        = FRESH
A2 sample        = 1178
```

The hourly A2 timer had one `SKIP_DISK_GUARD` at
`2026-10-01T17:17:17Z`, before this cutover, when free bytes were still below
the unchanged 120 GiB guard. After the Sonar repair removed accumulated orphan
temps, free space returned above the guard (~120.355 GiB at acceptance). The
next hourly A2 natural trigger was not accelerated or manually forced as part
of this storage-hygiene cutover.

Deployment evidence:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_SONAR_ATOMIC_TEMP_HYGIENE-c9d6be39-20261001T172043Z/
  deploy.receipt.txt
  natural-cycles.txt
  rollback.sh
  backups/
```

Final status:

```text
PASS_SONAR_ATOMIC_TEMP_HYGIENE_V1_PRODUCTION
```
