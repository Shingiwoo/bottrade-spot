# SPOT V4 Resistance Break → Retest/Hold → Room Rearm V1

## Purpose

This is a **read-only research forensic** built from the exact primary cohort validated by `SPOT_V4_PROMOTION_BOTTLENECK_FORENSIC_V3_R2`.

The preceding room-semantics replay established that lowering room from 4% to 3% or 2% does not rescue the primary false-negative cohort, and that most accepted primary generations are genuinely inside or immediately below active resistance. Therefore this study does **not** relax room. Instead it tests the narrower causal hypothesis:

> A room-blocked high-mover can become valid later if the exact blocking resistance is first broken with closed-candle confirmation, accepted as former resistance / new support, and canonical room to the next active resistance is then recomputed at the unchanged 4% minimum.

No production READY, PAPER, live-order, FAIR, risk, SMC, anti-chase, or threshold behavior is changed.

## Frozen policy

- Active room minimum: **4.0%**.
- Canonical S/R timeframes remain `5m`, `15m`, `1h`, `4h`.
- `6h`, `8h`, `12h`, `1d`, `1w` remain diagnostic context only.
- Existing `SNR_BREAK_BUFFER_ATR_MULT` is reused for resistance-break confirmation.
- Existing `MAIN_CONTINUATION_HOLD_MIN` is reused as the persistent 5m hold count.
- No new production threshold is introduced.

## Cohort identity

Primary symbols remain:

- `TUTUSDT`
- `REDUSDT`
- `LAUSDT`
- `XAIUSDT`

The script loads the pinned R2 JSON and requires `primary_identity_integrity_pass=true`. It analyzes only R2 current-path generations with `acceptance_found=true` and keeps the exact R2 first-+4% boundary.

## Point-in-time method

For each accepted generation:

1. Recompute canonical `5m/15m/1h/4h` S/R at `accepted_at` using only candles closed by that timestamp.
2. Freeze the nearest active resistance zone that causes room to fail.
3. Freeze the point-in-time structural invalidation when available.
4. Track the frozen resistance forward without using future outcome to select a candidate.
5. A resistance break is valid only when a candle on the **resistance zone's own timeframe** closes above:

   `zone_top + existing ATR breakout buffer`

6. After the break, require one of:
   - a closed 5m retest intersecting the former resistance band and closing above its top; or
   - the existing `MAIN_CONTINUATION_HOLD_MIN` consecutive closed 5m bars above the former resistance top.
7. Recompute canonical room at that acceptance timestamp.
8. A `room_rearm_candidate` exists only if the unchanged canonical room gate passes at 4%.

This is a **room-lifecycle candidate**, not a claim that full READY should be created. Trigger, risk, SMC, support maturity, anti-chase, and other execution gates are not claimed to have been fully recomputed by this V1 artifact.

## Two time windows

The replay distinguishes two causal windows:

### Same-generation window

Ends at the earliest of:

- next generation trigger;
- exact first +4% milestone;
- structural invalidation, when available.

This answers whether the same generation could have recovered without rolling into a new structure.

### Lineage window

Ends at the earliest of:

- exact first +4% milestone;
- structural invalidation, when available.

A next-generation trigger does **not** terminate the lineage window. This prevents a structurally valid break/retest after generation roll from being discarded merely because the detector emitted another generation.

The report labels each candidate as either:

- `SAME_GENERATION`
- `LINEAGE_AFTER_GENERATION_ROLL`

## Resistance identity

Production zone IDs contain rolling frame indices, so a literal `zone_id` is not assumed stable across later rolling-window rebuilds. For diagnostic reconciliation, V1 matches a frozen resistance using:

- direction;
- base-price proximity;
- `origin_at` or `available_at` timestamp.

The actual break test is independent of this later identity reconciliation: it uses the frozen zone top plus the existing ATR break buffer.

## Outcome proxy

If a room-rearm candidate exists, V1 computes a bounded research outcome:

- `TARGET4_FIRST`
- `INVALIDATION_FIRST`
- `AMBIGUOUS_SAME_5M_BAR`
- `NO_EVENT_WITHIN_HORIZON`
- `STRUCTURAL_INVALIDATION_UNAVAILABLE`

The target is exactly +4% from the rearm entry reference and the stop boundary is the rearm-time structural invalidation.

**This is not canonical TP1.** The report explicitly records `canonical_tp1=false`. Candidate selection is chronological and does not use this future outcome.

## HTF context

For a valid room-rearm candidate the script also snapshots resistance context from:

- `6h`
- `8h`
- `12h`
- `1d`
- `1w`

All have `gate_effect=NONE`.

This keeps the earlier finding testable without promoting redundant 6H/8H or slow 1W structure into the execution room gate.

## Required interpretation

A promising result requires evidence in this order:

1. exact blocking resistance breaks before first +4% / invalidation;
2. retest or persistent 5m hold occurs;
3. canonical room to the next resistance passes 4%;
4. earliest candidate per symbol is selected before looking at outcome;
5. the bounded +4% vs structural-invalidation outcome is not dominated by invalidation-first cases.

If no room-rearm candidates appear, lowering room is still not justified. The correct conclusion is that resistance-break lifecycle alone does not explain the missed primary moves.

If candidates do appear, the next step is a **full execution-gate replay at the candidate timestamp** before any production change: trigger, support maturity, risk geometry, stop safety, SMC, anti-chase, market guard, and data freshness must all be recomputed.

## Safety contract

The artifact must report:

- `read_only=true`
- `execution_effect=NONE`
- `production_gate_change=NO`
- `threshold_change=NO`
- `active_room_min_pct=4.0`
- `canonical_ready_created=false`
- `full_ready_claimed=false`
- `candidate_selection_uses_future_outcome=false`
- `ordered_outcome_is_canonical_tp1=false`
- `closed_candle_only=true`
- `no_lookahead=true`
