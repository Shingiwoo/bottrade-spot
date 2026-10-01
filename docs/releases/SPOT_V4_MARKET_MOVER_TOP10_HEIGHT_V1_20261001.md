# Spot V4 Market Movers Top-10 Height V1

Date: 2026-10-01
Status: **DEPLOYED / PASS**

## Problem

The Market Movers renderer already returns only Top 10 per side, but Final Live UI V3 inherited a `max-height:220px` desktop cap. At desktop width this hid rows 8–10 behind vertical scrolling.

## Fix

- Desktop Market Movers table wrapper: `max-height:none; overflow-y:visible`.
- Mobile <=900px: `max-height:320px; overflow-y:auto`.
- Data renderer remains `(rows || []).slice(0, 10)`.
- CSS asset bumped to `app.css?v=10a34`.
- No ranking, Market Mover stream, BS, READY, PAPER, BE, Telegram, or execution logic changes.

## Verification

- 1H: 10 Gainers / 10 Losers.
- 4H: 10 Gainers / 10 Losers.
- 24H: 10 Gainers / 10 Losers.
- Source/UI compatibility regression: 154/154 PASS before deployment-script tests.
- Production warm mover stream: connected, non-stale; backend connection 1; browser connection 0.

## Deployment

Prepared script: `deploy/market_mover_top10_height_v1/cutover.sh`.

The script is root-only, exact-SHA Git-first, creates an immutable presentation release, verifies file parity, restarts only `fresh-rotation-web.service`, preserves current SonarV2 route, and auto-rolls back on failed acceptance.

## First cutover attempt / preflight fix

The first root cutover attempt stopped before runtime mutation with:

```text
FINAL_STATUS=FAIL_MARKET_MOVER_TOP10_HEIGHT_PRECUTOVER_NO_RUNTIME_CHANGE
```

Cause:

```text
grep: Unmatched [, [^, [:, [., or [=
```

The script was checking the literal JavaScript renderer expression `(rows || []).slice(0, 10)` using basic-regex `grep -q`. The empty square brackets are valid JavaScript but invalid as a grep character class.

Fix:

```text
literal source checks -> grep -Fq --
```

The failed attempt occurred before immutable release creation/cutover. Production remained unchanged. A new merged exact SHA is required for the corrected root cutover.

## Production closeout

Deployed exact SHA:

```text
51f50d45d04d7a0dc3420e10704cac06c844515f
```

Previous presentation:

```text
7e471771b4c4f20dcdbd9e759ebdeaecc6fa080f
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_MARKET_MOVER_TOP10_HEIGHT_V1-51f50d45-20261001T062027Z/deploy.receipt.txt
```

Rollback:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_MARKET_MOVER_TOP10_HEIGHT_V1-51f50d45-20261001T062027Z/rollback.sh
```

Final cutover evidence:

```text
SCRIPT_PROVENANCE = PASS
STAGE_PARITY = 21/21 PASS
TOP10_VIEW_CONTRACT = PASS
RELEASE_PARITY = 21/21 PASS
HTTP_ACCEPTANCE = PASS
MOVER_EVENT_AGE_MS = 370
MOVER_BACKEND_CONNECTIONS = 1
MOVER_BROWSER_BINANCE_CONNECTIONS = 0
BE_TIMERS_ENABLED = 0
FINAL_STATUS = PASS_MARKET_MOVER_TOP10_HEIGHT_V1_EXACT_SHA_CUTOVER
```

Independent warm audit after cutover:

```text
root HTTP = 200
app.js = 10a37
app.css = 10a34
desktop Market Movers max-height = none
desktop Market Movers overflow-y = visible
mobile Market Movers max-height = 320px
mobile Market Movers overflow-y = auto

1H = 10 Gainers / 10 Losers
4H = 10 Gainers / 10 Losers
24H = 10 Gainers / 10 Losers

warm mover event age = 210ms
backend Binance connections = 1
browser Binance connections = 0

root p50 = 2.45ms
compact root p50 = 10.56ms
Market Movers p50 = 9.29ms
SonarV2 p50 = 3.72ms
```

Service and safety after deployment:

```text
fresh-rotation-web.service = active/running
Result = success
ExecMainStatus = 0
Unified BS timer = active
Signal Dev PAPER timer = active
BE timers enabled = 0
Unified BS restart = NO
Signal Dev restart = NO
fresh-rotation-web restart = YES
```

The deployed presentation remains pinned to exact SHA `51f50d45d04d7a0dc3420e10704cac06c844515f`. Any later docs-only commit does not require redeployment.
