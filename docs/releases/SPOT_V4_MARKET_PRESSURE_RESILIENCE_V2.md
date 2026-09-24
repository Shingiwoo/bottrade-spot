# Spot V4 — Market Pressure Resilience V2

**Status:** IMPLEMENTATION CANDIDATE  
**Date:** 2026-09-24  
**Scope:** Unified BS Market Context research telemetry only

## Objective

Replace the old USDT.D opposition-oriented research question:

```text
market opposition -> should this signal be blocked?
```

with:

```text
market pressure -> how does this coin respond?
```

BTC and USDT.D are therefore not promoted as a blanket hard gate.

## V2 model

```text
BTC return + USDT.D trend
        ↓
market pressure by timeframe
        ↓
coin return + coin-vs-BTC relative strength
        ↓
coin response under pressure
        ↓
resilience / leadership class
```

Timeframes:

```text
5M  = PRIMARY / earliest response
15M = tactical confirmation
1H  = context confirmation
```

5M is intentionally added for earlier discrimination. It comes from the
existing 5M candle fetch already used by Market Context, so V2 adds no
per-symbol Binance request.

## Risk-off observation

A timeframe is described as `RISK_OFF` when:

```text
BTC return < 0
AND USDT.D trend = UP
```

The coin response is then classified from synchronized causal returns:

```text
RISING_AGAINST_PRESSURE
HOLDING_AGAINST_PRESSURE
DECLINING_LESS_THAN_BTC
TRACKING_BTC
UNDERPERFORMING_BTC
```

Research score weights:

```text
5M  = 50%
15M = 30%
1H  = 20%
```

These weights are descriptive/ranking hypotheses, not admission thresholds.

Result classes:

```text
COUNTER_MARKET_LEADER
DEFENSIVE_OUTPERFORMER
RELATIVE_OUTPERFORMER
MARKET_FOLLOWER
UNDERPERFORMER
NOT_TESTED_RISK_OFF
```

All raw BTC, USDT.D, coin return and coin-vs-BTC values are retained beside
the class so later evaluation is not dependent on labels alone.

## V1 closeout

Immediately before V2 implementation, V1 evidence was:

```text
observed_at             = 2026-09-24T07:13:52.818105Z
forward signals         = 74
causal eligible         = 73
terminal eligible       = 27
classes                 = ALIGNED 11 / IMMATURE 1 / MIXED 37 / NEUTRAL 25
automatic promotion     = false
```

V1 is frozen before its old 30-terminal promotion review. This is a semantic
replacement, not a failed promotion decision.

V2 uses a separate state root and first-run activation watermark:

```text
research/spot_v4_market_pressure_resilience_evidence_v2
historical_backfill = false
```

The old V1 evidence files remain untouched for audit history.

## Predeploy validation

```text
PYTHON_COMPILE                    = PASS
DETERMINISTIC_CLASSIFIER_ASSERTS = PASS

STAGED_LIVE_COPY:
opportunities                     = 69
context_complete                  = 69/69
5M relative-strength fields       = 69/69
market_pressure_resilience        = 69/69
hard_gate                         = false 69/69
primary_timeframe                 = 5m 69/69
production_state_mutation         = NO
```

The staged run used a copied USDT.D history and temporary state root.

## Safety

```text
HARD_GATE                 = NO
RANKING_HINT_ONLY         = YES
USED_FOR_DECISION         = NO
DECISION_AUTHORITY        = NONE
STRATEGY_MUTATION         = NO
PROFILE_MUTATION          = NO
ENTRY_MUTATION            = NO
QUALIFICATION_MUTATION    = NO
READY_MUTATION            = NO
TARGET_MUTATION           = NO
PAPER_MUTATION            = NO
TELEGRAM_MUTATION         = NO
BE_MUTATION               = NO
LIVE_ORDER_CHANGE         = NO
NEW_TIMER                 = NO
ADDITIONAL_SHADOW_WORKLOAD= NO
```

## Official exchange contract check

Binance Spot market-data documentation was rechecked before implementation.
Spot kline/candlestick data continues to support 5m, 15m and 1h intervals.
V2 does not add order endpoints or exchange execution behavior.

## Deployment gate

Production deployment must preserve exact Git/runtime blob parity for:

- causal Market Context;
- Unified Market Context;
- Unified BS runner;
- V2 evidence collector.

The first natural post-deploy cycle must show V2 Market Context output and a
fresh V2 no-backfill activation watermark before this release is closed.
