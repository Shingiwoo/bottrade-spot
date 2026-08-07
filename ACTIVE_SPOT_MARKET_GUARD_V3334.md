# Active Binance Spot Market Guard — v3.3.34

## Purpose

v3.3.34 prevents historical, halted, or non-executable Binance Spot symbols from entering discovery, SMC shadow, trade-plan construction, READY, or Telegram READY routing.

## Live admission invariants

A live USDT symbol is eligible only when all conditions hold:

- Binance `exchangeInfo.status == TRADING`;
- `quoteAsset == USDT`;
- `isSpotTradingAllowed == true`;
- `LIMIT` and `MARKET` order types are supported;
- bid, ask, bid quantity, and ask quantity are positive;
- the order book is not crossed;
- the 24-hour ticker close time is fresh;
- required closed-candle frames are fresh for their interval.

The live revalidation path never replaces a zero bid or ask with `lastPrice`.

## Freshness defaults

- ticker: 180 seconds;
- 1m: 180 seconds;
- 5m: 600 seconds;
- 15m: 1,800 seconds;
- 1h: 7,200 seconds;
- 4h: 28,800 seconds.

Historical replay remains deterministic and explicitly bypasses the live market guard.

## Multi-timeframe resistance parity

Revalidation merges refreshed execution/setup zones with the full-scan 1H/4H zones. If the executable entry is inside an active resistance zone, canonical room is zero and the signal remains `WAIT_RESISTANCE_BREAK_RETEST`.

## Permanent negative control

`LOKAUSDT_NON_TRADING_STALE_MARKET` must satisfy:

- exchange status `BREAK`;
- not admitted to live universe;
- no SMC shadow delivery;
- no READY signal;
- no READY Telegram delivery.
