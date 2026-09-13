# SPOT V4 MTF Target-Aware Entry Geometry V1

## Status

```text
MODEL = MTF_TARGET_AWARE_ENTRY_GEOMETRY_V1
BRIDGE = SPOT_V4_MTF_ENTRY_REQUALIFICATION_BRIDGE_V1
BRIDGE_SCHEMA = 1.1.0
SCOPE = MTF_LIFECYCLE_V2 ENTRY_CANDIDATE ONLY
LEGACY_FIXED4_GLOBAL_CHANGE = NO
LIVE_ORDER_CHANGE = NO
```

## Problem

The historical continuation contract coupled two independent constraints to the same fixed 4% number:

```text
MIN_ROOM_PCT = 4.0
PUMP_TP1_MIN_PCT = 4.0
```

That became inconsistent after MTF-V2 introduced earlier causal entry candidates and structural stops. A setup with 0.5% structural risk needs 1.0% reward for the existing 2R minimum, not an arbitrary 4% TP1. Conversely a setup with 3% risk needs at least 6% room; fixed 4% is too permissive.

## V1 policy

For a causally valid MTF-V2 `ENTRY_CANDIDATE` only:

```text
structural_risk_pct = (entry - invalid_below) / entry * 100
required_tp1_edge_pct = structural_risk_pct * 2R
TP1 = entry + (entry - invalid_below) * 2

finite room PASS
= nearest active resistance room >= required_tp1_edge_pct
```

If the support/resistance engine explicitly reports open room, the room check passes and TP1 remains the structural 2R target. If entry is inside active resistance, structural entry/SL geometry is missing, or finite room cannot support 2R, the target-aware policy fails closed.

## Safety gates preserved

The policy changes only TP1/room coupling for the MTF candidate path. It does not relax:

- persistent acceptance;
- support maturity;
- mode risk cap;
- structural stop safety;
- SMC direction;
- data freshness;
- anti-chase;
- symbol ownership;
- canonical READY ownership;
- live-order hard blocks.

Other research-plan failures are retained. `ROOM_NOT_OPEN` is the only historical plan failure removed when the target-aware room decision passes.

## Legacy room adapter

`SPOT_V4_GENERATION_REARM_V2` still exposes a legacy fixed-4% numeric room interface. To avoid a broad production migration, an MTF-only policy-equivalent adapter is used when target-aware geometry passes with actual finite room below 4%.

The adapter presents 4.0 to that legacy downstream numeric gate while preserving the real values in provenance:

```text
nearest_resistance_room_pct_actual
required_tp1_edge_pct
target_aware_room_policy
legacy_room_gate_adapter_used
```

This does **not** change the global fixed-4% constants and is never applied to non-MTF generations.

## Evidence that motivated the migration

The read-only `SPOT_V4_TARGET_AWARE_ROOM_SHADOW_V1` comparison showed that fixed 4% and risk-normalized room are not equivalent. The first bounded cohort contained both `WOULD_RESCUE_FIXED4` and `WOULD_REJECT_FIXED4` observations, proving that a single absolute percentage can be simultaneously too strict for tight-risk entries and too loose for wide-risk entries.

A follow-up coherent-TP1 audit also showed why room and TP1 must migrate atomically: changing room without changing the canonical +4% TP1 leaves internally inconsistent geometry.

## Target ladder

This migration changes the TP1 anchor for eligible MTF-V2 candidates. Existing dynamic target-ladder behavior remains downstream: TP1 is preserved as the canonical anchor and later structural/canonical levels and research extensions may populate TP2-TP10.

## Telegram lifecycle

No Telegram topic is added or changed:

```text
DETEKSI AWAL -> existing DETEKSI AWAL topic
PEMANTAUAN / ENTRY_CANDIDATE -> existing PEMANTAUAN topic
CANONICAL READY -> existing SIAP ENTRY topic
```

MTF entry geometry does not itself create a Signal Entry. Canonical READY remains the final authority.

## Forward evidence

Forward evaluation must separately track target-aware MTF candidates for:

- TP1-first;
- direct SL;
- MFE / MAE;
- room at candidate time;
- structural risk;
- anti-chase outcome;
- READY conversion;
- TP2+ continuation after the new TP1 anchor.
