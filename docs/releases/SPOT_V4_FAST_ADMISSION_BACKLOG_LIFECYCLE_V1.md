# Spot V4 FAST Admission Backlog Lifecycle V1

Status: **DEPLOYED / NATURAL RUNTIME PASS / R1 QUEUE FRESHNESS PASS**

Date: 2026-09-29

## Scope

Phase 3 corrects FAST admission observability after Phase 2 proved that the bounded pending-decision scheduler works end to end.

The existing FAST Strength-First gate remains authoritative and its raw reason codes are preserved. This phase only separates current decision coverage from historical/multi-generation backlog.

## Problem

After Phase 2 natural acceptance, the raw Signal Dev summary still showed a large `SONAR_DECISION_MISSING` count even though queued current symbols were being evaluated correctly.

Read-only runtime evidence showed the dominant remainder came from historical READY generations and symbols without a current FAST-strength episode.

Therefore raw rejected-row counts are not a valid active coverage denominator.

## Lifecycle model

Each FAST generation that actually reaches the FAST admission gate is classified as one of:

```text
CURRENT_EVALUABLE
TEMPORARY_WAIT
EPISODE_SUPPRESSED
HISTORICAL_GENERATION_INACTIVE
FAST_ADMISSION_EVALUATED
```

Semantics:

- `CURRENT_EVALUABLE`: latest READY generation, fresh current FAST-strength episode, but exact fresh decision is missing/stale/mismatched and should remain schedulable.
- `TEMPORARY_WAIT`: latest READY generation has a fresh evaluated decision but quality state is not entryable yet.
- `EPISODE_SUPPRESSED`: older duplicate READY generation, or observed FAST-strength episode is no longer fresh enough to be current.
- `HISTORICAL_GENERATION_INACTIVE`: no current FAST-strength episode exists for that symbol.
- `FAST_ADMISSION_EVALUATED`: current generation reached a fresh evaluated decision and passed the admission gate.

## Active coverage denominator

The active decision-coverage denominator is now explicitly:

```text
LATEST FAST READY GENERATION
+ FRESH CURRENT FAST-STRENGTH EPISODE
+ ACTUALLY REACHED FAST ADMISSION GATE
```

Excluded from the active denominator:

```text
older duplicate READY generations
symbols without current FAST-strength
stale FAST-strength snapshots
READY rows invalid before the FAST gate
```

The existing 120-second FAST-strength freshness contract is reused from `FastStrengthFirstConfig.decision_max_age_seconds`.

## Runtime output

Canonical Signal Dev writes:

```text
research/spot_v4_signal_dev_paper_v1/
fast_admission_lifecycle.json
```

The Signal Dev summary also exposes:

```text
fast_strength_first.active_coverage
```

with:

```text
active_coverage_denominator
active_decision_covered
active_decision_missing
raw_sonar_decision_missing_rows
active_decision_coverage_pct
state counts
coverage contract
```

Rejected rows retain their original gate reason codes and additionally receive lifecycle annotations.

## Safety invariants

```text
ADMISSION_AUTHORITY_CHANGE   = NO
READY_CHANGE                 = NO
RS_THRESHOLD_CHANGE          = NO
FLOW_THRESHOLD_CHANGE        = NO
ANTI_CHASE_CHANGE            = NO
RESISTANCE_CHANGE            = NO
SONAR_CAPACITY_CHANGE        = NO
MEDIUM_CHANGE                = NO
SWING_CHANGE                 = NO
BE_CHANGE                    = NO
LIVE_ORDER_CHANGE            = NO
```

This phase cannot turn a blocked row into an admitted row.

## Predeploy validation

Exact branch validation on the VPS:

```text
py_compile             = PASS
targeted direct tests  = 58/58 PASS
production deps change = NO
```

Coverage includes:

- historical generations excluded from the active denominator;
- older duplicate generation classified `EPISODE_SUPPRESSED`;
- latest current missing-decision generation classified `CURRENT_EVALUABLE`;
- fresh quality WAIT classified `TEMPORARY_WAIT` and counted as decision-covered;
- admitted current generation classified `FAST_ADMISSION_EVALUATED`;
- stale FAST-strength snapshot cannot count as current coverage;
- READY rows that never reach FAST admission are excluded;
- Phase 1/2 identity, anti-chase, resistance, bounded scheduling, MEDIUM/SWING regressions remain PASS.

