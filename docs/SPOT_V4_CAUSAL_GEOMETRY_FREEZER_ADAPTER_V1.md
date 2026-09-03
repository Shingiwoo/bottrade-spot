# SPOT V4 Causal Geometry Freezer Adapter V1

## Status

Research-only shadow adapter. `execution_effect=NONE`.

This layer provides immutable, exact-detection geometry to `SPOT_V4_ENTRY_PLANNER_PERSISTENT_EPISODE_SHADOW_V1`. It does not create READY signals, Telegram messages, paper orders, or live orders.

## Problem addressed

Strategy Matrix and Entry Planner already have point-in-time detection and entry-policy logic, but Early Entry registrations do not contain a complete structural invalidation + target ladder. Existing Target Intelligence snapshots are tied to accepted paper generations, so joining them by symbol or by a later generation can introduce lookahead and strategy leakage.

V1 therefore reconstructs geometry independently from historical Binance candles explicitly bounded to the original detection timestamp.

## Causality contract

For each forward detection admitted after adapter activation:

1. Bind by exact `detection_id`.
2. Evaluate Strategy Matrix from Early Entry registration + exact Macro registration.
3. Fetch historical closed candles with `as_of = detection_executable_fill_at`.
4. Drop any candle whose `close_time` is later than the detection cutoff.
5. Freeze one immutable detection snapshot with `by_matrix_cell` geometry.
6. Reject any future-timestamp frame with `LOOKAHEAD_BLOCKED:<timeframe>`.
7. Never read Early Entry `current/` outcome fields for geometry selection.

The adapter performs historical market-data fetches after detection, but the query is time-bounded to candles that were already closed at or before detection. It never fetches current price for geometry.

## Existing owners reused

No S/R or target engine is reimplemented.

- Support / resistance owner:
  `screener_v33.support_resistance.extract_support_resistance`
- Structural invalidation + canonical target owner:
  `screener_v33.indicators.structural_trade_reference`
- Entry-reference owner:
  `screener_v33.spot_v4.entry_planner_shadow.build_entry_plan`

Non-structural `FIXED_PERCENT_FALLBACK` invalidation is explicitly blocked by this adapter.

## Geometry-owner mode mapping

This mapping selects an existing risk/target geometry owner; it is **not** a claim that two strategies are equivalent.

- `FAST_BREAKOUT -> BREAKOUT`
- `MEDIUM_BREAKOUT -> BREAKOUT`
- `SWING_BREAKOUT -> BREAKOUT`
- `MEDIUM_PULLBACK -> PULLBACK`
- `SWING_PULLBACK -> PULLBACK`
- `FAST_MOMENTUM -> INITIAL_IMPULSE_15M`
- `SWING_REVERSAL_RECLAIM -> CONTINUATION_RECLAIM`

Cells with no supported Entry Planner policy or no geometry-owner mapping fail closed.

## Owner policy blockers

A geometry snapshot is passed to Entry Planner only when the existing structural owner reports a complete plan. Examples of blockers retained as evidence include:

- `NEAREST_RESISTANCE_ROOM_BELOW_MIN`
- `RISK_EXCEEDS_MODE_MAX`
- `TP1_FLOOR_EXCEEDS_MODE_CAP`
- `REWARD_RISK_BELOW_MIN`

The adapter does not override these limits to increase plan volume.

## Snapshot schema

Top-level snapshot:

- `detection_id`
- `symbol`
- `observed_at`
- `market_cutoff_at`
- `immutable_snapshot=true`
- `by_matrix_cell`
- `snapshot_sha256`

Each ready cell contains:

- `matrix_cell`
- `entry_type`
- `geometry_owner_mode`
- `entry_reference`
- `entry_reference_source`
- `support_resistance`
- `execution_invalid`
- `invalidation_source`
- `targets`
- `room_state`
- `remaining_room_pct`
- `latest_closed_at_by_timeframe`
- `status`
- `evidence_missing`
- `snapshot_sha256`

`early_failure_invalid` and `thesis_invalid` remain null in V1 unless a distinct existing owner is bound later; they are not silently copied from the execution stop.

## Planner integration

The Entry Planner runner reads by default:

`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_causal_geometry_freezer_adapter_v1/snapshots`

It accepts a cell only if:

- the detection snapshot is immutable;
- the exact matrix cell exists;
- cell status is `READY_FOR_PLANNER`.

Partial or policy-blocked cell geometry is ignored for executable shadow planning and remains evidence only.

## Activation / no-backfill

The first adapter invocation creates:

- `activation.json`
- `latest_summary.json`

with `status=ACTIVATED_NO_BACKFILL`.

No registration at or before the adapter activation watermark is frozen into the new geometry cohort.

## Safety contract

Always false/no:

- `production_mutation`
- `strategy_mutation`
- `ready_mutation`
- `telegram_mutation`
- `paper_mutation`
- `live_order_change`
- `selection_uses_outcome`
- `historical_backfill`
- current-market geometry fetch

Market access is read-only and limited to Binance historical candles at or before each detection timestamp.
