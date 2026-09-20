# Spot V4 — Planner Refresh Origin Observability V1

Status: **IMPLEMENTATION READY / OBSERVABILITY-ONLY / NO STRATEGY CHANGE**

Date: 2026-09-20

Base Git:

```text
7bc4a7f8f72c4c55386c904824a3df2e6e54fb2d
```

## Problem

Planner Evidence Refresh V1.2 deliberately builds a signal-time surrogate so
the planner evaluates the exact native signal entry reference. The surrogate
sets:

```text
detection_executable_fill_price = signal entry_reference
observer_market_price           = signal entry_reference
checkpoint_price                = signal entry_reference
```

At the same time the raw Early Entry source retains the original discovery
checkpoint and detection movement. Existing immutable `EPLR-*` plans therefore
contain legacy fields whose names are easy to misread:

```text
local_chase_pct
prior_move_consumed_pct
move_from_first_discovery_pct
```

For refreshed plans these values describe the **source detection move from the
original checkpoint**, not necessarily the move from the original checkpoint
to the later planner entry reference.

This is an observability/provenance ambiguity. It is not a trade-plan geometry
mutation.

## SKL example

Frozen source / plan:

```text
source checkpoint                   = 0.00352
source detection executable fill    = 0.00374
declared source detection move       = +6.25%
planner entry reference              = 0.00403
```

Correctly separated metrics:

```text
source detection move from checkpoint = +6.250000%
planner entry chase from checkpoint    = +14.488636%
planner entry drift from detection     = +7.754011%
```

The +6.25% value is therefore valid for the source detection transition but is
not the correct planner-entry chase metric.

## Repair

Planner Refresh V1.2 keeps every immutable plan attempt unchanged.

The mutable `planner_refresh_v1_2/latest.json` row now adds:

```text
origin_observability.version
origin_observability.source_checkpoint_price
origin_observability.source_detection_executable_fill_price
origin_observability.source_detection_fill_move_declared_pct
origin_observability.source_detection_fill_move_recomputed_pct
origin_observability.source_detection_fill_move_consistent
origin_observability.source_observer_detection_age_min
origin_observability.planner_entry_reference
origin_observability.planner_entry_chase_from_source_checkpoint_pct
origin_observability.planner_entry_drift_from_source_detection_fill_pct
origin_observability.legacy_local_chase_semantics
```

Contract:

```text
version                      = 1.0.0
scope                        = MUTABLE_REFRESH_SUMMARY_ONLY
immutable_plan_bytes_mutated = false
selection_uses_outcome       = false
```

The legacy fields are not redefined or rewritten.

## Staging validation

Patched observer source:

```text
SHA256 =
26525a27743f88f0e6a58935051d82aa3ec4404563d5521fed5dec8e4f3af9fe
```

Staging run:

```text
observed_at                 = 2026-09-20T06:04:01.821861Z
integrity                   = PASS
route_count                 = 39
shared immutable plans      = 39
byte-identical plans        = 39
immutable mismatches        = 0
```

This is the critical no-behavior-change proof: entry, invalidation, targets,
blockers and plan hashes remain byte-identical for all shared plans.

Validation fixture:

```text
research/fixtures/
spot_v4_planner_refresh_origin_observability_v1_validation.json

SHA256 =
1e2c16f57f27edc6a21d18b843f38c10e0add81c23a6938ba60010049930c6a2
```

## Research interpretation

The new metric is **not an anti-chase threshold**.

It exists so later FAST_MOMENTUM research can distinguish:

```text
source detection move
vs
actual planner-entry chase
```

No threshold is frozen from SKL or from this staging cohort.

## Binance market-data verification

The official Binance Spot API documentation was rechecked on 2026-09-20.
`GET /api/v3/klines` remains the official Spot kline endpoint; `5m` is
supported, `startTime/endTime` are UTC timestamps, and the maximum REST limit
remains 1000. This patch does not add or change an exchange endpoint.

## Safety

```text
STRATEGY_CHANGE                  = NO
ENTRY_POLICY_CHANGE              = NO
ENTRY_REFERENCE_CHANGE           = NO
INVALIDATION_POLICY_CHANGE       = NO
TARGET_POLICY_CHANGE             = NO
P4_ADMISSION_CHANGE              = NO
READY_MUTATION                   = NO
PAPER_EXECUTION_MUTATION         = NO
TELEGRAM_MUTATION                = NO
BE_MUTATION                      = NO
LIVE_ORDER_CHANGE                = NO
IMMUTABLE_PLAN_REWRITE           = NO
NEW_SHADOW                       = NO
```

Deployment target is the existing Planner Evidence Refresh V1.2 observer.
No new service, timer or shadow is required.
