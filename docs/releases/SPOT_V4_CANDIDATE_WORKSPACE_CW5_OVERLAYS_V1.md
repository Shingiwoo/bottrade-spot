# Spot V4 — Candidate Workspace CW-5 Overlays V1

Status: **PRODUCTION ACTIVE / EXACT-SHA CUTOVER PASS**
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

CW-5 production activation completed from exact merged SHA:

`b78c028d9e45f5e09bb909a24281de9602d6e1a8`

Successful cutover evidence:

~~~text
timestamp = 2026-10-02T07:50:14Z
OLD_PRESENTATION = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/113730b5a21e6a6dac1e85eb02b8dc705b7fa4fd
CURRENT_PRESENTATION = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/b78c028d9e45f5e09bb909a24281de9602d6e1a8
ROLLBACK_TARGET = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/113730b5a21e6a6dac1e85eb02b8dc705b7fa4fd

STAGE_PARITY = 26/26 PASS
CW5_STATIC_PREFLIGHT = PASS
CW5_SYNTHETIC_OVERLAY = PASS
READ_ONLY_OVERLAY_PREFLIGHT = PASS
RELEASE_PARITY = 26/26 PASS
CW5_HTTP_ACCEPTANCE = PASS
CW5_DEFAULT_OVERLAYS_5M_15M_1H = PASS
CW5_ALT_SELECTOR_OVERLAY_CONTRACT = PASS
CW5_FAIL_CLOSED_GUARDS = PASS
BROWSER_BINANCE_CONNECTIONS = 0
SEB_WATERMARK_PRESERVED = PASS
FINAL_STATUS = PASS_CW5_EXACT_SHA_CUTOVER
~~~

Canonical receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_CW5-b78c028d-20261002T075014Z/deploy.receipt.txt`

Post-deploy verification confirmed all six selector intervals, overlay provenance, fail-closed guards, and zero browser Binance connections.

SEB activation watermark remained `2026-10-01T23:09:25.097436Z`. Forward evidence naturally advanced to `review_sample_sufficient=true`, but verdict remains `KEEP_SHADOW`, `automatic_promotion=false`, and all READY/PAPER/Telegram/BE/LIVE mutation flags remain false. This is evidence progression, not a CW-5 authority change.


## First production cutover attempt — safe rollback after cold-fetch timeout

The first exact-SHA production cutover for `b78c028d9e45f5e09bb909a24281de9602d6e1a8` passed source/release validation, then timed out on the first post-restart chart HTTP request:

~~~text
STAGE_PARITY = 26/26 PASS
CW5_STATIC_PREFLIGHT = PASS
CW5_SYNTHETIC_OVERLAY = PASS
READ_ONLY_OVERLAY_PREFLIGHT = PASS
RELEASE_PARITY = 26/26 PASS
TimeoutError on candidate-chart HTTP acceptance
FINAL_STATUS = FAIL_CW5_ROLLED_BACK
RESTORED_PRESENTATION = CW-4
~~~

Forensic line mapping proved the timeout occurred on the first `/api/v2/candidate-chart/MOVR?...limit=180` fetch, not on health or Candidate Workspace HTML.

The chart endpoint cold path can perform two bounded upstream operations serially:
- Binance Spot `exchangeInfo` symbol-universe refresh, timeout up to 10 seconds;
- Binance Spot `klines` fetch, timeout up to 8 seconds.

An isolated exact-SHA CW-5 cold-start reproduction succeeded with:

~~~text
5M first request = 17.237s PASS
15M next request = 1.409s PASS
1H next request = 1.364s PASS
overlay provenance = PASS
~~~

A production CW-4 probe also observed a 13.228s first 5M request followed by ~0.26s requests, confirming cold-cache/upstream latency exists independently of CW-5 overlay calculation.

The deployment acceptance timeout for chart fetches was therefore raised from 20 seconds to 45 seconds. This changes only the deployment verification budget; application source, Binance upstream timeouts, fail-closed rules, chart semantics, overlay semantics, and trading authority are unchanged.

The same exact CW-5 SHA was rerun successfully at 2026-10-02T07:50:14Z; the prior rollback remains documented as part of the deployment audit trail.
