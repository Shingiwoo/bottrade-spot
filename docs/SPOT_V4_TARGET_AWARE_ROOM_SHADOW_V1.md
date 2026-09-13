# SPOT V4 Target-Aware Room Shadow V1

## Status

```text
MODEL            = SPOT_V4_TARGET_AWARE_ROOM_SHADOW_V1
SCHEMA_VERSION   = 1.0.0
EXECUTION_EFFECT = NONE
READY_MUTATION   = NO
LIVE_ORDER_CHANGE= NO
```

This is a research comparator for the active fixed `MIN_ROOM_PCT=4.0` rule. It does not change canonical READY eligibility.

## Why this exists

The active CONTINUATION_V4 room contract is still a fixed absolute percentage:

```text
MIN_ROOM_PCT    = 4.0
MIN_REWARD_RISK = 2.0
```

That rule was previously retained because simple threshold lowering did not produce trustworthy room-only rescues. The architecture has since evolved: target construction is adaptive, Macro Scalp already uses `room >= required TP1 edge`, and the MTF early-entry path now creates earlier causal entry candidates.

The question is therefore no longer "should room be lowered from 4%?". The shadow asks whether room should be normalized to structural risk and the existing minimum reward:risk.

## Shadow policy

For a finite nearest active resistance:

```text
structural_risk_pct = (entry - invalid_below) / entry * 100
required_room_pct   = structural_risk_pct * MIN_REWARD_RISK
achievable_rr       = nearest_resistance_room_pct / structural_risk_pct

TARGET_AWARE_ROOM_PASS
= room_pct >= required_room_pct
```

Equivalent interpretation:

```text
nearest active resistance must leave enough structural room to support >= 2R
```

This is not the same as blindly reducing room to 2% or any other fixed threshold.

## Fail-closed rules

The shadow rejects when:

- structural entry/invalidation geometry is unavailable;
- entry is already inside active resistance;
- a finite resistance exists but its room value is unavailable;
- room cannot support the current minimum reward:risk.

When the support/resistance engine explicitly reports open room with no active resistance, the room comparator passes and defers actual TP construction to the existing target engine. It does not invent TP1.

## Comparison labels

```text
PASS_BOTH
BLOCK_BOTH
WOULD_RESCUE_FIXED4
WOULD_REJECT_FIXED4
```

`WOULD_RESCUE_FIXED4` is only research evidence. It does not create READY.

## Relationship to final architecture

The desired final signal path remains:

```text
DETEKSI AWAL
  -> PEMANTAUAN
  -> ENTRY CANDIDATE
  -> ENTRY GEOMETRY / FINAL QUALIFICATION
  -> CANONICAL READY / SIGNAL ENTRY
```

Room belongs inside entry geometry/final qualification, alongside structural SL, reward:risk, support/resistance and anti-chase. It is not a Telegram presentation rule and is not an execution-size rule.

## Position sizing remains separate

Existing capital research remains downstream of READY:

```text
READY SIGNAL
  -> CAPITAL ALLOCATOR
  -> RISK SIZER
  -> LIQUIDITY / SLIPPAGE SIZER
  -> BINANCE FILTER NORMALIZER
  -> FINAL ORDER SIZE
```

The current research baseline is fixed position sizing with capital recycling (`$600` start, `$300` normal, `$140` fallback), while larger-capital work already proposes `min(capital_available, profile_cap, liquidity_cap, risk_cap)`. This room shadow does not mutate position sizing.

## Promotion requirements

Before any production change to `MIN_ROOM_PCT=4.0` or `PUMP_TP1_MIN_PCT=4.0`:

1. run the shadow on forward current-generation evidence;
2. separate `WOULD_RESCUE_FIXED4` and `WOULD_REJECT_FIXED4` cohorts;
3. evaluate TP1-first, direct-SL, MFE/MAE, expectancy and entry timing;
4. require no degradation of anti-chase, SMC, risk or structural invalidation;
5. define the production migration as a new versioned entry-geometry policy;
6. only then change canonical qualification.

The old 4% rule remains active until those gates are met.