## Binance API scope

The latest official Binance Spot API changelog was rechecked before this repair. This phase changes no Binance endpoint, request weight, market-data request, order behavior, signing, or execution semantics.

## Runtime acceptance

After exact-SHA deploy verify a natural cycle for:

```text
fast_admission_lifecycle.json created
raw gate reasons preserved
active denominator << raw historical backlog when appropriate
active coverage states match current FAST-strength episodes
lifecycle_error_count = 0
Phase-2 pending queue remains bounded at 2
Sonar total selection remains <= 6
```


## Initial runtime evidence

Phase 3 merge `787dd1d913ee6454975353df8380bc5c905d6e2b` was deployed with 2/2 runtime blob parity.

The first natural cycle produced:

```text
raw rejected rows                 = 198
raw SONAR_DECISION_MISSING        = 182
HISTORICAL_GENERATION_INACTIVE    = 187
EPISODE_SUPPRESSED                = 11
active coverage denominator       = 0
active decision missing           = 0
lifecycle_error_count             = 0
```

The zero active denominator was correct for that cycle because the FAST-strength ingress snapshot was 270.6 seconds old, beyond the existing 120-second freshness contract.

This natural evidence also exposed a Phase-2 queue inconsistency: the pending queue still contained `KMNOUSDT` and `ALICEUSDT` because the missing-decision early return preserved an episode ID even though the source FAST-strength snapshot was stale.

## R1 — pending queue freshness parity

R1 makes the Phase-2 queue obey the same freshness contract used by admission/lifecycle coverage:

```text
FAST_READY_PENDING_DECISION requires:
current episode id
+ pending decision reason
+ FAST-strength snapshot age <= configured max age (120s)
```

The queue output now records:

```text
fast_strength_snapshot.evaluated_at
fast_strength_snapshot.age_seconds
fast_strength_snapshot.fresh
fast_strength_snapshot.max_age_seconds
```

This is a scheduler-eligibility correction only. It cannot admit a trade, weaken a quality gate, or increase Sonar capacity.

R1 validation:

```text
py_compile             = PASS
targeted direct tests  = 59/59 PASS
```


## Final runtime closeout

Phase 3 lifecycle merge:

```text
PHASE3_SHA                    = 787dd1d913ee6454975353df8380bc5c905d6e2b
runtime blob parity           = 2/2 PASS
service restart               = NO
```

R1 queue freshness correction:

```text
R1_SHA                        = 9f63702281d42d641591085ded5ca6ab0a16782c
runtime blob parity           = 1/1 PASS
targeted direct tests         = 59/59 PASS
```

Natural R1 acceptance cycle:

```text
cycle                         = 2026-09-29T07:48:46.674154Z
service result                = success
ExecMainStatus                = 0
lifecycle_error_count         = 0

raw SONAR_DECISION_MISSING    = 187

FAST-strength snapshot fresh  = YES
snapshot age seconds          = -0.090669

pending queue count           = 4
pending symbols               = MORPHOUSDT,SYRUPUSDT,WLDUSDT,PUMPUSDT

active coverage denominator   = 5
active decision covered       = 1
active decision missing       = 3

CURRENT_EVALUABLE             = 4
TEMPORARY_WAIT                = 1
EPISODE_SUPPRESSED            = 5
HISTORICAL_GENERATION_INACTIVE= 188
```

Interpretation:

- raw historical/multi-generation gate reasons remain available for forensic audit;
- the active denominator is now small and causal instead of being dominated by historical READY backlog;
- pending queue and lifecycle classification use the same FAST-strength freshness snapshot;
- stale FAST-strength cannot mint pending evaluation work;
- quality WAIT remains counted as evaluated coverage rather than missing coverage;
- no evidence supports increasing Sonar capacity or loosening quality thresholds.

Phase 3 is therefore closed as a runtime PASS. Further work should evaluate forward quality/outcomes using the corrected active denominator rather than raw historical rejection counts.
