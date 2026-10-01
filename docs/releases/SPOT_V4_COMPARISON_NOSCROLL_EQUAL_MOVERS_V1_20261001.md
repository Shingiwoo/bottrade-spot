# Spot V4 Comparison No-Scroll + Equal Market Movers V1

Date: 2026-10-01
Status: **SOURCE READY / EXACT-SHA CUTOVER REQUIRED**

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
