# Spot V4 R1 Origin Strategy Preservation V1

Date: 2026-09-28

Status: **ACTIVE_FORWARD_SHADOW_NATURAL_CYCLE_PASS**

## Accepted implementation

```text
PR #450
merge/deploy SHA = b7bf02a8b1c5ddfe1acefaac54f5c8b2b49d786f
script SHA256 = 1b34f290e0ae0093643b5101e648d5db596f3210bacaebe2aed23c760ce682af
runtime hash parity = PASS
```

R1 preserves causal multi-label Strategy origin before Admission/lifecycle changes the later market state. It does not repeat or change the accepted SGT2/SGT3 root-cause result.

## Persisted contract

```text
origin_strategy_matches[]
origin_strategy_families[]
origin_strategy_first_seen_at
origin_strategy_last_valid_at
origin_strategy_evidence
origin_pattern_snapshot
origin_matrix_snapshot
selection_overlays.relative_strength_vs_btc
selection_overlays.flow
selection_overlays.liquidity
selection_overlays.market_regime
selection_overlays.btc_context
selection_overlays.usdt_d_context
source_snapshot_id
source_snapshot_sha256
closed_bar_cutoff
closed_bar_cutoffs_by_tf
future_source_read = false
outcome_source_read = false
```

Unavailable market-regime/USDT.D evidence remains explicitly unavailable and is never reconstructed from future data.

## Regression

```text
Given origin Strategy = BREAKOUT
and later entry-state Strategy = PULLBACK
Then origin Strategy remains BREAKOUT
and entry_state_strategy = PULLBACK
```

PASS.

## Validation

```text
R1 + SGT2 + SGT3 targeted = 19 / 19 PASS
broader Strategy/provenance suite = 78 / 78 PASS
Phase-B H6 rows = 2,140
origin preserved = 2,140
PULLBACK with expansion origin = 1,311
origin overwrite failures = 0
FINAL = PASS_R1_PHASE_B_REPLAY_PARITY
```

Historical 2,140 rows remain replay/design evidence only and do not count as forward promotion wins.

Forward pilot used exact Fresh Rotation snapshot SHA256 `a118cdc4ac229dd99e6d6532770d9285f7f37ece956c5a5c02b6a7e8198a2d5d`, 49 symbols, and matched SGT-3 current full-match state exactly. Reprocessing the identical snapshot returned `NOOP_SAME_SOURCE_SNAPSHOT`.

## Runtime

```text
source:
/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_r1_origin_strategy_preservation_v1.py

state:
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_r1_origin_strategy_preservation_v1

receipt:
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_r1_origin_strategy_preservation_v1/R1_DEPLOYMENT_RECEIPT.txt
```

Scheduler is installed under the SentinelX user every five minutes with `flock`. Exact deploy first cycle passed. A natural scheduler tick was then observed as `NOOP_SAME_SOURCE_SNAPSHOT`, confirming autonomous scheduling and idempotency on an unchanged source snapshot.

## Safety

```text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
PRODUCTION_MUTATION=false
STRATEGY_MUTATION=false
PROFILE_MUTATION=false
READY_MUTATION=false
PAPER_MUTATION=false
TELEGRAM_MUTATION=false
BE_MUTATION=false
LIVE_ORDER_CHANGE=false
SERVICE_RESTART=false
```

## Next exact task

```text
R2_EXACT_LINEAGE_BRIDGE_V1
IMPLEMENT_R2_EXACT_LINEAGE_BRIDGE_V1_NO_PRODUCTION_MUTATION
```

R2 exact lineage: `origin_event_id -> opportunity_id -> generation_id -> market_context_id -> entry_plan_id -> signal_id`. Symbol-only/future/outcome-based joins are forbidden.

Promotion gate remains frozen: >=30 decisive exact-plan outcomes/cell, TP1_FIRST >=65%, no historical rows as forward wins, separate production change control.
