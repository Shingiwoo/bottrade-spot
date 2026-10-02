# Spot V4 — Candidate Workspace CW-2 Shell V1

Status: **GIT IMPLEMENTED / VALIDATED / PRODUCTION CUTOVER PENDING**  
Date: **2026-10-02**  
Scope: **P7 Candidate Workspace / CW-2 only**

## Base and authority boundary

CW-2 was started from Git main `da35a1b8cd781d6d9893a409294bf4c2fb9005d2`, then merged forward with main through `188c6361e3736dccb75de559d1493a0fb9f3c77d` before final validation.

This change is presentation/read-only:

~~~text
decision_authority = NONE
execution_effect = NONE
browser_binance_connections = 0
BS mutation = NO
READY mutation = NO
PAPER mutation = NO
Telegram mutation = NO
BE mutation = NO
LIVE order mutation = NO
SEB watermark mutation = NO
~~~

## Implemented

~~~text
/candidate?symbol=MOVRUSDT
workspace header
BTC/USDT price + 1H move
USDT.D value + 1H move
market freshness
BS freshness
OPEN count
candidate search
MOVR -> MOVRUSDT normalization
backend Spot USDT pair validation
collapsed Candidate Detail / BS Plan reuse
stale request protection
transitional root Open Chart action
~~~

Valid Spot USDT symbols are not required to be present in Rotation Candidates. When no current BS candidate/plan exists, the workspace remains observational and displays:

~~~text
CURRENT BS CANDIDATE = NO
CURRENT PLAN = NONE
~~~

No synthetic Entry / SL / TP / READY is produced.

## Binance boundary

Symbol validity is checked server-side from the existing Binance Spot exchange-info cache owned by `market_stream.py`.

~~~text
browser direct Binance fetch = NO
browser Binance WebSocket = NO
backend exchange-info source = YES
fail closed when symbol universe unavailable = YES
unsupported pair = 404
~~~

## Validation

Isolated Git archive on the control-plane VPS:

~~~text
Python py_compile = PASS
candidate-workspace.js node --check = PASS
root app.js node --check = PASS
scoped zero-fixture regression = 19 PASS
app import + route registration = PASS
symbol-status unit smoke = PASS
~~~

Live read-only backend validation:

~~~text
BTC
  normalized = BTCUSDT
  HTTP = 200
  supported = true
  current BS candidate = false
  current plan = NONE

MOVR
  normalized = MOVRUSDT
  HTTP = 200
  supported = true
  current BS candidate = true
  current plan = AVAILABLE

THISPAIRDOESNOTEXIST
  normalized = THISPAIRDOESNOTEXISTUSDT
  HTTP = 404
  verdict = UNSUPPORTED_OR_INVALID_SPOT_USDT_SYMBOL
~~~

The project presentation venv currently does not contain pytest, therefore this checkpoint does not claim a full pytest-suite execution.

## Not included

~~~text
CW-3 chart endpoint / candles
CW-4 3-chart workspace
CW-5 SnR + HH/HL/LH/LL overlays
CW-6 final root navigation cutover
ALERT-1..3
P6 Account Intelligence
P1-P5 work
~~~

## Deployment

Production currently remains on CW-1 presentation SHA:

`ce12d9d0273c8d752d8bcd33fb678436fc14f69e`

CW-2 must be activated only from the exact merged Git SHA with immutable release parity, read-only preflight, HTTP acceptance, SEB watermark preservation, and rollback receipt.
