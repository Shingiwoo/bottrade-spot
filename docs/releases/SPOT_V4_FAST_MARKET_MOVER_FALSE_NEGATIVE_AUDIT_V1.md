# Spot V4 FAST Market Mover False-Negative Audit V1

Status: **DEPLOYED / NATURAL RUNTIME PASS / FORWARD COHORT COLLECTING**

Date: 2026-09-29

## Purpose

Measure whether FAST candidates that are current Market Movers but are suppressed by
Decision Coverage / WAIT / BLOCK later deliver the Lane V2 capture objective anyway.

This observer is the evidence bridge for the question:

```text
Did a current 1H/4H mover that was not admitted
still move +4 / +6 / +8 / +10% after the rejection boundary?
```

It does not create signals and does not change any trading authority.

## Canonical semantic basis

Mandatory reference:

```text
docs/canonical/LANE_CAPTURE_OBJECTIVES_V2.md
```

FAST target semantics:

```text
holding horizon     = about 2–12h
capture objective   = about +4% to +10%
Market Mover role   = candidate priority/context, not automatic entry
```

## Cohort

Forward-only; no historical backfill.

A registration requires all of:

```text
latest FAST generation for symbol
lifecycle state = CURRENT_EVALUABLE or TEMPORARY_WAIT
gate_admitted = false
current FAST-strength episode exists
Market Mover current rank:
    Top-20 1H with positive 1H change
    OR
    Top-20 4H with positive 4H change
causal current price available
```

Registration identity:

```text
generation_id | fast_strength_episode_id
```

This prevents symbol-only historical joins.

## Classification frozen at registration

```text
DECISION_MISSING
WAIT_RETEST
WAIT_RECLAIM
WAIT_PULLBACK
CHASE
INVALID
ACTIONABLE_BUT_SUPPRESSED
OTHER_SUPPRESSED
```

The original gate reason codes and Market Mover ranks/returns are frozen with the row.

## Forward measurement

Milestones:

```text
+4%
+6%
+8%
+10%
```

Horizon checkpoints:

```text
2h  = 120 minutes
6h  = 360 minutes
12h = 720 minutes
```

MFE/MAE are currently snapshot-based, not intrabar high/low extremes. This is deliberate
for a low-cost first evidence pass and therefore may understate short-lived excursions.

The observer reports this limitation explicitly and must not be used as automatic
promotion evidence.

## Safety

```text
DECISION_AUTHORITY_CHANGE = NO
ADMISSION_CHANGE          = NO
QUALITY_THRESHOLD_CHANGE  = NO
SONAR_CAPACITY_CHANGE     = NO
READY_CHANGE              = NO
PAPER_CHANGE              = NO
TELEGRAM_CHANGE           = NO
MEDIUM_CHANGE             = NO
SWING_CHANGE              = NO
BE_CHANGE                 = NO
LIVE_ORDER_CHANGE         = NO
OUTCOME_FEEDBACK          = NO
AUTOMATIC_PROMOTION       = NO
```

Observer failure is fail-open and cannot fail the primary PAPER cycle.

## Predeploy validation

```text
py_compile            = PASS
targeted direct tests = 76/76 PASS
```

Read-only VPS dry-run against current natural state:

```text
registered = 2

NIGHTUSDT
  Market Mover 1H rank = 4
  Market Mover 4H rank = 11
  classification       = WAIT_RETEST
  anchor               = 0.02995

AMPUSDT
  Market Mover 1H rank = 8
  Market Mover 4H rank = 9
  classification       = WAIT_RECLAIM
  anchor               = 0.000656
```

This proves the observer targets the intended current false-negative population rather
than the legacy historical backlog.

## Runtime outputs

```text
research/spot_v4_fast_market_mover_false_negative_v1/state.json
research/spot_v4_fast_market_mover_false_negative_v1/latest.json
research/spot_v4_fast_market_mover_false_negative_v1/events.jsonl
```

## Acceptance

After exact-SHA deployment:

```text
observer status = PASS
historical_backfill = false
at least current eligible mover rows may register
PAPER lifecycle_error_count = 0
outcome_feedback_to_selection = false
Sonar max remains 6
no trading-authority mutation
```

A new PAPER FAST signal is not required for this observer acceptance.


## Runtime closeout

Feature PR #496 was merged and deployed from exact SHA:

```text
DEPLOY_SHA                    = 6e47c43392b21a3e7b849d6d9f2f0fc790d41580
runtime blob parity           = 2/2 PASS
service restart               = NO
```

Natural acceptance cycle:

