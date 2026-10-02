# Spot V4 — Candidate Workspace UI Refinement V1

Status: **SOURCE IMPLEMENTED / STATIC VALIDATION PASS / RENDERED QA BLOCKED / NOT DEPLOYED**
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
Binance Spot USDT only
trim + uppercase
MOVR -> MOVRUSDT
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

## Rendered QA blocker

Build Web Apps / Data Visualization QA requires a real rendered browser comparison.

Current environment:

~~~text
Browser plugin = unavailable
Playwright CLI = 1.63.0
Chromium binary = unavailable
Firefox binary = unavailable
WebKit/browser runtime = unavailable
~~~

Attempting Playwright Chromium screenshot fails before page launch because the executable is absent.

No browser runtime was downloaded or installed automatically.

Therefore:

~~~text
desktop screenshot = BLOCKED
mobile screenshot = BLOCKED
interaction screenshot proof = BLOCKED
visual fidelity sign-off = NOT CLAIMED
production cutover = NOT AUTHORIZED
~~~

## Required next gate

Before merge/deploy:

1. use an already available browser runtime or explicitly authorize Playwright Chromium download;
2. capture desktop reference-size rendering;
3. capture mobile portrait rendering;
4. test bell -> modal -> tabs;
5. test custom alert dropdown open/select;
6. test terminal saved-alert delete;
7. test Candidate Detail modal;
8. test each chart custom timeframe menu;
9. inspect console errors;
10. fix any P0/P1/P2 visual issues and rerun 72-test regression.

Only after that gate passes should this branch be merged and deployed from exact SHA.
