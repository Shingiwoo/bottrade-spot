# Spot V4 Strategy Matrix Promotion Arbitrator V1 — Controlled Deployment

Date: 2026-09-10

## Scope

This receipt closes P2.1–P2.3 for the Strategy Matrix partial-promotion program. The component remains a research observer only and has no canonical READY or execution authority.

## Source provenance

- Repository: `Shingiwoo/bottrade-spot`
- Branch: `research/spot-v4-strategy-matrix-promotion-arbitrator-v1`
- Deployment source HEAD: `131967c709657a41097445066b6ca40f6ebb45f9`
- Observer Git blob: `3c6dfd48bd572dabdd86680ef481b2ce0a685bc8`
- Runtime SHA-256: `f89f361f6617e96ada90d2b410b3554c4e0e5882247aac8686ca96b7eefac5f0`
- Runtime Git blob: `3c6dfd48bd572dabdd86680ef481b2ce0a685bc8`
- Git ↔ runtime blob parity: `PASS`

Runtime source:

`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_strategy_matrix_promotion_arbitrator_v1/observer.py`

## Autonomous observer

Installed in the existing user crontab with a five-minute cadence and `flock` collision guard:

```text
*/5 * * * * /bin/sleep 55; /usr/bin/flock -n /tmp/spot-v4-strategy-matrix-promotion-arbitrator-v1.lock /usr/bin/python3 /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_strategy_matrix_promotion_arbitrator_v1/observer.py >> /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_strategy_matrix_promotion_arbitrator_v1/scheduler.log 2>&1 # SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V1
```

A manual post-install cycle passed after scheduler installation.

## Runtime acceptance snapshot

```text
MODEL=SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V1
INTEGRITY=PASS
EXECUTION_EFFECT=NONE
READY_ALLOWED=FALSE
ROUTE_COUNT=1
ROUTE_STATE_COUNTS={"LANE_CONFLICT_SHADOW": 1}
```

Natural active case at acceptance time:

```text
symbol=TFUELUSDT
matched_cells=[FAST_MOMENTUM, MEDIUM_MOMENTUM]
primary_cell=null
conflict_state=LANE_CONFLICT_SHADOW
promotable=false
ready_allowed=false
execution_effect=NONE
```

This confirms the arbitrator fails closed when one strategy family appears in more than one lane rather than inventing a FAST/MEDIUM priority.

## Runtime receipt

`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_strategy_matrix_promotion_arbitrator_v1/deploy.receipt.20260910T090836Z.txt`

Latest symlink:

`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_strategy_matrix_promotion_arbitrator_v1/deploy.receipt.latest.txt`

## Safety invariants

```text
PRODUCTION_MUTATION=NO
STRATEGY_MUTATION=NO
READY_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
OUTCOME_USED_FOR_ARBITRATION=NO
```

## Program status

```text
P1 Promotion Registry       PASS
P2 Strategy Arbitrator      PASS
P2.1 Git ↔ runtime parity   PASS
P2.2 autonomous observer    PASS
P2.3 deployment receipt     PASS
P2.4 PR / merge main        PENDING

P3 Causal Provenance Gate   NEXT
P4 15M/1H Entry Timing + Entry Planner
P5 Rise Profile mapping
P6 Final Qualification
P7 Profile-Specific Exit
P8 Paired PROD Shadow
P9 Partial PROD Cutover
```

No P3+ component receives canonical READY authority merely because P1/P2 passed.