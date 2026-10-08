# Capital Rotation V2 — C3 Taker / Funding Persistence Context

**Date:** 2026-10-08
**Scope:** Session 10 / PR C3 from PR #965
**Base main:** 70afabfec944a7ab19aff24a24a8114797744d1a
**Decision authority:** NONE
**Execution effect:** NONE
**Production runtime mutation:** NO

## Objective

Reuse existing Major-Mover Context taker, funding and long/short evidence and
add sequence semantics. Do not create another market-data fetch path.

Required research output:

~~~text
taker_ratio_latest
taker_ratio_persistence
buy_flow_state
funding_context
~~~

## Source audit

Major-Mover Context already fetches:

~~~text
/fapi/v1/premiumIndex
/futures/data/globalLongShortAccountRatio period=1h limit=2
/futures/data/topLongShortAccountRatio    period=1h limit=2
/futures/data/topLongShortPositionRatio   period=1h limit=2
/futures/data/takerlongshortRatio         period=1h limit=2
~~~

Before C3, the three long/short helpers and taker normalization retained only
the latest row. The previous row was already fetched but discarded.

Therefore C3 extends normalization only; request count is unchanged.

## Major-Mover Context 1.2.0

Added sequence fields:

~~~text
taker_buy_sell_ratio_previous
taker_ratio_persistence
taker_sequence_state
taker_sequence_status
taker_sequence_sample_count
taker_latest_timestamp
taker_previous_timestamp

global_long_short_ratio_previous / delta
top_account_long_short_ratio_previous / delta
top_position_long_short_ratio_previous / delta
~~~

## Taker persistence

~~~text
two valid 1H samples both > 1.0
→ PERSISTENT_BUY

two valid 1H samples both < 1.0
→ PERSISTENT_SELL

latest > 1.0 but prior <= 1.0
→ LATEST_BUY_UNCONFIRMED

latest < 1.0 but prior >= 1.0
→ LATEST_SELL_UNCONFIRMED

only one valid sample
→ PARTIAL
→ not persistence
~~~

This directly enforces:

~~~text
one taker print != persistent confirmation
~~~

## Capital Rotation Flow Adapter

New:

~~~text
SPOT_V4_CAPITAL_ROTATION_FLOW_ADAPTER_V1@1.0.0
~~~

No network request.

It carries taker sequence, funding and long/short positioning with Major-Mover
Context provenance and C1 admission source.

## Immediate buy-flow score

C3 makes the flow adapter the only owner of immediate_buy_flow_score.

~~~text
COMPLETE + PERSISTENT_BUY
→ preserve existing latest ratio / 2 score normalization

COMPLETE + not persistent buy
→ explicit score 0

PARTIAL / unavailable / stale / future
→ null
~~~

No fallback:

~~~text
Major-Mover Precursor taker single print → NOT USED FOR SCORE
Unified Sonar TAKER_BUY_DOMINANT         → NOT USED FOR SCORE
~~~

Weights and state thresholds are unchanged.

## Funding / positioning

Funding is sign-only descriptive context:

~~~text
NEGATIVE
FLAT
POSITIVE
UNAVAILABLE
~~~

Long/short latest/previous/delta values are passed through without a new trading
interpretation. C3 does not score them.

## Freshness

~~~text
FLOW_SOURCE_MAX_AGE_SECONDS = 900
~~~

## Binance documentation verification

Official Binance USD-M market-data documentation was rechecked on 2026-10-08.

Taker Buy/Sell Volume:

~~~text
GET /futures/data/takerlongshortRatio
period supports 1h
IP weight 0
default limit 30
max limit 500
latest 30 days
IP rate-limit note 1000 requests / 5 minutes
timestamp = start time of period
~~~

Global Long/Short Ratio uses the same 1H-capable public market-data family.

Current official documentation marks Top Trader Account Ratio and Top Trader
Position Ratio as MARKET_DATA endpoints requiring X-MBX-APIKEY. C3 does not
change auth handling. The bounded VPS request completed all selected symbols
with zero errors.

## Bounded live VPS dry-run

Selected:

~~~text
BERAUSDT
BIGTIMEUSDT
PHAUSDT
JUPUSDT
METISUSDT
RLCUSDT
~~~

Results:

~~~text
derivatives AVAILABLE = 6 / 6
fetch errors           = 0

PERSISTENT_BUY             = 1
LATEST_SELL_UNCONFIRMED    = 4
LATEST_BUY_UNCONFIRMED     = 1
~~~

Example:

~~~text
BERA
previous taker ratio = 1.3610
latest taker ratio   = 1.0651
persistence          = 1.0
state                = PERSISTENT_BUY

METIS
previous taker ratio = 0.8504
latest taker ratio   = 1.9508
persistence          = 0.5
state                = LATEST_BUY_UNCONFIRMED
~~~

METIS therefore cannot be labeled persistent confirmation from its latest print
alone.

## Frozen same-input A/B

All inputs were frozen once and only flow-adapter presence changed.

~~~text
adapter OFF:
immediate buy-flow score non-null = 0

adapter ON:
immediate buy-flow score non-null = 6
persistent buy confirmed          = 1
~~~

State counts were identical:

~~~text
HYPER_ARMED       9
IGNITION_READY    1
LAGGARD_WEAK      188
PRE_HYPER_WATCH   57
ROTATION_WATCH    118
SECOND_LEG_WATCH  17
~~~

Downstream counts were identical:

~~~text
NO_DECISION    384
WAIT_RECLAIM     2
WAIT_RETEST      4
~~~

The adapter-off branch isolates C3 influence; it does not represent historical
pre-C3 single-print flow coverage.

## Full integration dry-run

~~~text
CANDIDATES             = 390
SECTORS                = 20
TAXONOMY_COVERAGE_PCT  = 100.0
FLOW_ADAPTER_SYMBOLS   = 6
flow source AVAILABLE  = 6
persistent confirmed   = 1
DECISION_AUTHORITY     = NONE
EXECUTION_EFFECT       = NONE
~~~

## Validation

~~~text
targeted C3 tests       = 21 PASS
broad relevant suite    = 174 PASS / 1 SKIP
bounded live dry-run    = PASS
full integration        = PASS
~~~

## Schema

~~~text
Major-Mover Context            1.1.0 -> 1.2.0
Flow Adapter                   NEW 1.0.0
Capital Rotation Live Context  1.6.0 -> 1.7.0
Capital Rotation Scoring       1.3.0 unchanged
~~~

## Safety

~~~text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
PRODUCTION_RUNTIME_MUTATION=NO
~~~

**C3 verdict: PASS_SOURCE — ready for review/merge.**

Next bounded session: **D1 — evidence coverage state contract.**
