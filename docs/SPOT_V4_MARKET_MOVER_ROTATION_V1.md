# SPOT V4 — Market Mover Rotation V1

**Status:** DEPLOYED / PRODUCTION ACTIVATION PASS  
**Date:** 2026-09-24  
**Model:** `SPOT_V4_MARKET_MOVER_ROTATION_V1`

## Purpose

Add Binance-style gainer/loser awareness to Unified BS Discovery without
creating a new strategy, timer, READY owner, or execution path.

The feature answers:

```text
Which liquid USDT symbols are the current 24h gainers/losers?
Which symbols moved materially in rank since the prior Fresh Rotation refresh?
```

It does **not** answer whether a symbol is tradable.

## Placement

```text
BINANCE SPOT PUBLIC TICKER
        ↓
MARKET MOVER ROTATION V1
24h gainer / loser rank
rank velocity / new entrant state
        │
        │ observational only
        ▼
FRESH ROTATION / UNIFIED DISCOVERY
        ↓
UNIFIED OPPORTUNITY
        ↓
existing BS pipeline
```

There is no new service or competing scheduler. The mover board is emitted by
the existing BS-owned Fresh Rotation scanner and refreshed by the existing
Unified BS cycle.

## Why it is computed before Fresh Rotation anti-chase admission

A market mover and an admissible pre-expansion candidate are different facts.

Example:

```text
symbol = +25% 24h
→ should appear in GAINERS telemetry
→ may still be rejected from Fresh Rotation by CHANGE24_GT_10PCT
→ must not become READY merely because it is a top gainer
```

This preserves anti-chase behavior while allowing BS to observe sudden market
leadership.

## Data contract

Fresh Rotation snapshot schema advances to `1.4.0` while its model identity
remains backward-compatible:

```text
FRESH_ROTATION_TOP10_V1_2
```

New payload:

```text
market_movers:
  model = SPOT_V4_MARKET_MOVER_ROTATION_V1
  schema_version = 1.0.0
  source = BINANCE_SPOT_PUBLIC_24H_TICKER
  window = 24H_ROLLING

  gainers[]
  losers[]
  rank_index{}
```

Per symbol:

```text
price
change_24h_pct
quote_volume_24h

gainer_rank
loser_rank
prior_gainer_rank
prior_loser_rank
gainer_rank_delta
loser_rank_delta

gainer_state
loser_state
```

Rank delta:

```text
OLD_RANK - NEW_RANK

positive = strengthened
negative = weakened
```

State examples:

```text
NEW_GAINER
GAINER_ACCELERATING
GAINER_STABLE
GAINER_DECELERATING

NEW_LOSER
LOSER_ACCELERATING
LOSER_STABLE
LOSER_DECELERATING
```

The first post-activation snapshot is a bootstrap baseline. Rank velocity is
available from subsequent persisted snapshots.

## Authority / safety

```text
decision_authority = NONE
execution_effect   = NONE
changes_admission  = false
changes_score      = false
ready_mutation     = false
strategy_mutation  = false
be_mutation        = false
live_order_change  = false
```

Unified Opportunity may preserve mover fields under Fresh Rotation source
provenance with `market_mover_observational_only=true`.

There is no score fusion and no overlap bonus.

## Binance reference

Official Binance Spot WebSocket Market Streams were rechecked on 2026-09-24.

Binance currently exposes:

- all-market rolling-window statistics through
  `!ticker_{windowSize}@arr`;
- supported rolling windows `1h`, `4h`, and `1d`;
- update speed approximately 1000 ms;
- all-market 24h mini ticker through `!miniTicker@arr`.

Reference:

```text
https://developers.binance.com/docs/binance-spot-api-docs/web-socket-streams
```

V1 deliberately reuses the existing canonical Spot ticker snapshot instead of
adding a new always-on WebSocket daemon. A future version may add 1h/4h/1d
streaming evidence under a separately reviewed contract.

## Pre-deploy validation

Branch base:

```text
a77150e75b4585f0b4d5e2d711082246cdd8b66a
```

Implementation PR:

```text
PR = #291
```

Scanner source blob after implementation:

```text
4e1e689faac2f1d54b132cdf0a4233c7370cc1d5
```

Validation:

```text
Python compile                         = PASS
Market Mover targeted                 = 4/4 PASS
Fresh Rotation refresh targeted       = 5/5 PASS
Unified Opportunity no-arg regression = 13/13 PASS
Live Binance Spot smoke               = PASS
```

Live smoke snapshot:

```text
eligible liquid crypto-only USDT = 282
Fresh Rotation Top-10            = 10
Fresh snapshot schema            = 1.4.0

market_mover_changes_admission = false
market_mover_changes_score     = false
```

The smoke run wrote only to temporary files and did not mutate canonical
runtime state.

## Pre-deploy live examples

Observed during the temporary smoke run only; these are **not trading signals**.

```text
GAINERS
BROCCOLI714USDT +43.17%
NOMUSDT         +39.81%
LSKUSDT         +28.53%
LTCUSDT         +25.25%
ONDOUSDT        +25.00%

LOSERS
ONEUSDT         -17.18%
MUBARAKUSDT     -11.38%
SAGAUSDT        -10.99%
GPSUSDT          -8.20%
MARSCOINUSDT     -8.08%
```

## Deployment boundary

Production deployment must preserve:

```text
Unified BS scheduler ownership
no new timer
no new strategy
no READY authority change
no BE change
no live-order change
forward-only rank baseline
existing opportunity identity unchanged
```


## Production activation closeout

```text
FINAL_STATUS                    = PASS_PRODUCTION_ACTIVATION
IMPLEMENTATION_PR               = 291
DEPLOY_SHA                      = 4b6decd8cbf326b1e6ae2949af482997db7396b6
RUNTIME_BLOB_PARITY             = 3/3 PASS
RUNTIME_SYNTAX                  = 3/3 PASS
SERVICE_RESTART                 = NO
ROOT_REQUIRED                   = NO

FORCED_FRESH_ROTATION_REFRESH   = PASS
FRESH_ROTATION_SCHEMA           = 1.4.0
FRESH_ROTATION_TOP_N            = 10
CANDIDATE_POOL_N                = 51

MARKET_MOVER_MODEL              = SPOT_V4_MARKET_MOVER_ROTATION_V1
MARKET_MOVER_SCHEMA             = 1.0.0
MARKET_MOVER_BOOTSTRAP          = true
MARKET_MOVER_ELIGIBLE           = 276
MARKET_MOVER_CHANGES_ADMISSION  = false
MARKET_MOVER_CHANGES_SCORE      = false

NATURAL_OPPORTUNITY_AT          = 2026-09-24T16:09:15.280900+00:00
NATURAL_OPPORTUNITY_UNION       = 70
NATURAL_FRESH_TOP10             = 10
NATURAL_MOVER_ANNOTATIONS       = 10
```

Production receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_MARKET_MOVER_ROTATION_V1.deploy.receipt.txt
```

The first deployed mover snapshot is intentionally the forward bootstrap.
NEW/ACCELERATING/DECELERATING rank-velocity evidence begins from later refreshes
that have this bootstrap as their causal prior snapshot.
