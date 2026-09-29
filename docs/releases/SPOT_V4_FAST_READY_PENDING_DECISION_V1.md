# Spot V4 FAST READY Pending Decision V1

Status: **DEPLOYED / R1 NATURAL END-TO-END PASS / BACKLOG LIFECYCLE PENDING PHASE 3**

Date: 2026-09-29

## Scope

Phase 2 closes the scheduler-coverage gap left after Fresh Decision Registry V1.

The canonical PAPER owner now publishes an exact pending-decision queue only for post-activation FAST candidates that:

```text
Canonical FAST READY
+ current active FAST-strength episode
+ no fresh exact Sonar decision
→ FAST_READY_PENDING_DECISION
```

The queue is generation-aware for observability and episode-bound for scheduler eligibility.

## Queue contract

Runtime file:

```text
research/spot_v4_signal_dev_paper_v1/
fast_ready_pending_decision.json
```

A row is emitted only when the FAST gate is suppressed by one of:

```text
SONAR_DECISION_MISSING
SONAR_DECISION_EVALUATION_STALE
FAST_STRENGTH_EPISODE_IDENTITY_MISSING
FAST_STRENGTH_EPISODE_IDENTITY_MISMATCH
```

and the current FAST-strength episode ID is present.

Multiple READY generations for one symbol are deduplicated to the newest READY decision timestamp. This prevents historical READY backlog from consuming Sonar priority.

## Bounded allocation

Total Sonar Fast budget remains unchanged:

```text
MAX_SYMBOLS_PER_CYCLE = 6
```

Allocation policy:

```text
2 FAST_READY_PENDING_DECISION
3 normal/hot FAST-strength priority
1 fairness

unused pending capacity → returned to hot allocation
```

A pending row is eligible for the reserved slots only when its saved `fast_strength_episode_id` still matches the currently active FAST-strength ingress episode for that symbol.

An old-episode pending row is therefore not reserved.

## Safety invariants

```text
RS_THRESHOLD_CHANGE       = NO
FLOW_THRESHOLD_CHANGE     = NO
ANTI_CHASE_CHANGE         = NO
RESISTANCE_BYPASS         = NO
MAX_SYMBOLS_INCREASE      = NO
MEDIUM_CHANGE             = NO
SWING_CHANGE              = NO
BE_CHANGE                 = NO
LIVE_ORDER_CHANGE         = NO
```

This phase changes evaluation scheduling only. It does not make a pending symbol actionable, READY, admitted, or executable.

Every selected pending symbol still passes through the unchanged Sonar Fast Qualification and FAST Strength-First admission gates.

## Predeploy validation

Exact branch validation on VPS:

```text
py_compile             = PASS
targeted direct tests  = 51/51 PASS
pytest install         = NO
production deps change = NO
```

Tests cover:

- two pending rows receive the reserved slots while total selection remains six;
- pending episode mismatch loses reserved status;
- Phase 1 registry/identity tests remain PASS;
- anti-chase/resistance behavior remains PASS;
- MEDIUM/SWING unchanged tests remain PASS;
- CRV stale-plan guard remains PASS.

## Runtime acceptance

After exact-SHA deploy, verify natural cycles for:

```text
pending_decision_queue_count > 0 when applicable
pending_decision_selected_count <= 2
selected_count <= 6
decision registry receives queued symbols
fresh exact decision coverage rises on current pending population
lifecycle_error_count = 0
identity mismatch remains fail-closed
```

The goal is coverage, not a forced entry count. WAIT/CHASE/INVALID remain valid outcomes after evaluation.


## R1 runtime correction — allocation telemetry

Immediately after the first Phase-2 deploy, the Sonar Fast Qualification sidecar exposed a compatibility regression:

```text
NameError: HOT_SLOTS is not defined
```

Cause: the scheduler constants were renamed to the Phase-2 layout, but `build_snapshot()` still referenced the removed legacy `HOT_SLOTS` name.

R1 corrects policy telemetry to report the actual Phase-2 layout directly:

```text
pending_ready_slots = 2
hot_slots           = 3
fairness_slots      = 1
unused pending      = returned to hot
max symbols/cycle   = 6
```

