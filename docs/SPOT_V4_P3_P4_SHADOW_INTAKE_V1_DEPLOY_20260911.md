# Spot V4 P3 → P4 Shadow Intake V1 — Deployment 2026-09-11

## Status

```text
FINAL_STATUS=DEPLOYED_P4_SHADOW_INTAKE_WAIT_NATURAL_ELIGIBLE_ROUTE
```

This deployment activates only the fail-closed research intake between accepted P3 routes and the already-running P4 Entry Planner / Entry Timing shadows. It does not activate canonical READY or execution authority.

## Git provenance

```text
REPOSITORY=Shingiwoo/bottrade-spot
PR=24
MERGED_MAIN_SHA=543c08866097ffb97dae594d72639345e985ac08
REVIEWED_HEAD_SHA=53a62edd00a254d8c57c88a83960902e13ab68fe
GIT_SOURCE_BLOB=068daa4fc96c7bba8f0a5d14a9bbbc622c1433f2
RUNTIME_GIT_BLOB=068daa4fc96c7bba8f0a5d14a9bbbc622c1433f2
RUNTIME_SHA256=da8fefd0e243a354ef2228e67f6c81a9e4f72469d4c62fa08f177b1e58612e24
GIT_RUNTIME_BLOB_PARITY=PASS
DOCUMENTATION_SYNC=PASS
DOCUMENTATION_SYNC_RUN=152
TARGETED_TESTS=10_PASS
EXACT_GIT_RUNTIME_PROBE=PASS
```

## Runtime

```text
ACTIVE_RUNTIME=/home/coin_screener_v4_0_0_rc1_1
OBSERVER=/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/observer.py
LATEST=/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/latest.json
RUNTIME_RECEIPT=/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p3_p4_shadow_intake_v1/deploy.receipt.20260911T022020Z.txt
```

Post-deploy observation:

```text
P3_OBSERVED_AT=2026-09-11T02:16:00.126437Z
P3_SOURCE_INTEGRITY=PASS
P3_P4_SHADOW_ELIGIBLE_COUNT=0
P4_INTAKE_OBSERVED_AT=2026-09-11T02:20:20.680020Z
P4_INTAKE_INTEGRITY=PASS
P4_INTAKE_ACCEPTED_COUNT=0
P4_REVIEWABLE_COUNT=0
P4_ROUTE_STATE_COUNTS={"UPSTREAM_BLOCKED": 1}
```

The zero current eligible/reviewable count is expected and is not a deployment failure. The current route was blocked by upstream arbitration. The intake must not manufacture forward evidence.

## Existing P4 cohort continuity

```text
PLANNER_ACTIVATION_WATERMARK=2026-09-07T11:58:06.240095Z
PLANNER_STATUS=PASS_SHADOW_CYCLE
TIMING_FORWARD_NOT_BEFORE=2026-09-08T18:20:25Z
TIMING_EXECUTION_EFFECT=NONE
EXISTING_P4_COHORT_MUTATION=NO
EXISTING_P4_WATERMARK_MUTATION=NO
```

The existing Entry Planner and Entry Timing research cohorts were left running. No reset, historical backfill or watermark move was performed.

## Scheduler

```text
SCHEDULER_COUNT=1
SCHEDULER_CADENCE=EVERY_5_MINUTES_OFFSET_75_SECONDS
SCHEDULER_FLOCK=/tmp/spot-v4-p3-p4-shadow-intake-v1.lock
```

The offset places the intake after the existing P3 causal-provenance observer in the five-minute research cycle. The observer writes only to its own research directory.

## Safety invariants

```text
PRODUCTION_MUTATION=NO
STRATEGY_MUTATION=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
SELECTION_USES_OUTCOME=NO
HISTORICAL_STRUCTURE_RECONSTRUCTION=NO
MARKET_FETCH=NO
CANONICAL_READY_ELIGIBLE=NO
```

## Next gate

P4 is **not complete** merely because the intake is deployed. The current state is:

```text
P4_SHADOW_INTAKE=ACTIVE
NATURAL_P4_REVIEWABLE_EVIDENCE=WAIT_SAMPLE
P5_AUTHORITY=BLOCKED_PENDING_NATURAL_P4_REVIEWABLE_EVIDENCE
```

A natural upstream route must first pass P2 and P3, exact-join safe planner/timing artifacts, and become `P4_SHADOW_INTAKE_REVIEWABLE`. Only prospective P4 evidence may be used for the next review; no historical route is backfilled into this gate.
