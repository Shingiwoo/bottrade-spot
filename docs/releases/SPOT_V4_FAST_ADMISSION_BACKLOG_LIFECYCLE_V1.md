# Spot V4 FAST Admission Backlog Lifecycle V1

Status: **IMPLEMENTED IN GIT / RUNTIME DEPLOY PENDING**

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
