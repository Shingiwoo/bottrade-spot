# Spot V4 Early Spot Expansion V1

Date: 2026-09-25

Status: **IMPLEMENTATION CANDIDATE**

## Purpose

Add a causal early-expansion discovery path based on the missed QI pre-pump
episode. The goal is to identify the setup while 24H return is still moderate,
rather than first seeing it after the move becomes a mature/chase gainer.

## Architecture

```text
BINANCE SPOT CLOSED 15M
          |
          v
EARLY_SPOT_EXPANSION_CANDIDATE
          |
          +-- first valid breakout --> EARLY_HYPER_WATCH
          |
          +-- 2..4 closed-bar hold --> HYPER_ARMED
          |
          v
HTF 4H supply-room check
          |
          v
FRESH_ROTATION source identity
          |
          v
UNIFIED OPPORTUNITY
          |
          v
existing canonical BS gates
```

This path changes discovery admission only. It does not bypass Canonical READY.

## Causal rule V1

```text
24H return                     = -8% .. +10%
24H quote-volume discovery floor = 100,000 USDT
15M EMA13 > EMA21 > EMA50      = required
base/compression               = >=12 closed 15M bars (~3h)
base range                     = <=6%
15M close > local resistance   = required
breakout quote-volume          = >=3.0x prior 20-bar 15M mean
RS 1H vs BTC                   = >=+1.5pp
room to nearest prior 4H high  = >=4%, or no overhead 4H high
```

The 100k quote-volume floor bounds scanning noise/resource use. It is not an
execution-liquidity approval.

Upgrade:

```text
2..4 closed 15M bars since breakout
AND every close remains above breakout resistance
AND average post-breakout quote-volume >=2.0x pre-breakout baseline
AND no closed candle loses its contemporaneous EMA13
AND (
    BTC 1H return >= -1.5%
    OR RS 1H vs BTC >= +3.0pp
)
-> HYPER_ARMED
```

After 24H expansion exceeds +10%, this early path no longer admits the symbol.

## QI causal replay

Closed-candle replay produced the intended progression:

```text
2026-09-24 23:59:59.999 UTC
24H return             = +6.0523%
24H quote volume proxy = 227,202 USDT
15M breakout volume    = 6.359x
RS 1H vs BTC           = +3.471pp
base range             = 3.186%
hold candles           = 1
overhead 4H supply     = none
=> EARLY_HYPER_WATCH

2026-09-25 00:14:59.999 UTC
hold candles           = 2
RS 1H vs BTC           = +3.557pp
=> HYPER_ARMED

2026-09-25 00:44:59.999 UTC
hold candles           = 4
RS 1H vs BTC           = +5.819pp
=> HYPER_ARMED

2026-09-25 00:59:59.999 UTC
24H return             = +18.3311%
=> no longer eligible; anti-chase boundary
```

The prior standard Fresh Rotation path could miss this QI episode because at
the first early-watch point QI was approximately:

```text
7D return         = +24.05%
D1 EMA50 distance = +17.65%
24H quote volume  = ~227k USDT
```

That violates standard Fresh Rotation `RET7_GT_20PCT`,
`EMA50_DISTANCE_GT_10PCT`, and the standard 500k quote-volume prefilter.
Those standard rules remain unchanged; the early path is separate.

## Futures semantics

```text
FUTURES_DATA=UNAVAILABLE
DO_NOT_REJECT
confirmation_path=SPOT_ONLY
```

No Futures API request is added.

## Unified Opportunity semantics

Early rows are transported under the existing `FRESH_ROTATION` source,
avoiding a new incompatible source class.

An early-only QI synthetic integration test proved:

```text
source_class                = FRESH_ROTATION_ONLY
fresh_rotation_top10        = false
early_spot_expansion        = true
early_spot_expansion_state  = EARLY_HYPER_WATCH
futures_data_state          = UNAVAILABLE
confirmation_path           = SPOT_ONLY
```

## Current-market dry-run

A read-only current-market scan completed successfully with:

```text
snapshot schema      = 1.6.0
Top-10               = 10
candidate pool       = 24
early candidates     = 0
EARLY_HYPER_WATCH    = 0
HYPER_ARMED          = 0
```

Zero current early candidates is accepted: the rule is intentionally strict and
must not fabricate/flood candidates merely to prove activation.

## Binance boundary

Official Binance Spot market-data documentation was rechecked before
implementation. The detector uses `GET /api/v3/klines` with closed `15m` and
`4h` candles. The endpoint has IP request weight 2. The active Binance public
client filters out candles whose close time is later than the causal evaluation
timestamp.

The 4H request is made only after the 15M precursor passes, reducing additional
request load.

## Authority

```text
DISCOVERY_ADMISSION_CHANGE = YES
LANE_CHANGE                = NO
STRATEGY_CHANGE            = NO
PROFILE_CHANGE             = NO
ENTRY_CHANGE               = NO
TARGET_EXIT_CHANGE         = NO
READY_CHANGE               = NO
PAPER_CHANGE               = NO
TELEGRAM_CHANGE            = NO
BE_CHANGE                  = NO
LIVE_ORDER_CHANGE          = NO
```

## Validation before merge

```text
Python compile                      = PASS
Early Spot Expansion targeted       = 5/5 PASS
QI causal replay WATCH -> ARMED     = PASS
current-market read-only dry-run    = PASS
current early candidate flood       = 0
Unified early-only synthetic join   = PASS
Futures unavailable fail-open       = PASS
```

Production deployment must use the exact merged Git SHA, refresh the pinned
scanner provenance, force a Fresh Rotation refresh, prove Unified Opportunity
propagation, write a deployment receipt, and close out this document afterward.