```text
cycle                         = 2026-09-29T11:19:48.424614Z
service result                = success
ExecMainStatus                = 0
PAPER status                  = PASS_WITH_BLOCKED_ROWS
lifecycle_error_count         = 0

observer status               = PASS
observer schema               = 1.0.0
historical backfill           = NO
outcome feedback selection    = NO

registered cohort             = 10
DECISION_MISSING              = 6
WAIT_RETEST                   = 3
WAIT_RECLAIM                  = 1

resolved 2h                   = 0
resolved 6h                   = 0
resolved 12h                  = 0
```

The initial cohort is intentionally unresolved because it was registered prospectively at runtime activation. No historical outcomes were imported.

This phase therefore closes the **instrumentation gap**, not the policy decision. The next valid decision point is after the 2h/6h/12h horizons begin maturing.


## R1 — Horizon-specific reporting

The original V1 state correctly stored 2h / 6h / 12h boundary snapshots, but its compact summary only calculated hit rates after 12h resolution. This hid already-mature 2h evidence.

R1 schema `1.1.0` adds:

```text
summary.horizon_summary.120m
summary.horizon_summary.360m
summary.horizon_summary.720m
```

Each horizon reports:

```text
resolved registrations
unique resolved symbols
unique resolved symbol+FAST-strength episodes
avg MFE / MAE at that boundary
+4 / +6 / +8 / +10 hit count and rate
breakdown by frozen registration classification
```

Critically, hit rates use the stored `snapshot_<horizon>m.mfe_pct`, not a later global first-hit field. A move occurring after 2h therefore cannot retroactively count as a 2h hit.

### Current causal 2h evidence before R1 deployment

Read-only R1 dry-run against production state:

```text
resolved registrations       = 113
unique symbols               = 27
unique symbol episodes       = 112

ALL FALSE NEGATIVES
+4%  = 15 / 113 = 13.27%
+6%  = 10 / 113 = 8.85%
+8%  =  7 / 113 = 6.19%
+10% =  2 / 113 = 1.77%

DECISION_MISSING
n    = 61
+4%  = 13.11%
+6%  =  8.20%
+8%  =  6.56%
+10% =  1.64%

WAIT_RETEST
n    = 28
+4%  = 17.86%
+6%  = 10.71%
+8%  =  7.14%
+10% =  3.57%

WAIT_RECLAIM
n    = 16
+4%  = 6.25%
+6%  = 6.25%
+8%  = 6.25%
+10% = 0%

WAIT_PULLBACK
n    = 5
+4%  = 20.00%
+6%  = 20.00%
+8%  = 0%
+10% = 0%
```

Examples of genuine 2h false negatives include PUMPUSDT and 0GUSDT above +8/+10%, plus NIGHTUSDT above +4/+6%.

This is evidence that some rejected/waiting Market Movers continue materially. It is **not** sufficient evidence to auto-promote WAIT states or increase Sonar capacity, because:
- 6h / 12h cohorts are not yet mature;
- no accepted-control comparator is attached to this exact cohort;
- current active decision coverage has since reached 100% on at least the latest natural snapshot.

R1 remains reporting-only.

Validation:

```text
py_compile            = PASS
targeted direct tests = 78/78 PASS
```


## R1 runtime closeout

R1 deployed from exact SHA:

```text
DEPLOY_SHA                    = 23a7a2d5a00162a19177eb70372429436f883bed
runtime blob parity           = 1/1 PASS
service restart               = NO
```

Natural production cycle:

```text
cycle                         = 2026-09-29T15:37:47.920274Z
observer status               = PASS
observer schema               = 1.1.0
lifecycle_error_count         = 0

registered                    = 212
resolved 2h                   = 116
unique symbols 2h             = 28
unique symbol episodes 2h     = 115

+4% within 2h                 = 16 / 116 = 13.79%
+6% within 2h                 = 10 / 116 = 8.62%
+8% within 2h                 =  7 / 116 = 6.03%
+10% within 2h                =  2 / 116 = 1.72%

WAIT_RETEST resolved 2h       = 29
WAIT_RETEST +4% 2h            = 17.24%

DECISION_MISSING resolved 2h  = 61
DECISION_MISSING +4% 2h       = 13.11%
```

Interpretation:

- some current Market Movers rejected or waiting at the FAST boundary do continue into the +4–10% business objective;
- false negatives are therefore real, not hypothetical;
- however, the current decision-coverage snapshot has separately reached 100% and 6h/12h cohorts are not yet mature;
- no capacity increase or WAIT-state promotion is justified from the 2h cohort alone.

R1 closes the 2h reporting gap. The next evidence checkpoint is the 6h horizon.
