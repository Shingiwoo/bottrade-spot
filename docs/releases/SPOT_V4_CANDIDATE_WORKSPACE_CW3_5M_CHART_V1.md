# Spot V4 — Candidate Workspace CW-3 5M Chart V1

Status: **PRODUCTION ACTIVE / EXACT-SHA CUTOVER PASS**  
Date: **2026-10-02**  
Scope: **P7 Candidate Workspace / CW-3 only**

## Purpose

CW-3 proves a single same-symbol 5M chart with market data fetched only by the BOTTRADE backend.

## Binance contract checked

Official Binance Spot documentation was rechecked on 2026-10-02.

~~~text
endpoint = GET /api/v3/klines
5m = supported
request weight = 2
Binance max limit = 1000
data source = Database
response = canonical 12-field kline tuple
~~~

CW-3 deliberately uses a stricter BOTTRADE boundary:

~~~text
enabled interval = 5m only
default limit = 180
minimum limit = 60
maximum limit = 240
cache TTL = 5s
browser Binance connections = 0
~~~

## Implementation

Backend:

~~~text
spot_v4_web/chart_data.py
/api/v2/candidate-chart/{symbol}
source = BINANCE_SPOT_REST_KLINES
source endpoint class = GET_API_V3_KLINES
same Spot-USDT exchange-info validation as CW-2
fail closed on invalid symbol / interval / limit
~~~

Frontend:

~~~text
one canvas candlestick chart
5M only
manual Refresh 5M
responsive redraw
request-version guard
AbortController stale request cancellation
no timeframe selector yet
no 15M / 1H chart yet
no overlays
no BS Entry/SL/TP lines
~~~

## Authority boundary

~~~text
decision_authority = NONE
execution_effect = NONE
presentation_only = true
browser_binance_connections = 0
bs_price_lines = false
overlays = []
BS mutation = NO
READY mutation = NO
PAPER mutation = NO
Telegram mutation = NO
BE mutation = NO
LIVE order mutation = NO
ALERT mutation = NO
~~~

## Validation

~~~text
Python py_compile = PASS
candidate-workspace.js node --check = PASS
root app.js node --check = PASS
CW3/CW2/CW1/FUI3 scoped regression = 25 PASS

Live direct backend:
MOVR -> MOVRUSDT
5M / 60 candles = PASS
15M in CW-3 = 400 / BLOCKED
limit 500 = 400 / BLOCKED

Ephemeral HTTP:
candidate page = PASS
MOVR 5M / 180 candles = PASS
source = BINANCE_SPOT_REST_KLINES
browser_binance_connections = 0
15M HTTP = 400 / BLOCKED
~~~

The presentation venv does not contain pytest, therefore no full pytest-suite claim is made.

## Not included

~~~text
CW-4 three-chart workspace
15M / 30M / 1H / 4H / 1D selectors
CW-5 SnR + HH/HL/LH/LL
CW-6 final root navigation cutover
ALERT-1..3
P6 Account Intelligence
P1-P5 work
~~~

## Deployment

CW-3 production activation completed from exact merged SHA:

`3c107e966e91bbc56a7f5ecf680d6b7f19470c46`

Deployment evidence:

~~~text
PRODUCTION_PRESENTATION_BEFORE = f39917e0d9e7ce87f57e31d53d0ce0da9c7555f2
DEPLOY_SHA = 3c107e966e91bbc56a7f5ecf680d6b7f19470c46
CURRENT_PRESENTATION = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/3c107e966e91bbc56a7f5ecf680d6b7f19470c46
STAGE_PARITY = 25/25 PASS
CW3_STATIC_PREFLIGHT = PASS
READ_ONLY_CHART_PREFLIGHT = PASS
RELEASE_PARITY = 25/25 PASS
CW3_HTTP_ACCEPTANCE = PASS
CW3_CANDLES = 180
CW3_15M_BLOCKED = PASS
CW3_LIMIT_BOUND = PASS
CW3_INVALID_PAIR_FAIL_CLOSED = PASS
BROWSER_BINANCE_CONNECTIONS = 0
SEB_WATERMARK_PRESERVED = PASS
HEALTH = PASS / FRESH / decision_authority=NONE
ROLLBACK_TARGET = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/f39917e0d9e7ce87f57e31d53d0ce0da9c7555f2
~~~

Receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_CW3-3c107e96-20261002T064725Z/deploy.receipt.txt`

Post-deploy verification confirmed the 5M chart route, MOVR 180-candle response, 15M block, limit guard, invalid-pair fail-closed behavior, and zero browser Binance connections.

SEB remained unchanged in authority and cohort watermark:

~~~text
activation_watermark = 2026-10-01T23:09:25.097436Z
decision_authority = NONE
automatic_promotion = false
ready_mutation = false
paper_mutation = false
telegram_mutation = false
be_mutation = false
live_order_change = false
~~~
