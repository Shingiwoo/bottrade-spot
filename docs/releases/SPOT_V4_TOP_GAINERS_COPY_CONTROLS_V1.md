# SPOT V4 Top Gainers Copy Controls V1

Date: 2026-09-28
Status: presentation-only
Canonical behavior change: NO

## Scope

Add icon-only copy controls to the Top Gainers table.

Behavior:
- header icon copies all currently visible Top Gainers coin names for the selected 1H/4H/24H window, up to 10 rows
- each Top Gainers row has its own icon to copy that coin name only
- copied values are base coin names, with trailing `USDT` removed (for example `MARSCOINUSDT` -> `MARSCOIN`, `AUDIOUSDT` -> `AUDIO`)
- names are newline-separated for copy-all
- Top Losers is unchanged
- controls are icon-only; accessible text is supplied through `title` and `aria-label`

## Safety

Presentation only. No Market Mover ranking, resilience classification, candidate admission, READY, Paper, Telegram, BE or live-order behavior changes.

## Validation

- static/UI regression covers copy-all and per-row controls
- JavaScript syntax check required before merge
- root cutover helper verifies cache `10a20` and emits explicit copy-control PASS markers