# Spot V4 — Candidate Workspace ALERT-2 Custom Plan V1

Status: **PRODUCTION ACTIVE / EXACT-SHA CUTOVER PASS**
Date: **2026-10-02**
Scope: **P7 / ALERT-2 only**

## Purpose

Allow operator import of a manual or ChatGPT-generated alert plan without creating a second canonical trading authority.

Flow:

~~~text
manual / ChatGPT analysis
→ copy JSON
→ Import Custom Plan
→ strict validation
→ normalized preview
→ explicit ARM CUSTOM PLAN
→ browser-local causal evaluation
~~~

There is no automatic ChatGPT-to-BOTTRADE write path.

## Schema

~~~text
schema = SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1
symbol = Spot USDT symbol
side = LONG / SHORT
timeframe = 5M / 15M / 30M / 1H / 4H / 1D
entry.type = ZONE
conditions.all = 1..8
targets = 1..10
expires_in_hours = 0.25..72
repeat = boolean
note <= 500 chars
~~~

Unknown keys fail validation.

## Geometry

LONG requires invalidation below entry.low and strictly ascending targets above entry.high.

SHORT requires invalidation above entry.high and strictly descending targets below entry.low.

## Enabled conditions

~~~text
PRICE_IN_ZONE
PRICE_ABOVE
PRICE_BELOW
CANDLE_CLOSE_ABOVE
CANDLE_CLOSE_BELOW
MOVE_UP_PCT
MOVE_DOWN_PCT
HH_CONFIRMED
HL_CONFIRMED
LH_CONFIRMED
LL_CONFIRMED
BS_STATUS_IN
~~~

PRICE_IN_ZONE is required exactly once so the imported entry zone remains part of the trigger contract.

CANDLE_CLOSE conditions use the latest candle whose close_time_ms is already in the past. A live candle is never treated as closed confirmation.

MOVE baseline is captured at ARM.

Confirmed HH/HL/LH/LL use CW-5 PRESENTATION_CANDLE_PROJECTION_V1 only. Optional within_bars is 1..20, default 6, preventing old pivots from remaining indefinite events.

BS_STATUS_IN accepts NONE, CANDIDATE, READY, OPEN from the current canonical read-only BS state.

## Disabled V1 condition labels

~~~text
SNR_BREAK
SNR_RECLAIM
SNR_RETEST
BLOCKER_CLEARED
~~~

These labels were candidate labels in planning but their trigger semantics are not frozen enough for safe V1 activation. They fail validation explicitly and are not approximated.

## Code safety

Custom JSON is parsed with JSON.parse and strict key/type validation.

Forbidden:

~~~text
eval
Function constructor
free-form expressions
arbitrary JavaScript
shell fields
unknown JSON keys
unknown condition types
~~~

No imported payload executes code.

## Validation and ARM separation

~~~text
paste
→ Validate Import
→ normalized preview
→ operator review
→ ARM CUSTOM PLAN
~~~

Any textarea edit after validation clears the validated plan and disables ARM.

ARM obtains fresh internal source data again. If all conditions are already true at ARM, the import is rejected with CUSTOM_CONDITION_ALREADY_TRUE rather than synthesizing a historical trigger.

## Evaluation sources

ALERT-2 adds no new Binance endpoint.

It reuses internal BOTTRADE endpoints:

~~~text
/api/v2/candidate-alert-snapshot/{symbol}
/api/v2/candidate-chart/{symbol}
~~~

Current Binance Spot documentation was rechecked before implementation. ALERT-2 adds no direct browser Binance call.

## Lifecycle and storage

Custom plans join ALERT-1 browser-local lifecycle:

~~~text
ARMED
TRIGGERED
CANCELLED
EXPIRED
~~~

Limits remain:

~~~text
poll = 5s
max armed alerts = 20
max active symbols = 8
max retained rows = 50
~~~

One-shot is default. Repeat is explicit and uses the existing re-cross latch.

