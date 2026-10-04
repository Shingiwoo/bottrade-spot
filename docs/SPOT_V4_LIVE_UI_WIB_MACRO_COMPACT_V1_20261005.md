# Spot V4 Live UI — WIB + Macro Compact V1

Status: COMPLETE / PRODUCTION CUTOVER PASS
Date: 2026-10-05
Base SHA: 651f0992dafbf59c8410774e9bd88e0825e16b98
Scope: presentation-only

## Problem

The Live Monitor had two operator-facing defects in Window Context:

1. next_event_at_wib was rendered directly from the ISO payload, for example:
   2026-10-06T19:30:00+07:00.
2. weekly_regime was rendered through String(array), producing a long
   comma-delimited internal token line such as
   RATES_RESTRICTIVE,BTC_RECOVERY_UNDER_RESISTANCE,...

The backend payload and M4/M5 authority contracts were correct. Runtime
presentation files were hash-identical to Git main before this change, so this
was not deployment drift.

## Change

### WIB formatter

Added one presentation formatter:

~~~text
formatWibDateTime(...)
timezone = Asia/Jakarta
suffix   = WIB
~~~

Existing localTime() now delegates to it.

The Macro Next Event row now displays a human duration plus a WIB timestamp.
Example shape:

~~~text
1 hari 19j 25m · 06/10/2026 19.30 WIB
~~~

The ISO machine timestamp remains unchanged in /api/v3/live-root.

### Compact Weekly Macro regime

Added:
- humanizeMacroToken();
- macroRegimeTokens();
- compactMacroRegime();
- durationMinutesText().

The operator surface no longer stringifies a regime array directly.

Example canonical tokens:

~~~text
RATES_RESTRICTIVE
BTC_RECOVERY_UNDER_RESISTANCE
POLICY_MINUTES_EVENT_RISK
~~~

render compactly as:

~~~text
Rates Restrictive · BTC Recovery · +1
~~~

Financial conditions and other macro states are humanized only at presentation
time. Canonical values remain unchanged.

Primary-4 macro annotations are also bounded: when an event is within four
hours they show risk + countdown instead of embedding a potentially long event
name.

## SOP alignment

SOP-ANALISIS-CRYPTO-v2.1 requires operational time to be written in WIB. This
change aligns the Live Monitor with that operator contract without changing
machine timestamps.

## Binance documentation recheck

Binance Developer documentation was rechecked before implementation. Current
public Spot market-data documentation still includes GET /api/v3/klines.
This UI change adds no Binance endpoint, browser fetch, collector or order
behavior.

## Validation

~~~text
UI1 targeted                                    = 7/7 PASS
UI1 + M5 + K3 + K4 + K5 + K6 current contracts = 48 PASS / 1 pre-existing K5 fail
Node syntax                                     = PASS
cutover bash syntax                             = PASS
git diff --check                                = PASS
~~~

The single K5 failure is unrelated to this patch: the historical test expects
&reconciliation_only=true in the Custom Signal tracker, while current main
does not contain that literal. UI1 does not modify the tracker.

## Authority boundary

~~~text
API_SCHEMA_CHANGE             = NO
MARKET_COLLECTOR_CHANGE       = NO
PRIMARY4_SELECTION_CHANGE     = NO
CANDIDATE_RANKING_CHANGE      = NO
QUICK_LENS_CHANGE             = NO
BLOCKER_CHANGE                = NO
ALERT_CONDITION_CHANGE        = NO
READY_MUTATION                = NO
PAPER_MUTATION                = NO
CANONICAL_TELEGRAM_MUTATION   = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
~~~

Only fresh-rotation-web.service may be restarted during controlled
presentation cutover.

## Deployment

Root-owned immutable presentation releases require the versioned cutover:

~~~text
deploy/live_ui_ui1_wib_macro/cutover.sh <exact_merge_sha>
~~~

The script requires root and exact SHA, stages exact Git blobs, verifies hash
parity and M5 authority boundaries, checks WIB/compact-macro contracts, creates
an immutable presentation release, switches presentation/current atomically,
restarts only the web presentation service, verifies the three HTTP surfaces,
preserves Unified BS and Custom Signal timers, keeps retired Macro Shadow
inactive, and auto-rolls back presentation on failed acceptance.

CUTOVER_STATUS=PASS_LIVE_UI_UI1_WIB_MACRO_CUTOVER


## Production closeout

Exact Git SHA deployed:

~~~text
20781e48e9461814fff7513fb2d3c4479aaafe42
~~~

Production acceptance:

~~~text
STAGE_PARITY=40/40 PASS
RELEASE_PARITY=40/40 PASS
PRESENTATION_HASH_PARITY=40/40 PASS
READ_ONLY_UI1_PREFLIGHT=PASS
UI1_STATIC_CONTRACT=PASS
MACRO_STATUS=AVAILABLE
ROOT_COMPACT_BYTES=393715
HTTP_LIVE_ROOT=200
HTTP_CANDIDATE=200
HTTP_CUSTOM_SIGNAL_FEED=200
AFTER_SELECTED_COUNT=4
CUSTOM_SIGNAL_RELEASE_UNCHANGED=YES
UNIFIED_BS_TIMER=ACTIVE_ENABLED
CUSTOM_SIGNAL_TIMER=ACTIVE_ENABLED
LEGACY_MACRO_SHADOW_ACTIVE=NO
NEW_BROWSER_FETCH=NO
NEW_SERVICE=NO
NEW_TIMER=NO
PRIMARY4_SELECTION_AUTHORITY_CHANGE=NO
CANDIDATE_RANKING_CHANGE=NO
QUICK_LENS_MACRO_FILTER=NO
MACRO_BLOCKER_AUTHORITY=NO
ALERT_CONDITION_CHANGE=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
FINAL_STATUS=PASS_LIVE_UI_UI1_WIB_MACRO_CUTOVER
~~~

Independent post-cutover verification also confirmed:

~~~text
presentation/current = presentation/releases/20781e48e9461814fff7513fb2d3c4479aaafe42
hash parity          = 40/40
web service          = active / success
Unified BS timer     = active / enabled
Custom Signal timer  = active / enabled
Macro Shadow         = inactive / disabled
M4/M5 authority      = NONE / NONE / NONE
UI authority         = NONE / NONE
~~~

The API intentionally continues to expose the canonical ISO timestamp and
canonical Weekly Macro token array. The browser presentation is responsible for
WIB/human-readable projection, preserving machine-contract stability.

Runtime receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1/ui1_wib_macro.deploy.receipt.txt
~~~

UI1_STATUS=COMPLETE
NEXT_UI_PHASE=ARTI_ISTILAH_V2_SECTORIZED
