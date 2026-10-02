# Spot V4 — Candidate Workspace CW-4 Multi-Chart V1

Status: **PRODUCTION ACTIVE / EXACT-SHA CUTOVER PASS**
Date: **2026-10-02**
Scope: **P7 Candidate Workspace / CW-4 only**

## Operator-frozen target

~~~text
Chart A default = 5M
Chart B default = 15M
Chart C default = 1H

each chart selector:
5M / 15M / 30M / 1H / 4H / 1D
~~~

All three charts always bind to the currently selected Candidate Workspace symbol.

## Binance contract

Official Binance Spot REST documentation was rechecked before CW-4 implementation.

~~~text
GET /api/v3/klines
IP request weight = 2
max Binance limit = 1000
supported frozen CW-4 intervals:
  5m
  15m
  30m
  1h
  4h
  1d
data source = Database
~~~

BOTTRADE remains intentionally stricter:

~~~text
default candles = 180
minimum candles = 60
maximum candles = 240
backend cache TTL = 5 seconds
browser Binance connections = 0
~~~

## Implementation

Backend:

~~~text
spot_v4_web/chart_data.py
ALLOWED_INTERVALS =
  5m / 15m / 30m / 1h / 4h / 1d

/api/v2/candidate-chart/{symbol}
same CW-2 Spot-USDT validation
same bounded cache
no account credentials
no execution path
~~~

Frontend:

~~~text
3 same-symbol chart slots
desktop = three columns
mobile = one column

defaults:
A = 5m
B = 15m
C = 1h

each chart:
independent selector
independent refresh
independent request version
independent AbortController
workspace symbol/version guard
responsive redraw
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
alert mutation = NO
~~~

CW-4 does **not** implement CW-5 structure overlays. There is no SnR or HH/HL/LH/LL plotting in this stage.

## Validation

Source was merge-forwarded with current main P4 work before final validation.

~~~text
Python compile = PASS
candidate-workspace.js node --check = PASS
CW4/CW3/CW2/CW1/FUI3 scoped regression = 32 PASS

backend live MOVR / 60 candles:
5m  = PASS
15m = PASS
30m = PASS
1h  = PASS
4h  = PASS
1d  = PASS

ephemeral HTTP Candidate Workspace:
page /candidate?symbol=MOVRUSDT = PASS

default triple / 180 candles:
5m  = PASS
15m = PASS
1h  = PASS

decision_authority = NONE
execution_effect = NONE
browser_binance_connections = 0
~~~

The current presentation venv does not include pytest; therefore this checkpoint does not claim a full pytest-suite run.

## Not included

~~~text
CW-5 SnR + HH/HL/LH/LL
CW-6 final root navigation cutover
ALERT-1..3
P6 Account Intelligence
P1-P5 work
~~~

## Deployment

CW-4 production activation completed from exact merged SHA:

`113730b5a21e6a6dac1e85eb02b8dc705b7fa4fd`

The first successful production-changing run was:

~~~text
timestamp = 2026-10-02T07:15:40Z
OLD_PRESENTATION = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/3c107e966e91bbc56a7f5ecf680d6b7f19470c46
CURRENT_PRESENTATION = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/113730b5a21e6a6dac1e85eb02b8dc705b7fa4fd
ROLLBACK_TARGET = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/3c107e966e91bbc56a7f5ecf680d6b7f19470c46

STAGE_PARITY = 25/25 PASS
CW4_STATIC_PREFLIGHT = PASS
READ_ONLY_MULTICHART_PREFLIGHT = PASS
CW4_ALL_SELECTOR_INTERVALS = PASS
RELEASE_PARITY = 25/25 PASS
CW4_HTTP_ACCEPTANCE = PASS
CW4_DEFAULT_TRIPLE_5M_15M_1H = PASS
CW4_ALTERNATE_SELECTORS_30M_4H_1D = PASS
CW4_INVALID_INTERVAL_BLOCKED = PASS
CW4_LIMIT_BOUND = PASS
CW4_INVALID_PAIR_FAIL_CLOSED = PASS
BROWSER_BINANCE_CONNECTIONS = 0
SEB_WATERMARK_PRESERVED = PASS
FINAL_STATUS = PASS_CW4_EXACT_SHA_CUTOVER
~~~

Canonical production-changing receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_CW4-113730b5-20261002T071540Z/deploy.receipt.txt`

A later operator rerun at `2026-10-02T07:24:29Z` also passed, but its `OLD_PRESENTATION` and `ROLLBACK_TARGET` already equal the CW-4 release because CW-4 was active before that rerun. It is an idempotent verification run, not the original production transition.

Idempotent verification receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_CW4-113730b5-20261002T072429Z/deploy.receipt.txt`

Post-deploy verification after the rerun confirmed:

~~~text
health = PASS / FRESH
CW4 page = PASS
all six intervals = PASS
invalid interval / limit / symbol guards = PASS
browser Binance connections = 0
decision_authority = NONE
execution_effect = NONE
bs_price_lines = false
overlays = []
~~~

SEB remained unchanged in authority and activation cohort:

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

Git main later advanced through P5 to `7f8f0d22357a4dc757b34a2adb149efe1dad3879`. Deployed CW-4 SHA remains an ancestor of current main, so there is no Git divergence.


## First production cutover attempt — safe pre-cutover failure

First root cutover attempt for exact SHA `113730b5a21e6a6dac1e85eb02b8dc705b7fa4fd` stopped safely after:

~~~text
STAGE_PARITY = 25/25 PASS
FINAL_STATUS = FAIL_CW4_PRECUTOVER_NO_RUNTIME_CHANGE
FAILED_RC = 1
~~~

Production remained on CW-3. Forensic reproduction against the same exact SHA showed all CW-4 source markers were valid. The failure was in the deployment assertion:

~~~text
grep -q 'const CHART_SLOTS = ["A", "B", "C"];'
~~~

Because basic `grep` treats `[...]` as a regular-expression character class, the valid JavaScript literal did not match. The cutover gate was corrected outside runtime to use fixed-string matching:

~~~text
grep -Fq 'const CHART_SLOTS = ["A", "B", "C"];'
~~~

No application source, strategy, BS authority, runtime symlink, service state, or production release was changed by the failed attempt. A rerun of the same exact SHA is required.
