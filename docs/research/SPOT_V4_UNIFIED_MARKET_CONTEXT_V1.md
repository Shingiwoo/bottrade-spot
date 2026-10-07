# SPOT V4 — Unified Market Context V1

Status: **PHASE 2 IMPLEMENTATION / RESEARCH-ONLY**

## Scope

Phase 2 consumes the frozen Phase-1 contract:

```text
SPOT_V4_UNIFIED_OPPORTUNITY_V1
        ↓
SPOT_V4_UNIFIED_MARKET_CONTEXT_V1
```

Phase 2 may attach causal market observations to an existing `opportunity_id`.
It may not create or rewrite the opportunity identity, source provenance,
strategy, entry, qualification, READY, paper signal, Telegram output, BE
handoff or live order behavior.

## Identity invariants

```text
opportunity_id before Phase 2
=
opportunity_id after Phase 2
```

The Phase-2 `market_context_id` is a snapshot identity only. It never replaces
or mutates `opportunity_id`.

## Causal inputs

Each cycle uses one observation boundary and only closed market data at or
before that boundary:

- Binance Spot BTCUSDT closed candles;
- Binance Spot coin closed candles;
- causal USDT.D history sample at or before the same boundary;
- 15m / 1h / 4h / 24h returns;
- EMA13 distance telemetry;
- distance from recent 1h / 4h high;
- coin-vs-BTC relative strength;
- BTC 1h volatility;
- existing descriptive BTC stress state;
- existing descriptive macro regime.

The implementation reuses the existing
`screener_v33.spot_v4.causal_market_context_v1` feature semantics.

Binance Spot market-data reference:
`GET /api/v3/klines`, where klines are keyed by open time and include close
time. The project client removes every candle whose close time is after the
requested as-of boundary.

## Phase-2 output

`latest.json` contains one current context row per current Unified
Opportunity.

Important fields:

```text
market_context_id
opportunity_id
symbol
source_class
sources
source_opportunity_evaluated_at
observed_at

btc
usdt_d
coin_context
relative_strength
macro_regime

context_complete
causal_boundary_verified
source_cutoffs

decision_authority = NONE
execution_effect = NONE
```

## Event ledger

Only material state changes append events:

```text
MARKET_CONTEXT_INITIALIZED
MARKET_CONTEXT_STATE_CHANGED
```

Numeric jitter alone does not append a new event.

Material state currently means changes to:

- macro regime;
- BTC stress state;
- USDT.D availability;
- sign-based 1h relative-strength state;
- context completeness;
- context error state.

## Scheduler integration

No new systemd timer is added.

The existing Strategy Matrix research timer remains the scheduling owner:

```text
spot-v4-strategy-matrix-shadow-v1.timer
        ↓
Strategy Matrix cycle
        ↓
Phase 1 Unified Opportunity sidecar
        ↓ same-cycle PASS only
Phase 2 Unified Market Context sidecar
```

Both Phase 1 and Phase 2 are fail-open research sidecars. A Phase-2 failure
cannot turn the existing Strategy Matrix service into a trading/execution
failure.

## Performance design

The current runtime client uses a shared 18 request/second limiter and
thread-local HTTP sessions.

Phase 2 calculates BTC once per cycle, then performs a bounded parallel cache
warm-up for the current opportunity symbols. The shared client limiter remains
authoritative, so concurrency hides network latency without bypassing the
request-rate policy.

Staging smoke on 70 current Unified Opportunities:

```text
opportunities        = 70
context_complete     = 70
context_incomplete   = 0
runtime_seconds      ≈ 8.6
first-cycle events   = 70 initialized
second-cycle events  = 0
```

## Safety boundary

```text
OPPORTUNITY_MUTATION = NO
PROVENANCE_MUTATION  = NO
STRATEGY_MUTATION    = NO
READY_MUTATION       = NO
PAPER_MUTATION       = NO
TELEGRAM_MUTATION    = NO
BE_MUTATION          = NO
LIVE_ORDER_CHANGE    = NO
DECISION_AUTHORITY   = NONE
EXECUTION_EFFECT     = NONE
```

## Tests

Targeted staging coverage includes:

- Unified Market Context V1;
- Phase-1 Unified Opportunity regression;
- existing Causal Market Context V1 regression;
- future-source rejection/incomplete behavior;
- upstream freshness and identity corruption checks;
- material-change-only event ledger semantics.

The implementation is not a strategy or qualification policy. Phase 3 may
consume this context only after its own contract and validation.

## 2026-10-08 — A3 causal multi-horizon RS projection

Phase 2 extends its existing closed-candle feature set without introducing a
new collector or additional Binance request family.

Schema versions:

~~~text
SPOT_V4_CAUSAL_MARKET_CONTEXT_V1  1.2.0 -> 1.3.0
SPOT_V4_UNIFIED_MARKET_CONTEXT_V1 1.6.0 -> 1.7.0
~~~

The existing per-symbol 15M kline request is widened from 60 to 120 bars. This
provides enough closed history for a causal 24H return while preserving the
same /api/v3/klines endpoint and request count. Existing 5M history provides
current and previous 4H returns.

Relative-strength telemetry now includes:

~~~text
coin_vs_btc_15m_pct_points
coin_vs_btc_1h_pct_points
coin_vs_btc_4h_pct_points
coin_vs_btc_24h_pct_points
rs_slope_15m_pp
rs_slope_1h_pp
rs_slope_4h_pp
relative_strength_multi_horizon_complete
~~~

relative_strength_complete keeps its prior 15M/1H/4H semantics so this
additive telemetry does not tighten the existing Phase-2 context gate.
Missing new fields remain null.

No opportunity, strategy, READY, Paper, Telegram, BE, or live-order authority
is added.
