# Capital Rotation V2 — A3 Multi-Horizon RS Projection

**Date:** 2026-10-08
**Scope:** Session 03 / PR A3 from PR #965
**Base main:** e840edb8f5131b4e2ff19f5612dda3b3d2105078
**Decision authority:** NONE
**Execution effect:** NONE
**Production runtime mutation:** NO

## Objective

Expose the planned research RS horizons without creating a second market-data
collector or changing Capital Rotation scoring/state policy.

## Reuse-first source audit

Existing Spot sources already provide:

~~~text
Unified Market Context
  RS 15M / 1H / 4H
  slope 15M / 1H

Causal Market Context
  5M history = 100 bars
  15M history = 60 bars
~~~

The 5M history is already sufficient for current and previous 4H returns.
The existing 15M request can provide 24H from the same endpoint by widening
its limit to 120 bars.

Therefore A3 does not use Fresh Rotation as a second semantic owner for 24H
RS and does not call Futures at runtime.

## Implementation

Market-context additions:

~~~text
ret_4h_prev_pct
ret_24h_pct
btc_ret_4h_prev_pct
btc_ret_24h_pct

coin_vs_btc_24h_pct_points
rs_slope_4h_pp
relative_strength_multi_horizon_complete
~~~

Capital Rotation projection:

~~~text
rs_15m_vs_btc_pct
rs_1h_vs_btc_pct
rs_4h_vs_btc_pct
rs_24h_vs_btc_pct
rs_15m_slope
rs_1h_slope
rs_4h_slope
~~~

Schema transitions:

~~~text
Causal Market Context  1.2.0 -> 1.3.0
Unified Market Context 1.6.0 -> 1.7.0
Capital Rotation Live  1.1.0 -> 1.2.0
~~~

## Scoring non-regression

A3 deliberately leaves:

~~~text
live_rs_score input = coin_vs_btc_1h_pct_points
~~~

unchanged.

The new horizons/slopes are observability/research projection only. They do
not alter weights, thresholds, state classifier implementation, evidence
gates, or downstream authority.

## Missing data

New projection fields remain explicit null when an older/partial source row
does not contain them. A valid 1H source remains usable for the existing 1H
score; A3 does not fabricate missing 24H or 4H slope values.

## SOP V2.1 alignment

SOP-ANALISIS-CRYPTO-v2.1 requires RS vs BTC as mandatory evidence, including
1H/4H/24H context, and separates static RS from forward RS slope. A3 exposes
that evidence family while preserving the separation between data packet /
telemetry and final reasoning/entry authority.

## Binance verification

Official Binance Spot documentation rechecked on 2026-10-08 confirms:

~~~text
GET /api/v3/klines
request weight = 2
limit max = 1000
15m / 1h / 4h supported
klines uniquely identified by open time
~~~

A3 changes only the existing 15M request limit 60 -> 120; the endpoint,
interval family, and request count remain unchanged.

## Validation

Focused A3/source suite:

~~~text
28 PASS
~~~

Broad Capital Rotation + Causal/Unified Market Context regression:

~~~text
106 PASS
1 SKIP
~~~

Warnings are the existing NumPy/Pandas generic-timedelta deprecation warnings
inside old market-context test fixtures.

## Safety

~~~text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
PRODUCTION_RUNTIME_MUTATION=NO
~~~

## Acceptance

- [x] Existing Spot market context reused.
- [x] RS 15M/1H/4H/24H exposed.
- [x] RS slope 15M/1H/4H exposed.
- [x] No second market-data collector.
- [x] No additional per-symbol request family.
- [x] No Futures runtime dependency.
- [x] Missing fields remain explicit null.
- [x] Existing 1H RS scoring input unchanged.
- [x] No state-promotion threshold change.
- [x] Documentation updated.

**A3 verdict: PASS_SOURCE — ready for PR review/merge.**

Next bounded session from PR #965: **B1 — adapt existing Fast Qualification
structure evidence into Capital Rotation contract.**
