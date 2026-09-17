# SPOT V4 B2 Admission / Generation Root-Cause Audit — 2026-09-18

## Status

```text
AUDIT_STATUS              = COMPLETE
RUNTIME_MUTATION          = NO
STRATEGY_MUTATION         = NO
READY_MUTATION            = NO
LIVE_ORDER_MUTATION       = NO
BE_AUTHORITY_CHANGE       = NO
FAIR_SCHEDULER_PROMOTION  = NO
```

This audit follows the Generation Episode Scheduler Bridge V1/V1.1 closeout and isolates why `AVAUSDT`, `MARSCOINUSDT`, and `SAGAUSDT` did not progress like `ONEUSDT` during the same high-mover period.

## Active scheduler pressure

At the latest audited owner cycle:

```text
observed_at     = 2026-09-17T22:15:17.718686Z
eligible_count  = 326
selected_count  = 60
```

The current RC1 ordering still prioritizes legacy stage rank before movement priority. Under the bounded 60-symbol budget this produces admission starvation for symbols without legacy WATCH/ARMED state.

Latest audited rows:

| Symbol | rank | watch_rank | selected | current_move_pct | peak_move_pct |
|---|---:|---:|---|---:|---:|
| ONEUSDT | 1 | 2 | yes | 147.119645 | 176.934524 |
| SAGAUSDT | 8 | 2 | yes | 8.408408 | 33.297472 |
| AVAUSDT | 266 | 0 | no | 78.204294 | 113.011889 |
| MARSCOINUSDT | 267 | 0 | no | 30.855856 | 39.189189 |

### AVAUSDT

Root cause:

```text
CURRENT_RC1_ADMISSION = STARVED_BY_BOUNDED_PRIORITY_BUDGET
QUALITY_GATE_REACHED  = NO / NOT EVALUATED IN CURRENT SELECTED 60
```

This is not evidence that AVA failed room/risk/SMC quality. The current scheduler did not allocate evaluation budget to it.

### MARSCOINUSDT

Root cause:

```text
CURRENT_RC1_ADMISSION = STARVED_BY_BOUNDED_PRIORITY_BUDGET
ACTIVE_GENERATION_CHECKPOINT = NOT PRESENT
```

MARSCOIN remained visible in the continuation tracker but was outside the current 60-symbol evaluation budget, so the generation owner did not receive a fresh selected episode to evaluate.

## Fair Admission Shadow control

`SPOT_V4_FAIR_ADMISSION_SCHEDULER_SHADOW_V1` is already active and remains research-only. At audit time it contained approximately 8,998 five-minute forward cycles and used the same total budget of 60 symbols.

Natural controls observed on 2026-09-17:

```text
21:40 UTC
AVAUSDT
current selected = false
fair selected    = true
fair_only        = true

21:45 UTC
MARSCOINUSDT
current selected = false
fair selected    = true
fair_only        = true
```

The shadow therefore demonstrates that same-budget fair allocation can surface these starved symbols without increasing `max_symbols`. This is descriptive forward evidence only. It does not authorize promotion.

Canonical status remains:

```text
FAIR_ADMISSION_SCHEDULER_SHADOW_V1 = ACTIVE SHADOW / RESEARCH
```

## SAGAUSDT

SAGA is a different failure mode. It is selected by the current scheduler and is processed by the active owner.

Latest active owner evidence:

```text
checkpoint_valid              = true
checkpoint_identity_reused    = true
owner_mode                    = INCREMENTAL_REPLAY
frame_cache_mode              = CACHE_DELTA
frame_cache_error             = none

detected_generation_count     = 14
finalized_generation_skipped  = 14
new_generation_count          = 0
pending_generation_rechecked  = 0
generation_materialization    = 0
```

The current checkpoint remains:

```text
generation_id = SG-f9d38d97b03959043523
trigger_at    = 2026-09-15T23:59:59.999Z
state         = V4_BLOCKED_CURRENT_GENERATION
blockers      = []
rearm_state   = V4_REARM_NOT_APPLICABLE
```

The checkpoint contains 14 finalized detection identities. Therefore `FULL_HORIZON_MAX12_V1` is not acting as a hard 12-generation truncation here; the R2 detector scans the bounded horizon with a much larger internal safety cap while retaining `12` only as a comparison/reporting parameter.

Root cause:

```text
SCHEDULER_STARVATION     = NO
FRAME_CACHE_FAILURE      = NO
CHECKPOINT_VALIDATION    = PASS
HARD_MAX12_TRUNCATION    = NO
NEW_DETECTOR_GENERATION  = NO
```

SAGA did not form a new generation because the active detector produced no additional generation after the already-finalized set. No owner/checkpoint repair is justified from this evidence.

## ONEUSDT positive control

ONE demonstrates that the fresh-generation path itself is functioning: post-bridge fresh generation identities were created, frozen, and later reused idempotently. ONE remains selected in the current scheduler and has continued to receive fresh-generation lifecycle handling.

## B2 conclusion

```text
AVAUSDT      -> ADMISSION STARVATION
MARSCOINUSDT -> ADMISSION STARVATION
SAGAUSDT     -> NO NEW DETECTOR GENERATION
ONEUSDT      -> POSITIVE CONTROL / FRESH-GENERATION PATH WORKING
```

No production strategy, READY, room/risk, Telegram, paper execution, live order, or BE authority change is made by this audit.

The next bounded step is a research-only `FAIR_ADMISSION_ACCEPTANCE_EVALUATOR_V1` over the accumulated point-in-time shadow journal. Its purpose is to quantify mover lead-time/coverage improvement and priority-lane retention before any scheduler promotion can be considered.
