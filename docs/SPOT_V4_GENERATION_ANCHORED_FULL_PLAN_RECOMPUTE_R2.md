# SPOT V4 Generation-Anchored Full-Plan Recompute R2

## Status

```text
STATUS                  = ACTIVE SHADOW / RESEARCH
MODEL                   = SPOT_V4_GENERATION_ANCHORED_FULL_PLAN_RECOMPUTE_R2
EXECUTION_EFFECT        = NONE
STRATEGY_CHANGE         = NO
COHORT_RESET            = NO
LIVE_ORDER_CHANGE       = NO
PRODUCTION_GATE_CHANGE  = NO
```

The active strategy remains `4.0.0-rc1-paper` on runtime patch `4.0.0-rc1.1-paper`.

## Why R2 exists

The RR-corrected anchored-invalidation R1 invalidated the apparent SNDK repair. Both observed compressed-stop controls had structurally deeper same-generation invalidations, but preserving the frozen RC1 TP1 reduced reward:risk below the existing 2R minimum:

```text
SNDK  anchored RR ≈ 1.649566
PLUME anchored RR ≈ 1.554913
minimum RR         = 2.0
```

Therefore the successor question is not "should the stop be widened?". The correct question is whether a complete point-in-time trade plan still qualifies after the structural stop changes.

## R2 point-in-time plan contract

For a frozen RC1 signal whose invalidation was already classified as compressed by R1:

```text
same-generation mature support
        ↓
structural invalidation
        ↓
recompute TP1 = max(existing 4% floor, existing 2R floor)
        ↓
existing mode target cap
        ↓
recomputed TP1 must fit nearest-resistance room
        ↓
existing mode risk cap
        ↓
SMC direction
        ↓
closed-frame freshness
        ↓
existing anti-chase
        ↓
COUNTERFACTUAL_READY or COUNTERFACTUAL_NOT_READY
```

No future TP/SL outcome is used to select the stop, target, mode, support or READY state.

## Target-room correction

The historical research plan builder already requires the generic room state to pass the existing minimum room threshold. R2 adds the stronger requirement needed after a structural stop changes the 2R target:

```text
required_target_pct = (recomputed_tp1 / entry - 1) * 100

nearest resistance exists:
    nearest_resistance_room_pct >= required_target_pct

no active nearest resistance:
    OPEN_ROOM_NO_ACTIVE_RESISTANCE
```

This prevents a candidate from passing merely because it has 4% room when the recomputed 2R target needs, for example, 4.8% or 5.2%.

## Market freshness and live-book boundary

R2 recomputes closed-frame freshness at the frozen RC1 READY timestamp using the current canonical `market_guard.evaluate_frame_set_freshness` contract.

Historical order-book/exchange-status exactness is not reconstructed. Because the candidate is recomputed at the exact timestamp of an already-frozen RC1 READY, historical market-guard status is recorded only as:

```text
INHERITED_FROM_FROZEN_RC1_READY_AT_SAME_TIMESTAMP
```

and `full_live_book_executability_exact=false` remains explicit.

## Controls

R2 keeps these controls explicit:

- SNDK compressed-stop positive hypothesis;
- PLUME compressed-stop negative control;
- ROBO valid structural stop + later rearm, which is not eligible for stop widening;
- all existing RC1 `TP1_FIRST` rows remain untouched winner controls.

A non-compressed candidate is never rewritten by R2.

## Interpretation

Possible outcomes are intentionally narrow:

```text
PROMISING_FULL_PLAN_RECOMPUTE
    at least one compressed candidate passes the full ex-ante plan and replays TP1_FIRST

FULL_PLAN_GEOMETRY_NOT_DISCRIMINATIVE
    a compressed candidate passes the full plan but still replays STOP_FIRST

COMPRESSED_SIGNALS_SHOULD_WAIT_NOT_READY
    the structural stop is valid, but the recomputed target/room/risk/SMC/freshness/chase contract does not permit READY
```

The last outcome is a valid strategy improvement: a structurally compressed RC1 READY should become WAIT rather than be forced through with a stop inside the normal retest region.

## Promotion boundary

R2 is not a strategy cutover. A successor PAPER design requires, at minimum:

```text
FRAME_OR_SYMBOL_ERROR_COUNT = 0
WINNER_REGRESSION_STOP_COUNT = 0
```

and a coherent ex-ante rule that improves quality without relaxing room, risk, RR, SMC, freshness or anti-chase thresholds.

Fast 1m/3m timing and multi-generation earliest-entry policies remain HOLD. Live-money execution remains blocked.