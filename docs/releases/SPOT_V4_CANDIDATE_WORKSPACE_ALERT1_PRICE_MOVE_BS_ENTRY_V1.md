# Spot V4 — Candidate Workspace ALERT-1 Price/Move + BS Entry V1

Status: **PRODUCTION ACTIVE / EXACT-SHA CUTOVER PASS**
Date: **2026-10-02**
Scope: **P7 / ALERT-1 only**

## Purpose

Provide operator alerts without creating a second decision authority.

~~~text
Price / Zone
Percent Move
Canonical BS Entry = READY
~~~

## UI contract

Candidate Workspace contains:

~~~text
Create Alert form
strict JSON preview
explicit ARM
CANCEL
TTL-driven EXPIRED
lifecycle list
engine status
web Notification
~~~

The form never accepts arbitrary code or expressions.

## Alert schema

~~~text
schema_version = 1.0.0
model = SPOT_V4_BROWSER_LOCAL_ALERT1_V1
symbol = validated Spot USDT symbol
alert_type = PRICE / MOVE / BS_ENTRY
PRICE = ABOVE / BELOW / ENTER_ZONE
MOVE = UP_PCT / DOWN_PCT
BS_ENTRY = READY only
repeat = explicit boolean
expires_in_seconds = 900 / 3600 / 14400 / 86400
decision_authority = NONE
execution_effect = NONE
~~~

## ARM semantics

PRICE:
- ABOVE target must be above current arm price.
- BELOW target must be below current arm price.
- ENTER_ZONE rejects if price is already inside the zone.

MOVE:
- baseline_price is captured from the current fresh market price at ARM.
- threshold pct must be greater than 0 and at most 1000.

BS_ENTRY:
- target canonical state is READY.
- current READY at ARM is rejected.
- stale BS source is rejected.

## Lifecycle

~~~text
ARMED -> TRIGGERED / CANCELLED / EXPIRED
repeat=true leaves state ARMED after a trigger
latch prevents repeated fire while condition stays true
condition false clears latch
next false->true crossing may trigger again
~~~

One-shot is the default.

## Market source

Official Binance Spot REST documentation was rechecked before implementation.

~~~text
GET /api/v3/ticker/price
purpose = latest price for a symbol
single-symbol IP weight = 2
data source = Memory
~~~

BOTTRADE wrapper:

~~~text
SPOT_V4_CANDIDATE_ALERT_PRICE_V1
cache TTL = 2 seconds
stale after = 10 seconds
upstream timeout = 5 seconds
browser Binance connections = 0
~~~

If upstream fetch fails and a cached observation exists, cache age/stale metadata is returned. Stale observations are skipped by the alert engine.

## BS source

/api/v2/candidate-alert-snapshot/{symbol} projects canonical read-only state:

~~~text
OPEN
READY
CANDIDATE
NONE
~~~

ALERT-1 only allows READY as a BS Entry target.

## Notification/storage

~~~text
storage = browser localStorage only
poll interval = 5 seconds
max armed alerts = 20
max active symbols = 8
max retained rows = 50
Notification permission requested only after explicit ARM
engine active while Candidate Workspace tab is open
no service worker
no Telegram custom delivery
~~~

## Authority boundary

~~~text
decision_authority = NONE
execution_effect = NONE
bs_mutation = false
ready_mutation = false
paper_mutation = false
telegram_mutation = false
be_mutation = false
live_order_mutation = false
browser_binance_connections = 0
~~~

ALERT-1 cannot create READY, PAPER, Telegram signals, BE instructions, or LIVE orders.

## Validation

~~~text
Python compile = PASS
candidate-workspace.js node --check = PASS
ALERT1/CW6/CW5/CW4/CW3/CW2/CW1/FUI3 scoped regression = 54 PASS

fresh price cache = PASS
cache hit = PASS
stale fallback = PASS
stale price does not trigger = PASS
canonical BS READY read = PASS
one-shot terminal trigger = PASS
explicit repeat stays armed = PASS
TTL expiry = PASS
unsupported BS state rejected = PASS

live MOVR alert snapshot = PASS
market price > 0 = PASS
market stale = false
canonical BS state enum = PASS
workspace alerts_active = PASS
invalid symbol = 404 fail closed
~~~

No full pytest-suite claim; the presentation venv does not contain pytest.

## Not included

~~~text
ALERT-2 Custom Plan import
ALERT-3 Telegram/custom delivery
service worker/background browser alerts
P6 Account Intelligence
BS/READY/PAPER/Telegram/BE/LIVE mutations
P1-P5 changes
~~~

## Deployment

ALERT-1 production activation completed from exact merged SHA:

`a6d54b473fd57d931aa26f71b6a6522b9c828abc`

Successful cutover evidence:

~~~text
timestamp = 2026-10-02T09:29:07Z
OLD_PRESENTATION = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/c2d939a76ada7086ecf7dac9e6865631a13f3b78
CURRENT_PRESENTATION = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/a6d54b473fd57d931aa26f71b6a6522b9c828abc
ROLLBACK_TARGET = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/c2d939a76ada7086ecf7dac9e6865631a13f3b78

STAGE_PARITY = 27/27 PASS
ALERT1_STATIC_PREFLIGHT = PASS
READ_ONLY_ALERT1_PREFLIGHT = PASS
RELEASE_PARITY = 27/27 PASS
ALERT1_HTTP_ACCEPTANCE = PASS
ALERT1_PRICE_FRESH = PASS
ALERT1_BS_READY_CONTRACT = PASS
ALERT1_INVALID_PAIR_FAIL_CLOSED = PASS
CW6_ROOT_PRESERVED = PASS
CW5_WORKSPACE_PRESERVED = PASS
BROWSER_BINANCE_CONNECTIONS = 0
SEB_WATERMARK_PRESERVED = PASS
FINAL_STATUS = PASS_ALERT1_EXACT_SHA_CUTOVER
~~~

Canonical receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_ALERT1-a6d54b47-20261002T092907Z/deploy.receipt.txt`

Post-deploy verification confirmed:
- health FRESH / decision_authority NONE;
- Candidate Workspace ALERT-1 form and strict JSON preview are live;
- alert snapshot price is fresh;
- BS alert contract remains READY-only;
- invalid pair remains fail closed;
- CW-6 root and CW-5 workspace/chart behavior remain preserved;
- browser Binance connections remain 0.

SEB activation watermark remains `2026-10-01T23:09:25.097436Z`; current verdict remains `KEEP_SHADOW` with `review_sample_sufficient=true` and `automatic_promotion=false`.

Git main continued to advance after deployment through unrelated P6/P1 forensic documentation. The deployed ALERT-1 SHA remains an ancestor of current main.
