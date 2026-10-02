# Spot V4 — Candidate Workspace UI Refinement V1

Status: **PRODUCTION ACTIVE / EXACT-SHA CUTOVER PASS**
Date: **2026-10-02**
Scope: **P7 Candidate Workspace UI only**

## Source of truth

The operator-provided annotated Candidate Workspace screenshots are the visual target.

The objective is to reduce configuration chrome and give price charts first-class visual priority without changing any trading or alert decision semantics.

## Main workspace hierarchy

~~~text
Header / navigation
Compact symbol command bar
5 market-context metrics
Compact selected-symbol status
Large 3-chart workspace
Footer
~~~

Alert configuration and Candidate Detail are no longer part of the normal page flow.

## Symbol command bar

Implemented:

~~~text
visible SYMBOL label = removed
large Open Candidate button = removed
Enter submit = preserved
input = compact
format helper = info tooltip
Candidate Detail trigger = compact
Alerts = bell icon + saved-count badge
~~~

The format tooltip retains the existing normalization guidance:

~~~text
Binance Spot USDT
Unicode symbol supported
trim + uppercase
MOVR -> MOVRUSDT
币安人生 -> 币安人生USDT
~~~

## Market context

All five existing context metrics remain visible and stable:

~~~text
BTC/USDT
USDT.D
Market freshness
BS freshness
Open count
~~~

## Selected symbol

Visible summary is reduced to:

~~~text
selected symbol
Binance Spot validation
BS Candidate
Current Plan
~~~

Presentation provenance remains in the DOM as screen-reader-only metadata, rather than consuming visual space.

Removed visible cards:

~~~text
Charts
Alerts
~~~

## Alert modal

Alert controls moved from the main page into a modal opened by a bell icon.

Tabs:

~~~text
Create Alert
Custom Plan
Saved Alerts
~~~

All existing ALERT-1 / ALERT-2 field IDs and behavior are preserved.

Saved Alerts behavior:

~~~text
ARMED -> Cancel
TRIGGERED -> Delete allowed
CANCELLED -> Delete allowed
EXPIRED -> Delete allowed
~~~

Delete removes the terminal row from browser localStorage only.

An ARMED alert cannot be deleted directly; it must be cancelled first.

This is storage/lifecycle UI only and does not alter alert trigger semantics.

## Candidate Detail modal

The old inline Candidate Detail disclosure is removed.

A compact Candidate Detail trigger opens a modal containing the same read-only Candidate Detail / BS Plan renderer.

## Dark custom dropdowns

The original native browser option popup produced a light gray/blue system menu in Chromium/Linux despite the dark page theme.

For:

~~~text
Alert Type
Alert Condition
Alert Expiry
~~~

the original select remains as hidden form/state authority while a custom dark trigger/menu mirrors the options and dispatches the existing change event.

This preserves ALERT-1 behavior while removing dependency on native popup styling.

## Chart controls

All three native chart timeframe selects are removed from presentation.

Each chart now uses a compact custom dark timeframe trigger/menu in its own header.

Supported intervals remain unchanged:

~~~text
5M
15M
30M
1H
4H
1D
~~~

Defaults remain:

~~~text
Chart A = 5M
Chart B = 15M
Chart C = 1H
~~~

Per-chart request versioning, stale-request protection and independent refresh behavior remain unchanged.

## Chart size

Desktop chart frame is increased from the previous approximately 300-420px presentation to:

~~~text
min-height = 390px
height = min(48vh, 520px)

wide desktop:
min-height = 430px
height = min(50vh, 560px)
~~~

Mobile uses a single-column chart stack with a 360px minimum and 52vh target.

## Icons

Standard UI icons are sourced from the upstream Bootstrap Icons library and stored locally:

~~~text
bell.svg
chevron-down.svg
x-lg.svg
trash3.svg
info-circle.svg
~~~

No handcrafted icon SVGs were introduced.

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

ALERT-3 remains HOLD by operator request.

## Validation

~~~text
candidate-workspace.js node --check = PASS
py_compile = PASS
git diff --check = PASS

UI1/ALERT2/ALERT1/CW6/CW5/CW4/CW3/CW2/CW1/FUI3
= 72/72 PASS
~~~

New UI tests cover:

~~~text
compact search + tooltip
five market metrics preserved
compact selected-symbol status
Alert modal
Candidate Detail modal
custom dark alert selects
custom chart timeframe menus
larger chart viewport
saved alert badge
terminal alert deletion
ARMED deletion refusal
local icon assets
no browser Binance connection
~~~

