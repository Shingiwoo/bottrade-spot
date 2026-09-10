# Spot V4 Strategy Matrix Promotion + Arbitrator V1

## Purpose

This is a research-only promotion registry and conservative arbitration layer over the existing `SPOT_V4_STRATEGY_MATRIX_SHADOW_V1` evidence stream.

It answers two questions without changing canonical signal production:

1. Which Strategy Matrix cells have enough forward evidence to be considered promotion candidates?
2. When multiple cells match the same candidate, is there one unambiguous strategy owner?

It does **not** create or mutate canonical READY, strategy execution, paper positions, Telegram messages, or live Binance orders.

## Frozen promotion registry — 2026-09-10 review

`PROMOTION_CANDIDATE`:

- `FAST_MOMENTUM`
- `MEDIUM_MOMENTUM`
- `MEDIUM_TREND_FOLLOWING`
- `SWING_MOMENTUM`

`VALIDATION`:

- `FAST_PULLBACK`
- `MEDIUM_PULLBACK`
- `SWING_PULLBACK`
- `SWING_TREND_FOLLOWING`

`WAIT_SAMPLE`:

- `FAST_BREAKOUT`
- `MEDIUM_BREAKOUT`
- `SWING_BREAKOUT`

`EVIDENCE_MISSING`:

- `FAST_REVERSAL_EXHAUSTION`
- `MEDIUM_REVERSAL_EXHAUSTION`
- `SWING_REVERSAL_RECLAIM`

This registry is intentionally static. Forward outcomes do not dynamically rewrite promotion status or arbitration decisions.

## Forward evidence basis

The review used post-cutover, unseen observations since the Strategy Matrix runtime deployment on 2026-09-03. At review time the terminal forward denominator was 139 observations across 132 unique symbols. The BUY_ALL control reached +4% on 42/139 (30.22%).

Representative promotion-candidate +4% hit rates on the same forward-only terminal cohort were:

- `FAST_MOMENTUM`: 15/28 = 53.57%
- `MEDIUM_MOMENTUM`: 19/40 = 47.50%
- `MEDIUM_TREND_FOLLOWING`: 13/29 = 44.83%
- `SWING_MOMENTUM`: 13/28 = 46.43%

These are movement hit rates from the point-in-time detection cohort, **not trading win rate** and not permission to issue READY.

## Source contract

The observer accepts only a safe Strategy Matrix summary:

- `model = SPOT_V4_STRATEGY_MATRIX_SHADOW_V1`
- `schema_version = 1.0.0`
- `execution_effect = NONE`
- `production_mutation = false`
- `strategy_mutation = false`
- `ready_mutation = false`
- `telegram_mutation = false`
- `live_order_change = false`
- `selection_uses_outcome = false`
- outcome feedback must remain `FORBIDDEN` when present

Any violation fails closed and produces no routes.

## Arbitration contract

Only cells marked `PROMOTION_CANDIDATE` may become a reviewable primary owner.

Rules:

1. No promotion-candidate match -> `NO_PROMOTABLE_MATCH`.
2. One promotion-candidate match -> reviewable primary lane/strategy.
3. Same strategy family in multiple lanes -> `LANE_CONFLICT_SHADOW`; no primary owner.
4. Multiple promotion-candidate strategy families -> `STRATEGY_CONFLICT_SHADOW`; no primary owner.
5. Unknown matrix cells -> `UNKNOWN_CELL_CONFLICT`; fail closed.
6. Validation, wait-sample, and evidence-missing cells can never become primary owners.
7. Outcomes are structurally absent from `arbitrate()` and cannot influence ownership.

The conservative lane-conflict rule is deliberate. For example, `FAST_MOMENTUM + MEDIUM_MOMENTUM` does not invent a lane priority before that priority has separate evidence.

## Runtime output

Recommended state file:

`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_strategy_matrix_promotion_arbitrator_v1/latest.json`

Each route may contain:

- `detection_id`
- `symbol`
- `matched_cells`
- `primary_cell`
- `primary_lane`
- `primary_strategy`
- `secondary_matches`
- `conflict_state`
- `arbitration_reason`
- `confidence`
- `promotable`

`promotable=true` means **eligible for downstream shadow review only**.

## Safety invariants

- `EXECUTION_EFFECT=NONE`
- `READY_ALLOWED=false`
- `PRODUCTION_MUTATION=NO`
- `STRATEGY_MUTATION=NO`
- `READY_MUTATION=NO`
- `TELEGRAM_MUTATION=NO`
- `LIVE_ORDER_CHANGE=NO`

## Next gate

This component is P1/P2 of the Strategy Matrix partial-promotion plan. It must feed a later paired production-shadow path with causal provenance and Entry Planner evidence before any cell can become a canonical READY source.
