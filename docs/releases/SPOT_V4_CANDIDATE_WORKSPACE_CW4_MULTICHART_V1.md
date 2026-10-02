# Spot V4 — Candidate Workspace CW-4 Multi-Chart V1

Status: **GIT IMPLEMENTED / VALIDATED / PRODUCTION CUTOVER PENDING**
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

Production remains on CW-3 exact SHA until CW-4 is merged and exact-SHA cutover passes:

- full `spot_v4_web` parity;
- read-only authority preflight;
- all selector intervals backend acceptance;
- default 5M/15M/1H triple HTTP acceptance;
- invalid interval / limit / symbol fail-closed checks;
- browser Binance connections = 0;
- SEB watermark preservation;
- rollback receipt.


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