Isolated HTTP acceptance:

~~~text
UI1_ISOLATED_HTTP = PASS
UI1_STATIC_ASSETS = PASS
UI1_ALERT2_PRESERVED = PASS
UI1_CW5_CHART_PRESERVED = PASS
BROWSER_BINANCE_CONNECTIONS = 0
~~~

## Rendered QA

Operator explicitly authorized Playwright Chromium download. Chromium and required system dependencies were installed for QA only; no project dependency or package.json change was introduced.

Rendered QA used Playwright 1.63.0 against the isolated feature preview.

~~~text
desktop 1600x1000 = PASS
desktop full-page = PASS
mobile 390x844 = PASS
mobile alert modal = PASS
alert dark dropdown open-state = PASS
chart timeframe menu open-state = PASS
Candidate Detail modal = PASS
Saved Alerts terminal delete UI = PASS
ARMED Cancel UI = PASS
console/page runtime errors = NONE after fix
~~~

Browser interaction suite:

~~~text
desktop + mobile = 2/2 PASS
~~~

During rendered QA, one refactor-only JavaScript issue was found:

~~~text
ReferenceError: CHART_LABELS is not defined
~~~

It was corrected by deriving the displayed timeframe label directly from the interval string. Source regression remained 72/72 PASS after the fix.

## Unicode Binance symbol repair

Candidate Workspace frontend previously rejected non-ASCII symbols because normalization used an ASCII-only regular expression.

Old behavior:

~~~text
^[A-Z0-9]+$
~~~

Current behavior:

~~~text
^[Unicode Letter or Number]+$
~~~

Implemented with JavaScript Unicode property escapes while retaining trim, uppercase and automatic USDT suffix behavior.

Verified examples:

~~~text
MOVR -> MOVRUSDT
币安人生 -> 币安人生USDT
币安人生USDT -> 币安人生USDT
MOVR/USDT -> rejected
~~~

Official Binance Spot exchangeInfo was checked live and returned 币安人生USDT with status TRADING. Binance Spot documentation also explicitly supports symbol names containing non-ASCII characters encoded in UTF-8.

Runtime/backend verification:

~~~text
/api/v2/candidate-workspace/币安人生USDT = 200
/api/v2/candidate-alert-snapshot/币安人生USDT = 200
/api/v2/candidate-chart/币安人生USDT?interval=15m = 200
~~~

Chromium input test:

~~~text
type 币安人生
press Enter
normalized result = 币安人生USDT
Binance validation = VALID
5M / 15M / 1H charts = loaded
~~~

## Production exact-SHA cutover

Production activation completed successfully from exact merged SHA:

~~~text
DEPLOY_SHA = 4ec279660cfb5f07843e7e757dcd8cb72c6736e3
FINAL_STATUS = PASS_UI_REFINEMENT_V1_EXACT_SHA_CUTOVER
CURRENT_PRESENTATION = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/4ec279660cfb5f07843e7e757dcd8cb72c6736e3
ROLLBACK_TARGET = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/79a61731cdad77d8b49acc41007e12970254d47d
RECEIPT = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_UI_REFINEMENT_V1-4ec27966-20261002T202620Z/deploy.receipt.txt
~~~

Cutover acceptance:

~~~text
STAGE_PARITY = 32/32 PASS
UI_REFINEMENT_STATIC_PREFLIGHT = PASS
READ_ONLY_UI_UNICODE_PREFLIGHT = PASS
RELEASE_PARITY = 32/32 PASS
UI_REFINEMENT_HTTP_ACCEPTANCE = PASS
UNICODE_SYMBOL_WORKSPACE = PASS
UNICODE_SYMBOL_ALERT_SOURCE = PASS
UNICODE_SYMBOL_CHARTS_5M_15M_1H = PASS
ALERT1_ALERT2_PRESERVED = PASS
CW6_ROOT_PRESERVED = PASS
CW5_CHARTS_PRESERVED = PASS
BROWSER_BINANCE_CONNECTIONS = 0
SEB_WATERMARK_PRESERVED = PASS
~~~

Post-deploy verification independently reconfirmed health FRESH, decision_authority NONE, Unicode workspace/alert/chart PASS, browser Binance connections 0, and unchanged SEB safety invariants.

ALERT-3 remains HOLD by operator request.

