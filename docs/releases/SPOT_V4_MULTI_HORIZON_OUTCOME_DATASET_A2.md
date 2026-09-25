# SPOT V4 — A2 Multi-Horizon Outcome Dataset V1

Date: 2026-09-25

Status: **DEPLOYED_RESEARCH_ONLY / FIRST_FORWARD_DATASET_PASS**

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


## Post-deploy closeout — 2026-09-25

Exact merged Git SHA:

```text
7a8b2d9c6dde7dcc9127db6f070c19fa5d5f5cd2
```

Runtime source:

```text
/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_multi_horizon_outcome_dataset_v1.py
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_multi_horizon_outcome_dataset_v1/deploy.receipt.txt
```

Runtime source SHA-256 parity:

```text
d83edac3d6450a31df6b2ed34f44475a567287c69242d6e20bf5a71231da6996
= PASS
```

No timer/service was installed for A2. First collection was a one-off research
run so it cannot add continuous load to Unified BS.

First full forward dataset:

```text
source READY rows       = 290
eligible anchors        = 136
dataset rows            = 136
unique symbols          = 76
excluded lane=null      = 154
fetch error symbols     = 0

FAST   = 123
MEDIUM = 9
SWING  = 4
```

Dataset digest:

```text
6b149a47fe3a30a8155260dc48bd6a404d3bd4383b1a71efad9651cc6ffb02e0
```

Mature-complete horizon counts and global medians:

| Horizon | Complete | Partial | Median MFE | Median MAE |
|---|---:|---:|---:|---:|
| 1h | 132 | 4 | 1.6181% | -0.5047% |
| 3h | 116 | 20 | 2.3897% | -0.9793% |
| 6h | 105 | 31 | 2.9810% | -1.4144% |
| 12h | 78 | 58 | 4.5588% | -1.9905% |
| 24h | 29 | 107 | 5.9885% | -2.2562% |
| 48h | 0 | 136 | N/A | N/A |
| 72h | 0 | 136 | N/A | N/A |
| 5d | 0 | 136 | N/A | N/A |
| 7d | 0 | 136 | N/A | N/A |

Observed threshold hits so far:

```text
+4%   = 62
+10%  = 16
+20%  = 6
+30%  = 5
+50%  = 4
+80%  = 4
+100% = 2
+150% = 0
+300% = 0
+500% = 0
```

All non-hits remain `PENDING_7D` because no A2 row is seven-day mature yet.
Therefore this first snapshot is **not** evidence that SWING objectives fail,
and it is not sufficient to calibrate FAST/MEDIUM/SWING target bands. It proves
that A2 can preserve and measure the full raw price path beyond TP1.

Operational safety after collection:

```text
UNIFIED_BS_TIMER     = active
UNIFIED_BS_SERVICE   = success
SIGNAL_DEV_TIMER     = active
A2_TIMER             = none
A2_SERVICE           = none
READY_MUTATION       = false
PAPER_MUTATION       = false
TELEGRAM_MUTATION    = false
BE_MUTATION          = false
LIVE_ORDER_CHANGE    = false
```

A3 must not fit Expected Move thresholds from this immature snapshot alone. It
may consume the row-level A2 labels while preserving time-based train/holdout
separation and horizon maturity.


## F3 A2.1 incremental refresh — 2026-09-25

A2 is no longer intended to remain one-off. F3 adds an approximately hourly, research-only refresher with tail-incremental 1m cache, single-instance lock, resource limits, timeout, 120 GiB disk guard, and fail-stale semantics. Fully complete 7d rows are preserved; partial rows mature; new lane-valid READY anchors are appended; prior rows are never silently dropped if the current feed compacts. See `docs/releases/SPOT_V4_A2_INCREMENTAL_REFRESH_F3.md`.

F3 does not change A2 outcome definitions, A1 horizon semantics, or any trading authority.
