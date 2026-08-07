# v3.3.10 WBTC Exclusion

## Defect

`WBTCUSDT` entered the altcoin universe and was promoted to
`READY_SIGNAL`, despite representing a wrapped BTC benchmark proxy.

Its emitted plan was also structurally invalid:

- entry zone: 66096.663–66494.437
- invalidation: 66130.7

The invalidation sat inside the entry zone.

## Resolution

1. `WBTC` is part of `BENCHMARK_PROXY_ASSETS`.
2. `get_all_tickers()` removes it before main/pump candidate selection.
3. READY_SIGNAL requires invalidation below the lower entry-zone bound.
4. Invalid geometry fails closed as `INVALID_TRADE_PLAN`.
