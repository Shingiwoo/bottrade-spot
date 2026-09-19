# Market Context Contract

OWNER: `V4 market-context authority`

INPUT: BTC, USDT.D, coin relative strength, volatility and relevant HTF observations.

OUTPUT: market regime/context fields only.

MAY NOT: create entry, change strategy/profile, set targets, emit READY, or execute orders.

All context used by a canonical decision must be point-in-time causal.
