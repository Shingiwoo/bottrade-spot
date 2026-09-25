# SPOT V4 — A2 Multi-Horizon Outcome Dataset V1

Date: 2026-09-25

Status: **IMPLEMENTED / RESEARCH_ONLY / PRE_DEPLOY**

Parent semantic contract:

```text
A1 = SPOT_V4_ANALYTICAL_HORIZON_CONTRACT
```

## Purpose

A2 creates the ground-truth market-path dataset needed to test the new
FAST/MEDIUM/SWING analytical horizons without allowing the current
`FULL_TP1_V1` PAPER exit to truncate observed movement.

## Causal anchor

One A2 row requires:

```text
Canonical READY
+ exact signal_id
+ opportunity_id
+ generation_id
+ plan_hash
+ decision/ready_at
+ immutable entry_reference
+ canonical Lane
```

No later outcome field is used to construct that anchor.

Current historical rows with `lane=null` are intentionally excluded. A2 does
not backfill Lane from later price movement.

## Market-path source

Primary forward source:

```text
Binance Spot public klines
interval = 1m
closed bars only
```

The candle containing a non-boundary READY timestamp is excluded; measurement
starts from the first full 1m candle after the decision.

This prevents using price movement that occurred before the frozen decision
timestamp.

## Horizons

```text
1h
3h
6h
12h
24h
48h
72h
5d
7d
```

For each horizon A2 records:

```text
MFE
MAE
close return
high/low/close
bar coverage
maturity/completeness state
```

## Threshold timing

```text
+4%
+10%
+20%
+30%
+50%
+80%
+100%
+150%
+300%
+500%
```

A threshold is HIT when a closed 1m bar's high reaches the price level.
`time_to_hit_bar_close_min` uses that bar's close time, so timing precision is
bounded by one minute and does not imply intrabar tick ordering.

## Exit-policy independence

Forbidden as A2 ground truth:

```text
PAPER fill_price
PAPER MFE/MAE
highest_tp_hit
invalid_at
pre-TP1 exit
FULL_TP1 exit
Telegram state
BE execution state
```

These may be compared later as separate execution evidence, but they do not
define the raw move path.

## OHLC cache and 2024–2026 history

A2 includes a resumable local per-symbol 1m cache so repeated forward builds do
not re-download identical bars.

For larger research, official Binance bulk historical OHLC archives may be
downloaded for 2024, 2025 and 2026. That data is **market data only**. It may
enter a supervised/validation row only when the repository already has a valid
causal pre-outcome observation or decision anchor for the same timestamp and
identity. We do not synthesize historical BS decisions from future candles.

## Current runtime census before A2 deployment

At the implementation checkpoint:

```text
Canonical READY rows = 290
Lane-null historical = 154
A2 eligible          = 136
Eligible lanes:
  FAST   = 123
  MEDIUM = 9
  SWING  = 4
Eligible unique symbols = 76
Eligible earliest READY = 2026-09-24T02:44:10.996705Z
```

Lane-null rows predate the active canonical Lane evidence and remain excluded.

## Verification

Targeted deterministic tests:

```text
7 / 7 PASS
python compile PASS
```

Actual Binance 1m smoke:

```text
signals = 3
symbols = PLUMEUSDT, 0GUSDT, FLOKIUSDT
dataset rows = 3
fetch errors = 0

median MFE:
1h  = 1.19873817%
6h  = 6.89655172%
24h = 7.01970443%

+4% hits  = 3/3
+20% hits = 0/3
```

The three-row smoke is connectivity/integrity evidence only, not an analytical
conclusion about FAST performance.

## Safety

```text
DECISION_AUTHORITY  = NONE
AUTOMATIC_PROMOTION = NO
READY_CHANGE        = NO
PAPER_CHANGE        = NO
TELEGRAM_CHANGE     = NO
BE_CHANGE           = NO
LIVE_ORDER_CHANGE   = NO
```

A3 Expected Move Research may consume A2 labels only after decision-time
features are separately frozen.
