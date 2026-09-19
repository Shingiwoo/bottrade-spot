# Market Context Contract

OWNER: `V4 market-context authority`

INPUT: BTC, USDT.D, coin relative strength, volatility and relevant HTF observations.

OUTPUT: market regime/context fields only.

MAY NOT: create entry, change strategy/profile, set targets, emit READY, or execute orders.

All context used by a canonical decision must be point-in-time causal.


## Source-neutral decision identity — v1.1

A market-context observation consumed by an MSP decision snapshot must preserve the native owner identity:

```text
MACRO_SCALP_V1  -> detection_id
CONTINUATION_V4 -> generation_id
```

The normalized envelope is `SPOT_V4_CAUSAL_MARKET_CONTEXT_V1` and carries `source_identity_type` plus `source_identity`.

For prospective Continuation signals, context is captured from Binance Spot closed candles and the causal USDT.D history as-of `decision_at`, before the decision snapshot freeze. The analysis/export layer may not perform a later macro-tree lookup to fill a missing snapshot context.

This addition has observation authority only and does not become an admission, READY, target, Telegram or execution gate.
