# SPOT V4 Generation-Anchored Invalidation Forensic V1

## Status

```text
BASE_MODEL               = SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1
RR_CORRECTED_MODEL       = SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1_R1
STATUS                   = ACTIVE SHADOW / RESEARCH
EXECUTION_EFFECT         = NONE
STRATEGY_CHANGE          = NO
COHORT_RESET             = NO
LIVE_ORDER_CHANGE        = NO
PRODUCTION_GATE_CHANGE   = NO
CANONICAL_MIN_RR         = 2.0
```

The active strategy remains `4.0.0-rc1-paper` on runtime patch `4.0.0-rc1.1-paper`.

## Why this forensic exists

RC2 timing replay V1 and multi-generation replay V2 established that lower-timeframe timing and broader generation selection did not repair the known `STOP_FIRST -> original TP1 later` controls. The geometry drill-down then showed that those controls were not equivalent:

- SNDK had a frozen RC1 invalidation above its fresh breakout/reclaim floor while same-generation mature support existed lower;
- ROBO already had an invalidation below both breakout and higher-low structure and later formed fresh generations after the stop.

V1 therefore separated compressed-stop candidates from valid structural stop + fresh rearm cases.

## V1 point-in-time invalidation rule

For each frozen RC1 signal V1 selects, without outcome input:

```text
latest mature structural generation before RC1 READY
        ↓
latest mature support geometry from that same generation
that existed before RC1 READY
```

A stop is classified as compressed when the frozen RC1 invalidation is above the generation breakout/reclaim floor, or when it is materially tighter than same-generation support while not protecting below the higher-low structure.

Replacement invalidation is considered only from point-in-time support that already existed:

```text
replacement_invalid = min(
    baseline_invalid,
    same_generation_support_invalid,
)
```

This never tightens the frozen stop and never fabricates support from hindsight.

## V1 validation result and discovered RR defect

V1 was validated on the refreshed 27-signal RC1 cohort with:

```text
DOCUMENTATION_SYNC                  = PASS
TARGETED_TESTS                      = 65 passed
FULL_REGRESSION                     = 774 passed
AUDITED_COUNT                       = 27
BASELINE_WINNER_COUNT               = 10
WINNER_REGRESSION_STOP_COUNT        = 0
FRAME_OR_SYMBOL_ERROR_COUNT         = 0
COMPRESSED_STOP_COUNT               = 2
TIGHT_EXECUTION_REPAIR_CONFIRMED    = 1
VALID_STRUCTURAL_STOP_THEN_REARM    = 4
```

The apparent positive compressed-stop control was SNDK:

```text
ENTRY              = 1417.69
BASELINE_SL        = 1409.6219555106
BREAKOUT           = 1406.75
HIGHER_LOW         = 1387.95
SUPPORT_INVALID    = 1383.3127247228
ANCHORED_RISK_PCT  = 2.42488
ANCHORED_RR_TP1    = 1.649566
ANCHORED_OUTCOME   = TP1_FIRST
```

The negative compressed control was PLUME:

```text
ENTRY              = 0.01356
BASELINE_SL        = 0.0134120396
BREAKOUT           = 0.01347
HIGHER_LOW         = 0.01332
SUPPORT_INVALID    = 0.0132111702
ANCHORED_RISK_PCT  = 2.572491
ANCHORED_RR_TP1    = 1.554913
ANCHORED_OUTCOME   = STOP_FIRST
```

Both V1 anchored plans were reported as `COUNTERFACTUAL_READY`, but both had `RR_TP1 < 2.0`. That contradicts the existing Spot canonical minimum reward:risk contract.

Therefore the original V1 promotion verdict is **not admissible** for successor preparation. V1 correctly diagnosed structural position and lifecycle separation, but its anchored-plan eligibility was incomplete.

## R1 correction

`SPOT_V4_GENERATION_ANCHORED_INVALIDATION_FORENSIC_V1_R1` preserves the V1 geometry and lifecycle methodology but adds a fail-closed canonical RR check after stop anchoring:

```text
preserve baseline entry
preserve baseline canonical TP1
compute generation-anchored stop
        ↓
existing risk cap must PASS
        ↓
RR_TP1 >= 2.0 must PASS
        ↓
otherwise COUNTERFACTUAL_NOT_READY
```

The corrected wrapper writes a separately versioned report:

```text
/mnt/spot/ext/replay/spot_v4_generation_anchored_invalidation_forensic_v1_r1.json
```

Expected SNDK/PLUME behavior under R1 is fail-closed because their preserved canonical TP1 produces RR below 2.0. A later full-plan study may recompute TP1/room from point-in-time geometry, but it must not silently waive RR merely to rescue a historical stop.

## Structural stop / rearm classifier

The lifecycle distinction remains valid independently of the RR correction:

```text
PRESERVE_RC1_WINNER

TIGHT_EXECUTION_REPAIR_CONFIRMED
  compressed stop
  + generation-anchored plan fully canonical-valid
  + ordered replay TP1_FIRST

VALID_STRUCTURAL_STOP_THEN_REARM
  stop already below generation structural floor
  + later fresh mature generation after STOP

STRUCTURAL_STOP_RECOVERY_UNRESOLVED
  structural stop + later recovery
  without adequate fresh-generation evidence
```

ROBO remains the canonical example of `VALID_STRUCTURAL_STOP_THEN_REARM`; widening its old stop is not justified.

## Safety boundary

R1 does not change any active strategy threshold or execution owner:

```text
MIN_ROOM_PCT         = 4.0 unchanged
MIN_RR               = 2.0 enforced, not relaxed
RISK_CAP             = unchanged
SMC                  = unchanged
ANTI_CHASE           = unchanged
LIVE_TRADING         = false
BLOCK_LIVE_ORDER     = true
```

The ordered replay dependency remains loaded directly from `scripts/spot_continuation_rearm_research_v3.py`; the forensic does not depend on a nonexistent transitive `v6_r4.v3` attribute.

## Promotion boundary

No RC2 PAPER cutover is prepared from the original V1 result.

A generation-anchored invalidation successor requires evidence that a compressed stop can be repaired while **all** canonical gates remain valid, including RR >= 2.0. If widening the structural stop makes RR invalid with the current target, the candidate must fail closed or undergo a separate point-in-time full-plan/target recomputation study.

Live-money execution remains blocked regardless of the R1 result.