# Spot V4 — Candidate Workspace CW-6 Root Navigation V1

Status: **PRODUCTION ACTIVE / EXACT-SHA CUTOVER PASS**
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

CW-6 production activation completed from exact merged SHA:

`c2d939a76ada7086ecf7dac9e6865631a13f3b78`

Successful cutover evidence:

~~~text
timestamp = 2026-10-02T08:24:11Z
OLD_PRESENTATION = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/b78c028d9e45f5e09bb909a24281de9602d6e1a8
CURRENT_PRESENTATION = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/c2d939a76ada7086ecf7dac9e6865631a13f3b78
ROLLBACK_TARGET = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/b78c028d9e45f5e09bb909a24281de9602d6e1a8

STAGE_PARITY = 26/26 PASS
CW6_STATIC_PREFLIGHT = PASS
READ_ONLY_APP_PREFLIGHT = PASS
RELEASE_PARITY = 26/26 PASS
CW6_ROOT_HTTP_ACCEPTANCE = PASS
CW6_CANDIDATE_DETAIL_REMOVED = PASS
CW5_WORKSPACE_PRESERVED = PASS
BROWSER_BINANCE_CONNECTIONS = 0
SEB_WATERMARK_PRESERVED = PASS
FINAL_STATUS = PASS_CW6_EXACT_SHA_CUTOVER
~~~

Canonical receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_CW6-c2d939a7-20261002T082411Z/deploy.receipt.txt`

Post-deploy verification confirmed:
- health FRESH / decision_authority NONE;
- root Candidate Detail remains absent;
- Candidate Workspace CW-5 charts/overlays remain available;
- browser Binance connections remain 0.

Git main later advanced through P1.4 documentation to `76ef5f6b5529fab5051f499723c176dd5f65b528`. Deployed CW-6 SHA remains an ancestor of current main.

SEB activation watermark remains `2026-10-01T23:09:25.097436Z`. Current forward evidence remains `KEEP_SHADOW`, `review_sample_sufficient=true`, and `automatic_promotion=false`; no READY/PAPER/Telegram/BE/LIVE mutation was introduced by CW-6.
