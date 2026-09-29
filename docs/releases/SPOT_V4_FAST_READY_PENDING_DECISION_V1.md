# Spot V4 FAST READY Pending Decision V1

Status: **IMPLEMENTED IN GIT / RUNTIME DEPLOY PENDING**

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
