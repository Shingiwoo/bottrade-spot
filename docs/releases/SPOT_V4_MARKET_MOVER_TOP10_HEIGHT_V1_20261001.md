# Spot V4 Market Movers Top-10 Height V1

Date: 2026-10-01
Status: **SOURCE READY / EXACT-SHA CUTOVER REQUIRED**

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
