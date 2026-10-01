# Spot V4 Comparison No-Scroll + Equal Market Movers V1

Date: 2026-10-01
Status: **DEPLOYED / PASS**

## Requested UI change

1. Trade Decision Board should not use internal scroll on desktop.
2. Rotation Candidates should not use internal scroll on desktop.
3. Top Losers row height should match Top Gainers.

## Implementation

- Desktop comparison panels use auto height.
- Desktop comparison wrapper uses `overflow-x:hidden` and `overflow-y:visible`.
- Trade Decision Board and Rotation Candidates use `width:100%`, `min-width:0 !important`, and `table-layout:fixed` on desktop.
- Cell content may wrap on desktop so the tables fit without horizontal scroll.
- At <=620px, the comparison wrapper remains bounded to 360px with scroll and restores the previous minimum table widths.
- Market Movers body rows use a shared `height:27px`.
- Existing bounds are unchanged: Trade Decision Board <=8 rows; Rotation Candidates <=10 rows; Market Movers <=10 rows per side.
- CSS asset: `app.css?v=10a35`.

## Safety

Presentation-only. No changes to BS, canonical READY, PAPER lifecycle, Telegram, BE, LIVE order authority, scheduler ownership, ranking semantics, or Binance stream ownership.

## Deployment

Prepared exact-SHA root cutover: `deploy/comparison_noscroll_equal_movers_v1/cutover.sh`.

The script uses Git exact-SHA staging, file parity, immutable release, restart of `fresh-rotation-web.service` only, HTTP acceptance, and automatic rollback.

## Production closeout

Deployed exact SHA:

```text
babb063955cbdb80d73413f0aa6bfe1f57460b62
```

Previous presentation:

```text
51f50d45d04d7a0dc3420e10704cac06c844515f
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_COMPARISON_NOSCROLL_EQUAL_MOVERS_V1-babb0639-20261001T081723Z/deploy.receipt.txt
```

Rollback:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_COMPARISON_NOSCROLL_EQUAL_MOVERS_V1-babb0639-20261001T081723Z/rollback.sh
```

Cutover evidence:

```text
SCRIPT_PROVENANCE = PASS
STAGE_PARITY = 21/21 PASS
LAYOUT_VIEW_CONTRACT = PASS
RELEASE_PARITY = 21/21 PASS
HTTP_ACCEPTANCE = PASS
ROTATION_ROWS = 10
MOVER_EVENT_AGE_MS = 531
MOVER_BACKEND_CONNECTIONS = 1
MOVER_BROWSER_BINANCE_CONNECTIONS = 0
BE_TIMERS_ENABLED = 0
FINAL_STATUS = PASS_COMPARISON_NOSCROLL_EQUAL_MOVERS_V1_EXACT_SHA_CUTOVER
```

Independent warm audit:

```text
root HTTP = 200
app.js = 10a37
app.css = 10a35

Trade Decision Board desktop:
  panel height = auto
  internal horizontal scroll = removed
  internal vertical scroll = removed

Rotation Candidates desktop:
  panel height = auto
  internal horizontal scroll = removed
  internal vertical scroll = removed
  current rows = 10

Market Movers:
  shared body row height = 27px
  1H = 10 Gainers / 10 Losers
  4H = 10 Gainers / 10 Losers
  24H = 10 Gainers / 10 Losers
  warm mover event age = 34ms
  backend Binance connections = 1
  browser Binance connections = 0

warm p50:
  root = 3.15ms
  compact root = 15.54ms
  Market Movers = 14.0ms
  SonarV2 = 2.68ms
```

Service/safety after deployment:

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

This closeout is documentation-only. Production remains pinned to deployed exact SHA `babb063955cbdb80d73413f0aa6bfe1f57460b62` until a future intentional Git-first cutover.
