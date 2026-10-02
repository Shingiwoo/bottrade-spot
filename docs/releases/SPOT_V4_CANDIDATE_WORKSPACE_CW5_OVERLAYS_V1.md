# Spot V4 — Candidate Workspace CW-5 Overlays V1

Status: **GIT IMPLEMENTED / VALIDATED / PRODUCTION CUTOVER PENDING**
Date: **2026-10-02**
Scope: **P7 Candidate Workspace / CW-5 only**

## Purpose

Add only:

~~~text
SnR
HH / HL / LH / LL
~~~

No canonical BS structure semantics are reused or reinterpreted.

## Provenance

~~~text
model = PRESENTATION_CANDLE_PROJECTION_V1
source = CHART_CANDLES_ONLY
provenance = PRESENTATION_ONLY_NOT_BS_STRUCTURE
decision_authority = NONE
execution_effect = NONE
overlay_bs_authority = false
browser_binance_connections = 0
~~~

## Swing labels

~~~text
confirmed pivot span = 2 candles left + 2 candles right
HH = current confirmed pivot high > previous confirmed pivot high
LH = current confirmed pivot high <= previous confirmed pivot high
HL = current confirmed pivot low > previous confirmed pivot low
LL = current confirmed pivot low <= previous confirmed pivot low
~~~

The first pivot of each kind has no relative label.

## SnR projection

~~~text
source pivots = confirmed pivots only
lookback = latest 120 candles
tolerance = max(current close * 0.0025, median candle range * 0.75)
support = pivot-low clusters below current close
resistance = pivot-high clusters above current close
ranking = multi-touch first, then proximity, then recency
maximum = 3 support + 3 resistance
~~~

This is presentation-only and is not a canonical support/resistance decision model.

## Data source

CW-5 adds no Binance request path. It transforms the same bounded backend Spot kline response already used by CW-4.

## Validation

~~~text
Python compile = PASS
candidate-workspace.js node --check = PASS
CW5/CW4/CW3/CW2/CW1/FUI3 regression = 38 PASS

live MOVR / 180 candles:
5m  = PASS / pivots 24 / SnR 6
15m = PASS / pivots 24 / SnR 5
1h  = PASS / pivots 24 / SnR 6

labels observed = HH / HL / LH / LL
decision_authority = NONE
execution_effect = NONE
overlay_bs_authority = false
browser Binance connections = 0
~~~

No full pytest-suite claim; the presentation venv still does not contain pytest.

## Not included

~~~text
BS Entry / SL / TP chart lines
canonical BS structure changes
CW-6 navigation cutover
ALERT-1..3
P6 Account Intelligence
P1-P5 changes
~~~

## Deployment

Production remains on CW-4 until exact-SHA CW-5 cutover passes source/release parity, overlay provenance tests, live overlay acceptance, zero browser Binance connections, SEB watermark preservation, and rollback safety.
