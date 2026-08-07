# v3.3.13 Historical READY State Machine

## Contract

A historical READY is produced only at a closed 15M checkpoint where:

- close >= trigger;
- close is inside the original entry zone;
- invalidation has not been touched before the checkpoint;
- canonical TP1 is at least 4%;
- canonical R:R is at least 2;
- severe chase is false.

A close above the entry zone does not generate READY. The state machine
waits for a non-chase retest. If TP1 is touched first, the terminal state
is `PUMP_COMPLETED_BEFORE_READY`.

## Before-pump proof

`before_pump_complete=true` requires the post-READY one-minute future peak
to reach canonical TP1. The peak timestamp is represented as a one-minute
candle window; no false exact intraminute timestamp is claimed.

## Outcome ordering

After READY, the signal is considered filled at the READY candle close.
Stop and TP1 are resolved on one-minute candles. A candle touching both
boundaries is disambiguated with ordered Binance aggregate trades. Missing
aggregate trades fail closed as `AMBIGUOUS_AGG_TRADES_GAP`.

## Plan expiry

`plan_valid_until = as_of + --replay-hours`.
This is an explicit operator policy, not an inferred market constant.
