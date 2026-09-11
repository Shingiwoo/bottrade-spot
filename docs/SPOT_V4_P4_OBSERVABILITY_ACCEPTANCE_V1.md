# Spot V4 P4 Funnel Observability + Acceptance V1

## Status

`RESEARCH / SHADOW OBSERVABILITY ONLY`

This layer is built while natural P4 evidence continues accumulating. It does not alter P2 arbitration, P3 causal provenance, P4 intake eligibility, Entry Timing, Entry Planner, canonical READY, paper execution, Telegram, or Live.

## Purpose

The P4 funnel observer answers where a natural candidate stops:

```text
P2 route
  -> P2 promotable / blocked
  -> P3 provenance PASS / blocked
  -> P4 shadow eligible
  -> P4 intake accepted
  -> P4 reviewable
```

The acceptance evaluator then accumulates deduplicated natural `P4_REVIEWABLE` route identities and reports readiness without automatically promoting anything.

## Components

```text
SPOT_V4_P4_FUNNEL_OBSERVABILITY_V1
SPOT_V4_P4_ACCEPTANCE_EVALUATOR_V1
```

### Funnel observer

Inputs are read-only current artifacts from:

- `SPOT_V4_CAUSAL_PROVENANCE_GATE_V1`
- `SPOT_V4_P3_P4_SHADOW_INTAKE_V1`

It records stage counts, blocker counts, route identity and a time-independent snapshot hash. Repeated identical snapshots do not inflate `observations.jsonl`.

### Acceptance evaluator

The descriptive minimum is frozen at:

```text
P4 reviewable routes >= 10
unique symbols       >= 5
complete timing pairs >= 10
```

These are readiness/descriptive minima only, not production-performance thresholds.

States:

```text
WAIT_SAMPLE
REVIEW
PROMOTION_CANDIDATE
INTEGRITY_FAIL
```

`PROMOTION_CANDIDATE` requires a separate, explicit, versioned promotion-policy artifact with `approved=true`. Without such a policy, reaching the descriptive minimum can only produce `REVIEW`.

`automatic_promotion=false` is invariant.

## Safety contract

```text
DECISION_EFFECT=NONE
READY_ALLOWED=false
PRODUCTION_MUTATION=NO
STRATEGY_MUTATION=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
COHORT_RESET=NO
WATERMARK_RESET=NO
HISTORICAL_BACKFILL=NO
SELECTION_USES_OUTCOME=NO
```

The observer may read timing outcome summaries for post-selection readiness metrics, but outcome data is never used to select or admit P4 routes.

## Initial live read-only probe — 2026-09-11

Current natural funnel:

```text
P2_ROUTE=2
P2_BLOCKED=2
P3_PASS=0
P4_REVIEWABLE=0
```

Current blockers:

```text
NO_PROMOTION_CANDIDATE_CELL_MATCHED=1
MULTIPLE_PROMOTABLE_STRATEGY_FAMILIES=1
UPSTREAM_BLOCKED=2
```

Current paired timing evidence:

```text
complete pairs=3
alternative target4 rate=66.67%
factual target4 rate=66.67%
median entry improvement=+1.727602%
median timing lead=3930.001s
```

Therefore current evaluator state is correctly:

```text
WAIT_SAMPLE
```

No threshold is relaxed to create a sample.
