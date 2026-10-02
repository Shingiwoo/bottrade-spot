# Spot V4 — Candidate Workspace Lightweight Charts V1

Status: PRODUCTION ACTIVE / EXACT-SHA CUTOVER PASS
Date: 2026-10-03
Scope: P7 presentation-only chart renderer migration

## Dependency

TradingView Lightweight Charts 5.2.1.

Vendored local files:

~~~text
spot_v4_web/static/vendor/lightweight-charts/lightweight-charts-5.2.1.standalone.production.js
spot_v4_web/static/vendor/lightweight-charts/LICENSE
spot_v4_web/static/vendor/lightweight-charts/NOTICE
~~~

Bundle evidence:

~~~text
version = 5.2.1
license = Apache-2.0
uncompressed bytes = 197922
gzip bytes = 62322
sha256 = e21cc5caa0226ef30bd8549c50b9ef926615f2a4ee6b4e486353477a55f598cf
~~~

The page loads the standalone production bundle locally before candidate-workspace.js. There is no runtime CDN dependency.

TradingView attribution is preserved through the visible attribution notice/link and chart attribution logo.

## Renderer

Old custom hand-drawn canvas rendering is replaced with Lightweight Charts v5 API:

~~~text
createChart
addSeries(CandlestickSeries)
createSeriesMarkers
createPriceLine
autoSize via ResizeObserver
~~~

Interactive behavior:

~~~text
mouse wheel = time zoom
drag chart = horizontal pan
pinch = touch zoom
price/time axis drag = scale
kinetic mouse/touch scroll = enabled
crosshair = enabled
~~~

## Data boundary

Market data source is unchanged:

~~~text
Binance
-> BOTTRADE backend/cache
-> /api/v2/candidate-chart/{symbol}
-> local Lightweight Charts renderer
~~~

Browser direct Binance connections remain 0.

No CDN market data or TradingView market data is used.

## Overlay mapping

Existing presentation-only overlays are preserved:

~~~text
SnR -> CandlestickSeries.createPriceLine
HH / HL / LH / LL -> createSeriesMarkers
~~~

SnR remains SUPPORT/RESISTANCE colored dashed lines.
Structure markers remain sourced only from PRESENTATION_CANDLE_PROJECTION_V1.

No BS structure fields, Entry, SL or TP lines are introduced.

## Layout

Operator-approved geometry is unchanged:

~~~text
5M top-left
15M bottom-left
1H full-height right
left:right width = 1:2
mobile = vertical A -> B -> C
~~~

All independent timeframe selectors remain:

~~~text
5M / 15M / 30M / 1H / 4H / 1D
~~~

## Validation

Source regression:

~~~text
LWC + Chart Layout + UI1 + ALERT2 + ALERT1 + CW6 + CW5 + CW4 + CW3 + CW2 + CW1 + FUI3
= 84/84 PASS
~~~

Chromium rendered QA:

~~~text
desktop interactive chart = PASS
mobile chart + TF switch = PASS
wheel zoom visual change = PASS
drag pan visual change = PASS
3 LWC chart instances = PASS
operator chart geometry = PASS
direct browser Binance/CDN requests = 0
page runtime errors = 0
~~~

Observed vendor resource in browser preview:

~~~text
decodedBodySize = 197922
encodedBodySize = 62943
transferSize = 63243
~~~

One local bundle is shared by all three chart instances.

## Authority boundary

~~~text
decision_authority = NONE
execution_effect = NONE
BS_CHANGE = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
ALERT_SEMANTICS_CHANGE = NO
browser Binance connections = 0
~~~

ALERT-3 remains HOLD.

## Deployment

Production remains on Chart Layout V1 SHA 95c89ca34e4b2a62c7d834d2bc58ffa7f250bd59 until exact-SHA renderer cutover passes.


## Production closeout

Exact-SHA cutover completed successfully:

~~~text
FINAL_STATUS = PASS_LWC_V1_EXACT_SHA_CUTOVER
DEPLOY_SHA = febf84d2f496ab49d75760943e415c13f5471cd4
CURRENT_PRESENTATION = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/febf84d2f496ab49d75760943e415c13f5471cd4
ROLLBACK_TARGET = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/95c89ca34e4b2a62c7d834d2bc58ffa7f250bd59
RECEIPT = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_LWC_V1-febf84d2-20261002T221810Z/deploy.receipt.txt
~~~

Post-deploy runtime verification:

~~~text
health = FRESH
decision_authority = NONE
LWC runtime assets = PASS
Unicode workspace = PASS
Alert source = PASS
5M / 15M / 1H chart endpoints = PASS
browser Binance connections = 0
SEB watermark preserved = PASS
~~~

Independent Chromium verification against production port 8877:

~~~text
production LWC renderer = PASS
desktop wheel zoom = PASS
desktop drag pan = PASS
mobile TF change = PASS
page runtime errors = 0
direct Binance/CDN requests = 0
C:A geometry ratio = 2.000031417889346
vendor transferSize = 63243 bytes
vendor encodedBodySize = 62943 bytes
vendor decodedBodySize = 197922 bytes
~~~

The local vendored bundle is shared by all three chart instances.

ALERT-3 remains HOLD by operator request.
