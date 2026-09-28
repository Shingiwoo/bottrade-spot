# SPOT V4 Full Pair Copy + RLUSD Stablecoin Exclusion V1

Date: 2026-09-28
Status: implementation

## Scope

Two operator-requested corrections:

1. Top Gainers copy controls now copy the full Binance pair symbol, including the `USDT` quote suffix.
2. `RLUSD` is added to the canonical stablecoin exclusion set so `RLUSDUSDT` cannot enter Spot V4 crypto discovery, Market Movers, READY transport, or downstream signal surfaces that consume `is_excluded_spot_symbol`.

## Copy contract

Examples:
- `UUSDT` copies as `UUSDT`
- `AUDIOUSDT` copies as `AUDIOUSDT`
- copy-all remains one full pair symbol per line
- both the header copy-all icon and per-row copy icon use the same full-symbol contract

This supersedes the V1 copy-control behavior that removed the trailing `USDT` suffix.

## RLUSD exclusion

`RLUSD` was already present in the Phase-B historical stable/fiat exclusion set. This change aligns the canonical runtime `STABLECOINS` set with that existing classification.

Runtime contract:
- `RLUSD` is exact-member excluded
- `RLUSDUSDT` -> excluded
- unrelated symbols are not suffix/prefix-blocked heuristically
- filtering remains exact base-asset membership through `is_excluded_spot_symbol`

## Authority / impact

This is a canonical universe-eligibility correction for RLUSD only. It does not change strategy scoring, entry rules, READY rules, Paper lifecycle, BE logic, or live-order authority.

UI copy formatting is presentation-only.

## Validation

- full-symbol copy static/UI regression
- canonical stablecoin membership regression
- READY/Telegram excluded-asset transport regression
- false-positive control for `RLUSDXUSDT`
- Python and JavaScript syntax checks