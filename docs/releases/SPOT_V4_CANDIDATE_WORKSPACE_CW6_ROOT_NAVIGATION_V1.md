# Spot V4 — Candidate Workspace CW-6 Root Navigation V1

Status: **GIT IMPLEMENTED / VALIDATED / PRODUCTION CUTOVER PENDING**
Date: **2026-10-02**
Scope: **P7 Candidate Workspace / CW-6 only**

## Objective

Complete the transition from root-page Candidate Detail to the dedicated Candidate Workspace.

~~~text
candidate row click
→ /candidate?symbol=<SYMBOL>&source=<PRESENTATION_SOURCE>
~~~

## Root surfaces routed

~~~text
Sonar Current Pulse
Sonar Recent Strong
Market Gainers
Market Losers
Rotation Source
Trade Decision Board READY / OPEN_CONTEXT / CANDIDATE / EARLY_EVIDENCE
Open PAPER Positions
FAST / MEDIUM / HOLD horizon projection
Rotation Review replacement candidate
~~~

## Root cleanup

Removed from root HTML:

~~~text
Candidate Detail panel
Open Chart transition button
Show Detection Evidence
Show Full Structure
Show Extended Targets
Clear
Copy Detail
detail container
~~~

Normal root load no longer calls renderSelectedDetail() and no longer touches removed detail DOM in its error path.

Legacy detail helper functions remain inert source code in this bounded CW-6 change. They are not wired to root candidate clicks.

## Candidate Workspace preservation

~~~text
3 same-symbol charts
default 5M / 15M / 1H
independent 5M / 15M / 30M / 1H / 4H / 1D selectors
SnR + HH/HL/LH/LL presentation overlays
PRESENTATION_CANDLE_PROJECTION_V1
decision_authority = NONE
execution_effect = NONE
browser Binance connections = 0
~~~

## Binance review

Latest Binance Spot API changelog rechecked on 2026-10-02. CW-6 is presentation routing only and adds no Binance endpoint, websocket, account, or execution dependency.

## Validation

~~~text
app.js node --check = PASS
CW6/CW5/CW4/CW3/CW2/CW1/FUI3 scoped regression = 45 PASS
isolated root HTTP = PASS
Candidate Detail absent = PASS
root app.js asset v10a43 = PASS
Candidate Workspace CW-5 preserved = PASS
health decision_authority = NONE
~~~

No full pytest-suite claim; the presentation venv does not contain pytest.

## Deployment

Production remains on CW-5 until exact-SHA CW-6 cutover passes parity, root-navigation acceptance, workspace preservation, browser Binance connection guard, SEB watermark preservation, and rollback safety.
