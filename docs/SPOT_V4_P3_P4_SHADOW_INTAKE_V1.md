# Spot V4 P3 → P4 Shadow Intake V1

## Status

```text
MODEL                         = SPOT_V4_P3_P4_SHADOW_INTAKE_V1
EXECUTION_EFFECT              = NONE
CANONICAL_READY_ELIGIBLE      = false
READY_ALLOWED                 = false
COHORT_RESET                  = false
WATERMARK_RESET               = false
MARKET_FETCH                  = false
LIVE_ORDER_CHANGE             = false
```

## Purpose

P3 Natural Forward Acceptance is complete. P4 already has independent research engines for entry timing and entry planning. This component is therefore intentionally a thin fail-closed intake layer rather than a third entry engine.

It consumes the current `SPOT_V4_CAUSAL_PROVENANCE_GATE_V1` output and exact-joins only P3 routes that explicitly carry `p4_shadow_eligible=true` to existing P4 artifacts.

It does not:

- rebuild CHoCH/BOS;
- fetch Binance market data;
- change Strategy Matrix ownership;
- mutate existing P4 Entry Planner or Entry Timing state;
- reset their cohorts or forward watermarks;
- create canonical READY;
- create paper/live orders;
- alter Telegram.

## Required upstream contract

The P3 envelope must remain fail-closed:

```text
model                         = SPOT_V4_CAUSAL_PROVENANCE_GATE_V1
source_integrity              = PASS
execution_effect              = NONE
ready_allowed                 = false
p4_shadow_only                = true
selection_uses_outcome        = false
historical_structure_reconstruction = false
all mutation flags            = false
```

A route can enter P4 shadow intake only when:

```text
state               = PROVENANCE_GATE_PASS_SHADOW
p4_shadow_eligible  = true
p2_promotable       = true
ready_allowed       = false
execution_effect    = NONE
```

Routes blocked by P2/P3 remain `UPSTREAM_BLOCKED` and are not admitted.

## Exact identity joins

Planner join:

```text
detection_id + primary_cell
```

The planner artifact must also match symbol, lane and current generation identity.

FAST/MEDIUM timing join:

```text
signal_id + detection_id + symbol + lane + provenance_sha256
```

This prevents a timing observation from a different signal/provenance snapshot being reused for a P3 route.

## Existing P4 ownership preserved

The bridge reads, but never writes, the existing P4 roots:

```text
Entry Planner Persistent Episode Shadow V1.1
Entry Timing Paired Shadow V1
```

Current paired timing semantics are preserved unchanged:

```text
15M structure owner
+ 5M execution refinement
+ 1H context non-blocking
```

The bridge does not promote or reinterpret that policy.

## Lane handling

FAST and MEDIUM may become `P4_SHADOW_INTAKE_REVIEWABLE` only when:

1. P3 route passes;
2. exact planner artifact is safe and identity-consistent;
3. exact timing pair is safe and provenance-consistent;
4. timing alternative state is `ENTRY_WINDOW_OPEN`;
5. planner is not `EVIDENCE_MISSING`.

Expected wait states are not integrity failures:

```text
P4_SHADOW_INTAKE_WAIT_PLANNER_ARTIFACT
P4_SHADOW_INTAKE_WAIT_TIMING_PAIR
P4_SHADOW_INTAKE_WAIT_TIMING_EVIDENCE
P4_SHADOW_INTAKE_WAIT_PLANNER_EVIDENCE
```

The existing timing-pair engine is explicitly FAST/MEDIUM only. Therefore an otherwise-valid SWING route is admitted to P4 shadow intake but remains fail-closed as:

```text
P4_SHADOW_INTAKE_WAIT_SWING_TIMING_ADAPTER
```

No FAST/MEDIUM timing semantics are silently reused for SWING.

## Contract rejection

Identity, provenance-hash, safety, or model mismatches are integrity failures and remain non-reviewable:

```text
P4_SHADOW_INTAKE_REJECTED_UPSTREAM_CONTRACT
P4_SHADOW_INTAKE_REJECTED_PLANNER_CONTRACT
P4_SHADOW_INTAKE_REJECTED_TIMING_CONTRACT
```

## Current runtime probe before activation

Against the active runtime after P3 acceptance:

```text
INTEGRITY=PASS
SOURCE_P3_ELIGIBLE=0
P4_INTAKE_ACCEPTED=0
P4_REVIEWABLE=0
STATE_COUNTS={"UPSTREAM_BLOCKED": 1}
COHORT_MUTATION=false
WATERMARK_MUTATION=false
READY_ALLOWED=false
LIVE_ORDER_CHANGE=false
```

This is expected. At that observation P3 exposed no eligible route because the current route was blocked by upstream arbitration. The bridge must not manufacture an eligible sample merely to exercise P4.

## Validation

Targeted unit coverage includes:

- upstream blocked route;
- exact FAST identity/provenance join;
- missing planner wait;
- planner evidence-missing wait;
- missing timing-pair wait;
- timing provenance mismatch rejection;
- planner identity mismatch rejection;
- SWING fail-closed adapter wait;
- unsafe P3 envelope rejection;
- no cohort/watermark/market/READY mutation.

Pre-commit controlled validation result:

```text
TARGETED_TESTS=10_PASS
CURRENT_RUNTIME_PROBE=PASS
```

## Binance timeframe reference

P4 continues to use Binance-supported kline timeframes including 5m, 15m and 1h. This intake layer itself makes no Binance API call and does not infer candle closure or structural events. Candle/structure ownership remains in the existing causal upstream observers.

## Promotion boundary

`P4_SHADOW_INTAKE_REVIEWABLE` means only that a route has a safe, exact shadow evidence chain suitable for P4 evaluation. It does **not** mean canonical READY, profitable setup, production promotion, or execution permission.

P5 Rise Profile, P6 Final Qualification, P7 Profile-Specific Exit, P8 Paired PROD Shadow and an explicit P9 cutover decision remain mandatory before any production ownership change.
