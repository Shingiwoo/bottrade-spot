# Capital Rotation V2 — B3 Spot Room / Resistance Authority

**Date:** 2026-10-08
**Scope:** Session 06 / PR B3 from PR #965
**Base main:** 5b423c74126cd7803429152acbd9ef543150d74c
**Decision authority:** NONE
**Execution effect:** NONE
**Production runtime mutation:** NO

## 1. Objective

Reuse current Spot SNR / Fast Qualification room evidence before considering any
new room calculation.

B3 must not create a second S/R engine and must not import Futures runtime code.

## 2. Source audit

Capital Rotation before B3 reads:

~~~text
Major-Mover Precursor
room.room_pct
room.blocked
~~~

Current VPS audit showed:

~~~text
Major-Mover rows          = 310
room_pct non-null         = 0
blocked=true              = 0
~~~

Therefore current Capital Rotation room coverage is effectively empty.

Fast Qualification already exposes:

~~~text
support_resistance.nearest_resistance_room_pct
support_resistance.nearest_resistance
support_resistance.fast_resistance_authority
support_resistance.fast_resistance_gate_pass
target_feasibility
~~~

At audit time Fast Qualification had 6 rows and all 6 had room, nearest
resistance, resistance authority, and target-feasibility evidence.

## 3. Adapter

New research-only adapter:

~~~text
SPOT_V4_CAPITAL_ROTATION_ROOM_ADAPTER_V1@1.0.0
~~~

Output:

~~~text
nearest_supply
major_htf_supply
room_pct
inside_active_resistance
resistance_gate_pass
resistance_authority_state
hard_block
open_room_no_active_resistance
target_feasibility_status
target_edge_pct
tp1_floor_pct
structural_risk_pct
room_distance_hard_gate
~~~

Source lineage remains visible.

## 4. Supply semantics

~~~text
nearest_supply
= exact Fast Qualification / SNR nearest_resistance zone
~~~

No recomputation occurs.

~~~text
major_htf_supply
= nearest_supply only when upstream timeframe is 4H-or-higher
~~~

A 15M or 1H nearest resistance is not relabeled as major HTF supply.

If a farther 4H supply exists but is not present in the current Fast
Qualification contract, B3 leaves major_htf_supply null. It does not scan for or
invent another zone.

## 5. Room score

No weight is changed.

Existing Capital Rotation rotation weight remains:

~~~text
room_score = 10 percent of Rotation Potential
~~~

Existing normalization scale is preserved:

~~~text
finite room_pct
→ clamp(room_pct / 20, 0..1) * 100
~~~

Additional explicit semantics:

~~~text
hard mature resistance
→ room_score = 0
→ INSIDE_MAJOR_SUPPLY penalty

explicit open room, no nearest/active resistance
→ room_score = 100

missing / stale / future
→ room_score = null
~~~

Room remains context; it is not universal BUY authority.

## 6. Freshness

B3 reuses:

~~~text
ROOM_SOURCE_MAX_AGE_SECONDS = 900
~~~

This is the existing Capital Rotation STALE_LIVE boundary, not a new threshold.

## 7. No fallback

When B3 room adapter evidence is unavailable:

~~~text
room_score = null
~~~

Capital Rotation does not silently fall back to Major-Mover room.

This prevents two room owners from disagreeing.

## 8. Move consumed

PR #965 requests Capital Rotation output to expose move_consumed_pct.

That metric already exists in:

~~~text
SPOT_V4_CAPITAL_ROTATION_SECTOR_MAP_V1
~~~

Its semantics are historical leader-relative move consumption. It is not a
resistance-room calculation.

B3 therefore only exposes the existing effective value at candidate level:

~~~text
move_consumed_pct
~~~

No new calculation is added.

## 9. Frozen same-input VPS A/B

Inputs were frozen under:

~~~text
/mnt/spot/ext/tmp/capital_rotation_b3_frozen_inputs_20261008
~~~

Evaluation boundary:

~~~text
2026-10-07T23:33:15Z
~~~

B2 baseline and B3 used the exact same frozen inputs.

Evidence:

~~~text
Fast Qualification room rows = 6
eligible candidate matches   = 4

baseline room_score non-null = 0
B3 room_score non-null       = 6 live rows

nearest_supply non-null      = 6
major_htf_supply non-null    = 2
hard_block rows              = 4

move_consumed_pct candidates = 389 / 390
~~~

State counts were identical:

~~~text
HYPER_ARMED       14
LAGGARD_WEAK      187
PRE_HYPER_WATCH   52
ROTATION_WATCH    123
SECOND_LEG_WATCH  14
~~~

Downstream counts were also identical:

~~~text
NO_DECISION    386
WAIT_RECLAIM     4
~~~

For eligible room rows, B3 changed only research score/penalty evidence. Mature
resistance rows received room_score=0 plus the existing supply penalty, without
changing their research state in this frozen snapshot.

## 10. major_htf_supply evidence

Frozen adapter rows included two exact 4H nearest-resistance zones:

~~~text
JUPUSDT   4H — outside eligible Capital Rotation candidate universe
PENGUUSDT 4H — eligible candidate
~~~

All other rows had lower-timeframe nearest resistance and therefore
major_htf_supply=null.

## 11. Binance verification

Official Binance Spot REST API documentation was rechecked on 2026-10-08.

Kline source contract remains:

~~~text
GET /api/v3/klines
IP weight = 2
limit max = 1000
5m / 15m / 1h supported
kline identity = open time
~~~

B3 adds no Binance request, no collector, and no Futures runtime dependency.

## 12. Validation

Targeted B3 / Capital Rotation suite:

~~~text
26 PASS
~~~

Broad Capital Rotation + Fast Qualification + Unified Market Context suite:

~~~text
142 PASS
1 SKIP
~~~

Existing NumPy/Pandas generic-timedelta warnings remain pre-existing test
fixture debt.

## 13. Schema changes

~~~text
Room Adapter                  NEW 1.0.0
Capital Rotation Live Context 1.3.0 -> 1.4.0
Capital Rotation Scoring      1.1.0 -> 1.2.0
~~~

## 14. Safety

~~~text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
PRODUCTION_RUNTIME_MUTATION=NO
~~~

## 15. Acceptance

- [x] Spot Fast Qualification / SNR reused.
- [x] No new room detector.
- [x] No Futures runtime dependency.
- [x] nearest_supply preserves exact upstream zone.
- [x] major_htf_supply only when upstream evidence supports it.
- [x] room_pct reaches Capital Rotation.
- [x] move_consumed_pct uses its existing sector-map owner.
- [x] Missing/stale/future remains null.
- [x] No Major-Mover room fallback.
- [x] No weight or state-threshold change.
- [x] Same-input state counts unchanged.
- [x] Same-input downstream counts unchanged.
- [x] Documentation updated.

**B3 verdict: PASS_SOURCE — ready for review/merge.**

Next bounded session: **B4 — adapt existing base / re-accumulation evidence.**
