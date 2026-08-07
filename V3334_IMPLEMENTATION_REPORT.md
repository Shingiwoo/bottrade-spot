# Coin Screener v3.3.34 Implementation Report

## Incident basis

v3.3.33 emitted a live `READY_SIGNAL` for `LOKAUSDT` even though Binance classified the symbol as `BREAK`, the executable bid/ask were zero, and the trigger candle came from 2025. The same record also exposed a top-level READY state while its nested pre-pump state still carried `WAIT_RETEST` evidence.

## Implemented controls

1. Active Binance Spot universe from `exchangeInfo`.
2. Fail-closed live order-book validation.
3. Ticker and closed-candle freshness gates.
4. No zero-book fallback to last price.
5. Merged 5M/15M/1H/4H resistance parity during revalidation.
6. Canonical final READY invariants and consistent pre-pump state.
7. Non-destructive v3.3.33 migration with lifecycle archive/reset.
8. Permanent LOKA negative control and synthetic tests.

## Compatibility

Historical replay and legacy synthetic fixtures remain explicit non-live contexts. Production Binance ticker rows are annotated with `_market_guard_required=true`, so live paths cannot bypass the market guard.

## Acceptance target

- `281 passed`;
- manifest integrity zero errors;
- extracted-package verifier exit code zero;
- `PASS_V3334_ACTIVE_SPOT_FRESHNESS_HTF_PARITY`.
