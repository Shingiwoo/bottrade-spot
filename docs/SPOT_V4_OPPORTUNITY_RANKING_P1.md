# SPOT V4 Opportunity Ranking / Remaining Edge P1

Status: **development / research only**.

## Purpose

P0 established that persistent continuation acceptance is useful for lifecycle
continuity but must not create READY, and that TRIGGER/ROOM/RISK relaxation is
not supported by the 12-symbol cohort. P1 therefore solves a different problem:

> among opportunities that remain alive, which ones deserve the highest scanner
> attention while the unchanged canonical READY contract continues to own entry?

P1 is an annotation/ranking layer only.

## Scoring inputs

The initial deterministic scorer uses only information available at or before the
ranked generation:

- P0 lifecycle state;
- execution-local risk geometry;
- canonical resistance room;
- structural support freshness;
- volume re-acceleration versus its minimum;
- local chase distance;
- SMC execution readiness and direction;
- prior move consumed when a point-in-time origin is available;
- remaining structural edge;
- prior temporal calibration only when its sample size is at least 20.

No single score component can make a safety-blocked generation executable.
`WATCH_BLOCKED_SAFETY_GEOMETRY` is capped at `P1_MONITOR` even if momentum is
strong. `ARMED_WAIT_FINAL_TRIGGER` may rank high, but it remains non-READY until
the existing canonical final trigger closes.

## Priority tiers

```text
P1_HIGH_PRIORITY
P1_MEDIUM_PRIORITY
P1_MONITOR
P1_LOW_EDGE
```

These are scanner/research priorities, not execution states.

## Anti-hindsight contract

The following post-entry fields are forbidden scoring inputs:

```text
TP1_FIRST / STOP_FIRST
ordered_tp1_replay
MFE / MAE
MFE-R / MAE-R
highest TP hit
exit price / close time
net PnL
```

The audit sequence is:

```text
point-in-time row
    ↓
freeze P1 score + tier
    ↓
only then join historical TP1/STOP outcome
    ↓
evaluate tier precision
```

Changing a historical outcome without changing pre-entry geometry must not alter
score or tier. Tests enforce this invariant.

## Persisted cohort audit

`scripts/spot_v4_opportunity_ranking_audit_p1.py` reads:

1. V6 R5 baseline report;
2. V4 persistent-acceptance V1 report;
3. V5 canonical-safe lifecycle report.

Canonical READY generations are scored from immutable R5 geometry. V1 is not
allowed to replace their timestamp/geometry. Non-READY active lifecycle rows are
scored from V1 geometry under the exact V5 active state.

Outputs include:

```text
BASELINE_TP1_RATE_PCT
TIER_OUTCOME_SUMMARY
TOP2_RESOLVED_COUNT
TOP2_TP1_RATE_PCT
ACTIVE_TIER_COUNTS
TOP_PRIORITY_SYMBOLS
ACTIVE_RANK
OUTCOME_LEAKAGE_FIELD_COUNT
READY_MUTATION_COUNT
P1_RECOMMENDATION
```

## Research gate

A `PROVISIONAL_RANKING_CANDIDATE` requires all of:

```text
HIGH+MEDIUM resolved generations >= 5
HIGH+MEDIUM TP1 rate >= 60%
HIGH+MEDIUM TP1 rate >= baseline TP1 rate
OUTCOME_LEAKAGE_FIELD_COUNT = 0
READY_MUTATION_COUNT = 0
```

This is only a provisional research candidate because the persisted 12-symbol
cohort is small and has mixed anchor provenance. Production use still requires a
forward-frozen cohort.

## Safety invariants

```text
EXECUTION_EFFECT=NONE
READY_CREATED_BY_RANKING=0
RISK_POLICY_CHANGE=NO
ROOM_POLICY_CHANGE=NO
TRIGGER_POLICY_CHANGE=NO
SMC_POLICY_CHANGE=NO
CHASE_POLICY_CHANGE=NO
EXECUTOR_CHANGE=NO
TELEGRAM_READY_OWNERSHIP_CHANGE=NO
```

P1 therefore cannot reset or alter the existing v3.3.35 168-hour acceptance.
