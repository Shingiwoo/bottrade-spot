# Market Context Contract

OWNER: `V4 market-context authority`

VERSION: **1.3.0**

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


## Required-context completeness — v1.2

USDT.D is retained as market telemetry, but when its own policy is:

```text
NOT_APPLIED_TELEMETRY_ONLY_V1
```

it cannot make an otherwise complete causal market context incomplete.

Required context for the current Unified BS decision path is:

```text
BTC causal context
+ coin closed-bar context
+ coin-vs-BTC relative strength
+ causal boundary verification
```

USDT.D remains attached as telemetry:

```text
usdt_d_available
usdt_d_context_complete
usdt_d_sample_at
usdt_d_unavailable_reason
usdt_d_riskoff
```

but while policy is telemetry-only:

```text
usdt_d_gate_applied = false
```

If a future reviewed contract promotes USDT.D to a canonical gate, the policy
must change explicitly and an incomplete required USDT.D context must again fail
closed.

This change is a semantic bug fix. It does not relax entry, risk, anti-chase,
qualification, target, or READY thresholds.


## Unified USDT.D refresh ownership — v1.3

USDT.D freshness is owned by Unified Market Context itself.

```text
Unified BS scheduler
→ Unified Market Context
→ refresh USDT.D once
→ append causal history
→ derive 5M / 15M / 1H / 4H / 1D locally
→ freeze point-in-time context
```

The active Market Context consumer must not depend on a retired/independent
scheduler merely to keep USDT.D fresh.

Provider order:

```text
CoinPaprika public endpoint
→ CoinGecko /global fallback
→ last-known-good local history
```

CoinGecko Demo API key is read only from backend environment variables:

```text
COINGECKO_DEMO_API_KEY
COINGECKO_API_KEY   # compatibility alias
```

When no key is configured, current runtime may use explicitly labelled
`KEYLESS_COMPAT` fallback if the public endpoint still accepts it. This mode
is observable and is not treated as equivalent to configured Demo auth.

One provider snapshot is fetched per bounded Unified Market Context cadence.
5M/15M/1H/4H/1D are derived from the persisted local series and do not generate
one external request per timeframe.

A timeframe is ready only when causal history around its requested lookback is
continuous. A long collector gap must not make a newly restored point appear
mature at every timeframe.

Current USDT.D authority remains:

```text
policy             = NOT_APPLIED_TELEMETRY_ONLY_V1
decision_authority = NONE
ready_mutation     = false
execution_effect   = NONE
```

The original V1 opposition-oriented classifier is retained only as legacy
compatibility telemetry and is no longer the active research/promotion model.

## Market Pressure → Coin Response → Resilience — V2

BTC and USDT.D are context, not a blanket hard gate.

The active research interpretation is:

```text
BTC pressure + USDT.D direction
→ observe coin response
→ measure coin-vs-BTC relative strength
→ classify resilience / leadership
```

Timeframe policy:

```text
5M  = primary / earliest response
15M = tactical confirmation
1H  = context confirmation
```

The 5M coin/BTC return is derived from the same already-fetched closed 5M
candles. No additional per-symbol Binance request is introduced.

When BTC is down while USDT.D is rising, response classes are observational:

```text
RISING_AGAINST_PRESSURE
HOLDING_AGAINST_PRESSURE
DECLINING_LESS_THAN_BTC
TRACKING_BTC
UNDERPERFORMING_BTC
```

These are summarized into:

```text
COUNTER_MARKET_LEADER
DEFENSIVE_OUTPERFORMER
RELATIVE_OUTPERFORMER
MARKET_FOLLOWER
UNDERPERFORMER
NOT_TESTED_RISK_OFF
```

Authority remains:

```text
hard_gate          = false
ranking_hint_only  = true
used_for_decision  = false
decision_authority = NONE
ready_mutation     = false
execution_effect   = NONE
```

The former `SPOT_V4_USDTD_SHADOW_QUALITY_EVIDENCE_V1` forward cohort is
frozen for audit history and is not continued toward its old opposition
promotion gate.