## Authority boundary

~~~text
authority = USER_MANUAL_ALERT
decision_authority = NONE
execution_effect = NONE
canonical_ready = false
automatic_promotion = false
ready_mutation = false
paper_mutation = false
canonical_telegram_signal_mutation = false
be_mutation = false
live_order_change = false
~~~

UI label: CUSTOM PLAN · NOT CANONICAL READY.

Forbidden path:

~~~text
Custom JSON
→ canonical READY
→ PAPER
→ canonical Telegram
→ BE
→ LIVE
~~~

## Validation evidence

~~~text
Python compile = PASS
candidate-workspace.js node --check = PASS
ALERT2/ALERT1/CW6/CW5/CW4/CW3/CW2/CW1/FUI3 = 62 PASS

valid schema normalization = PASS
malformed JSON rejection = PASS
unknown/disabled condition rejection = PASS
invalid LONG geometry = PASS
invalid target ordering = PASS
unknown-key rejection = PASS
PRICE_IN_ZONE exact-one rule = PASS
no eval/Function path = PASS
closed-candle causality = PASS
confirmed-pivot recency = PASS
stale market/BS fail closed = PASS
explicit validation-before-ARM = PASS

isolated HTTP:
ALERT-2 page = PASS
live alert source = PASS
live 15M chart source = PASS
custom-plan metadata = PASS
browser Binance connections = 0
~~~

No full pytest-suite claim; presentation venv does not contain pytest.

## Not included

~~~text
SNR_* custom conditions
BLOCKER_CLEARED custom condition
ALERT-3 Telegram custom delivery
service worker/background delivery
P6 Account Intelligence changes
BS/READY/PAPER/Telegram/BE/LIVE mutations
P1-P5 changes
~~~

## Deployment

ALERT-2 production activation completed from exact merged SHA:

`79a61731cdad77d8b49acc41007e12970254d47d`

Successful cutover evidence:

~~~text
timestamp = 2026-10-02T10:47:52Z
OLD_PRESENTATION = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/a6d54b473fd57d931aa26f71b6a6522b9c828abc
CURRENT_PRESENTATION = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/79a61731cdad77d8b49acc41007e12970254d47d
ROLLBACK_TARGET = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/a6d54b473fd57d931aa26f71b6a6522b9c828abc

STAGE_PARITY = 27/27 PASS
ALERT2_STATIC_PREFLIGHT = PASS
READ_ONLY_ALERT2_PREFLIGHT = PASS
RELEASE_PARITY = 27/27 PASS
ALERT2_HTTP_ACCEPTANCE = PASS
ALERT2_CUSTOM_PLAN_UI = PASS
ALERT2_INTERNAL_SOURCES = PASS
ALERT1_PRESERVED = PASS
CW6_ROOT_PRESERVED = PASS
CW5_WORKSPACE_PRESERVED = PASS
ALERT2_INVALID_PAIR_FAIL_CLOSED = PASS
BROWSER_BINANCE_CONNECTIONS = 0
SEB_WATERMARK_PRESERVED = PASS
FINAL_STATUS = PASS_ALERT2_EXACT_SHA_CUTOVER
~~~

Canonical receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_ALERT2-79a61731-20261002T104752Z/deploy.receipt.txt`

Post-deploy verification confirmed:
- health FRESH / decision_authority NONE;
- ALERT-2 Custom Plan form, strict preview, and explicit ARM surface are live;
- internal alert and chart sources remain read-only;
- ALERT-1, CW-6 root, and CW-5 workspace remain preserved;
- invalid symbols remain fail closed;
- browser Binance connections remain 0.

SEB activation watermark remains `2026-10-01T23:09:25.097436Z`; current verdict remains `KEEP_SHADOW`, `review_sample_sufficient=true`, and `automatic_promotion=false`.

Git main advanced after deployment through P6 A1 secret-path work. The deployed ALERT-2 SHA remains an ancestor of current main.
