# Spot V4 — PR-I Legacy Research Scheduler Cleanup

Status: **COMPLETE / SCHEDULER RETIREMENT PASS**
Date: **2026-10-03**

## Objective

Retire superseded user-cron research workloads after PR-E/F/G/H adjudication,
while preserving the current Unified BS research path.

Backlog target:

```text
KEEP only workloads with unique evidence value
RETIRE duplicate/superseded workloads
```

Canonical owner remains Unified BS. Paper owner remains Canonical Signal Dev.

## PR-E disposition

```text
SGT3 = RETIRE
R1   = RETIRE
R2   = MERGE_INTO_UNIFIED_BS
R3   = MERGE_INTO_UNIFIED_BS
R4   = MERGE_INTO_UNIFIED_BS
R4.1 = RETIRE
R5   = RETIRE
```

For R2/R3/R4, the standalone scheduler retires while proven semantics remain
subsumed by the current Unified BS / Final Qualification / Strategy Forward
Validation path.

## Current scheduler pre-state

SentinelX user:

```text
user = sentinelx
uid  = 994
```

The current user crontab contains exactly seven entries, all of which are the
approved PR-I retirement set:

```text
SGT3   every 5m
R1     every 5m
R2     every 5m
R3     every 5m
R4     every 5m
R4.1   every 15m
R5     every 15m offset
```

No target process was running at the pre-cutover process check.

Root/Futures schedulers are outside this scope and must not be touched.

## Replacement-path health before retirement

Current active replacement evidence is healthy:

```text
Strategy Forward Validation
  registered = 1,533
  decisive   = 479
  integrity errors = 0
  automatic promotion = false

P4 FAST_PULLBACK
  source mode = STRATEGY_FORWARD_VALIDATION_EXACT_GENERATION
  independent rows = 168
  legacy R5 dependency = false
  integrity failures = 0
  new scheduler = false

Sonar S3
  schema = 1.1.0
  genuine challengers = 4
  exact Phase4 joins = 32/32
  identity collisions = 0
  gate = PASS_GENUINE_CHALLENGER

Sonar S4
  schema = 1.0.0
  tracked generations = 19
  entryable forward = 8
  identity failures = 0
  activation = ACTIVE
```

The current Unified BS timer remains the cadence owner for the retained
research-sidecar path.

## Cutover plan

1. Save exact current `sentinelx` crontab into a timestamped receipt directory.
2. Remove only the seven approved Spot V4 legacy research lines.
3. Install the filtered crontab atomically through `crontab <file>`.
4. Verify target line count becomes zero.
5. Verify no non-target line was removed.
6. Verify Unified BS timer remains enabled/active.
7. Do not delete historical research directories or scripts in PR-I.
8. Preserve the backup for rollback.

If any verification fails, reinstall the saved crontab.

## Safety boundary

```text
runtime source mutation = NO
research history deletion = NO
Canonical READY mutation = NO
PAPER mutation = NO
Telegram mutation = NO
BE mutation = NO
LIVE order change = NO
futures scheduler mutation = NO
root scheduler mutation = NO
```

## Acceptance

```text
target user-cron entries = 0
non-target crontab parity = PASS
Unified BS timer = active/enabled
replacement research paths = healthy
rollback backup = present

FINAL_STATUS = PASS_PR_I_LEGACY_RESEARCH_SCHEDULER_RETIREMENT
```


## Runtime cutover closeout

Scheduler retirement executed against the `sentinelx` user crontab.

Successful cutover receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
pr_i_scheduler_cleanup_20261003_1328/
deploy.receipt.txt
```

Cutover:

```text
Git disposition SHA       = e1e9af81f29303440edeb629dac30bead2ef274a
crontab user              = sentinelx
uid                       = 994

target entries before     = 7
total entries before      = 7
running target processes  = 0

target entries after      = 0
total entries after       = 0
current crontab           = none

Unified BS timer active   = active
Unified BS timer enabled  = enabled

root scheduler mutation   = NO
futures scheduler mutation= NO
runtime source mutation   = NO
research history deletion = NO
```

Rollback backup:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
pr_i_scheduler_cleanup_20261003_1328/
crontab.before
```

Pre-cutover crontab SHA256:

```text
bb72667a2ebe5c3180183113fba05c1fac47fac190350b219706c385d56c9463
```

### Post-schedule acceptance

After the old 13:30 UTC schedule boundary, retired artifacts remained frozen:

```text
SGT3 latest = 2026-10-03T13:16:40Z
R1 latest   = 2026-10-03T13:16:40Z
R2 latest   = 2026-10-03T13:25:03Z
R3 latest   = 2026-10-03T13:25:03Z
R4 latest   = 2026-10-03T13:25:03Z
R4.1 latest = 2026-10-03T13:15:03Z
R5 latest   = 2026-10-03T13:17:01Z
```

The retained replacement path continued to refresh naturally after retirement:

```text
Strategy Forward = 2026-10-03T13:31:33Z
P4               = 2026-10-03T13:31:34Z
S3               = 2026-10-03T13:31:25Z
S4               = 2026-10-03T13:31:26Z
```

Current `sentinelx` crontab check returns:

```text
no crontab for sentinelx
```

No references from other runtime source files were found that invoke the seven
retired standalone scripts.

```text
FINAL_STATUS = PASS_PR_I_LEGACY_RESEARCH_SCHEDULER_RETIREMENT
PR_I         = COMPLETE
```