This correction changes telemetry only; it does not change qualification thresholds, queue eligibility, admission logic, or exchange behavior.

R1 predeploy validation:

```text
py_compile             = PASS
targeted direct tests  = 52/52 PASS
```


## Runtime closeout status

Phase 2 PR #482 was merged and deployed:

```text
MERGE_SHA                     = 1ef91c403b0a2b0b9e7435648a211a008109559a
runtime files                 = 3
runtime blob parity           = 3/3 PASS
service restart               = NO
```

The first runtime cycle exposed the R1 telemetry regression documented above. PR #483 was then merged and R1 deployed:

```text
R1_SHA                        = 77c743727d83bc647c5f38254cdd849f79c92385
R1 runtime blob parity        = 1/1 PASS
targeted tests                = 52/52 PASS
```

Post-R1 manual execution of the exact production qualification runner succeeded:

```text
qualification schema          = 1.4.0
selected_count                = 6
pending_decision_selected     = 2
pending symbols               = PHAUSDT, CELOUSDT
candidate_pool_detected       = 108
allocation policy             = 2_PENDING_PLUS_3_HOT_PLUS_1_FAIRNESS_WITH_UNUSED_PENDING_RETURN_V1
```

This proves the Phase-2 scheduler can consume the queue and reserve two slots without exceeding the six-symbol cycle cap.

Natural end-to-end validation is now complete for the Phase-2 scheduler. Natural cycles proved queue → bounded qualification → entry decision/fresh registry → following PAPER consumption with exact FAST-strength episode identity.

Phase 2 therefore passes its scheduler-coverage contract. The repository-wide final coverage objective is still not complete because historical/multi-generation FAST backlog rows remain in Signal Dev and continue to be counted as `SONAR_DECISION_MISSING`; that is Phase 3 backlog/suppression-lifecycle scope.


## Natural end-to-end acceptance — 2026-09-29

The deployed R1 chain was observed without manual qualification intervention for the acceptance samples below.

### Evidence A — WUSDT

```text
PAPER queue state       = FAST_READY_PENDING_DECISION
natural qualification   = selected WUSDT
natural decision        = SD-292498108efcb8a0e360
decision action         = WAIT_RECLAIM
FAST episode identity   = exact match
next PAPER missing      = NO
queue exit              = YES
lifecycle errors        = 0
```

The next PAPER cycle did not admit WUSDT automatically. It correctly evaluated the Sonar decision and suppressed on real quality evidence such as WAIT_RECLAIM / immediate flow / RS instead of `SONAR_DECISION_MISSING`.

### Evidence B — repeated rotation

The next queue contained multiple pending symbols. Natural qualification reserved exactly two slots:

```text
pending selected        = 2ZUSDT, STGUSDT
total selected          = 6
```

Natural Entry Decision then produced fresh exact decisions:

```text
2ZUSDT = SD-6e361f80f0d6bbb07916 / WAIT_RETEST
STGUSDT = SD-696ffd5ad1bf448c0ffa / WAIT_RETEST
```

The following PAPER cycle consumed both decisions:

```text
2ZUSDT SONAR_DECISION_MISSING rows = 0
STGUSDT SONAR_DECISION_MISSING rows = 0
lifecycle_error_count                = 0
```

This demonstrates repeatable queue rotation rather than a single-symbol coincidence.

### Remaining backlog diagnosis

A read-only audit after Phase-2 acceptance found:

```text
SONAR_DECISION_MISSING rows              = 184
unique symbols                           = 95
rows with current FAST-strength          = 6
symbols with current FAST-strength       = 2
rows without current FAST-strength       = 178
symbols with duplicate missing generations = 51
```

The dominant remaining count is therefore historical/multi-generation backlog without a current FAST-strength episode, not failure of the Phase-2 pending scheduler.

Phase 3 should separate lifecycle classes such as:

```text
CURRENT_EVALUABLE
TEMPORARY_WAIT
EPISODE_SUPPRESSED
HISTORICAL_GENERATION_INACTIVE
FAST_ADMISSION_EVALUATED
```

so old generations do not continuously inflate the active decision-coverage denominator.

No Sonar capacity increase or quality-threshold loosening is justified by this evidence.
