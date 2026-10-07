# Capital Rotation V2 — A2 Causal Live RS Adapter

**Date:** 2026-10-08
**Scope:** Session 02 / PR A2 from PR #965
**Base main:** 38e4f93922ed93c2c20780f2fe8c9398c8070c2e
**Runtime inspected:** /home/coin_screener_v4_0_0_rc1_1
**Decision authority:** NONE
**Execution effect:** NONE

## 1. Objective

Repair the existing Capital Rotation 1H Live RS evidence path without adding
another RS engine.

A1 established Unified/Causal Market Context as the existing Spot semantic
owner. A2 implements only the adapter/wiring contract.

## 2. Source and semantics

Source:

~~~text
SPOT_V4_UNIFIED_MARKET_CONTEXT_V1
schema 1.6.0
relative_strength.coin_vs_btc_1h_pct_points
~~~

Semantics:

~~~text
RS_1H = coin_return_1h_pct - btc_return_1h_pct
~~~

Capital Rotation does not independently recalculate the return pair.
Futures remains semantic/parity reference only and is not imported or called
at runtime.

## 3. Adapter rules

The adapter joins Unified Market Context to Capital Rotation by normalized
symbol and retains available opportunity_id and market_context_id.

A source row is accepted only when:

~~~text
causal_boundary_verified = true
observed_at <= evaluated_at
market_data_as_of <= evaluated_at
age(market_data_as_of) <= 900 seconds
coin closed-bar cutoff is valid and <= market_data_as_of
BTC closed-bar cutoff is valid and <= market_data_as_of
coin_vs_btc_1h_pct_points is finite
~~~

The 900-second bound reuses the existing Capital Rotation STALE_LIVE
boundary. A2 does not create a second freshness policy.

If no admissible source exists:

~~~text
live_rs_1h_pct_points = null
live_rs_score = null
~~~

There is no zero fill, rank proxy, 24H-gain proxy, or fallback to the sparse
Sonar RS field.

## 4. Provenance

Capital Rotation live-context schema advances:

~~~text
1.0.0 -> 1.1.0
~~~

Per-symbol source provenance now carries:

~~~text
rs_source_model
rs_source_schema_version
rs_source_status
rs_source_opportunity_id
rs_source_market_context_id
rs_observed_at
rs_market_data_as_of
rs_coin_closed_bar_cutoff_at
rs_btc_closed_bar_cutoff_at
rs_source_age_seconds
rs_source_max_age_seconds
rs_semantics
rs_value_1h_pct_points
~~~

The raw accepted value is also exposed as live_rs_1h_pct_points.

## 5. Runtime evidence before mutation

The active VPS source was inspected read-only.

At the source check:

~~~text
UMC contexts               = 72
UMC unique symbols          = 72
causal RS 1H rows           = 72
duplicate symbols           = 0
future rows                 = 0
~~~

A later frozen same-input parity snapshot produced:

~~~text
old Unified Sonar RS non-null = 0
A2 Live RS non-null            = 73
A2 live-context symbols        = 313
A2 RS source status            = AVAILABLE 73 / MISSING 240
~~~

A bounded full-shadow dry-run wrote only to /mnt/spot/ext/tmp and produced:

~~~text
Capital Rotation candidates = 390
candidate Live RS coverage   = 72 / 390
taxonomy coverage            = 100%
decision authority           = NONE
execution effect             = NONE
~~~

Downstream action counts remained unchanged in that dry-run.

## 6. Validation

New adapter tests cover causal source present, missing-source null semantics,
stale rejection, future rejection, conflicting Sonar RS ignored, and
field-level provenance.

~~~text
97 passed
1 skipped
~~~

The existing 5067 warnings come from the pre-existing NumPy/Pandas timedelta
deprecation path in Unified Market Context tests and are not introduced by A2.

## 7. Binance API verification

Official Binance Spot documentation was rechecked before implementation.
The existing source remains compatible with GET /api/v3/klines, the 15m/1h/4h
intervals, and kline identity by open time. No Binance collector change is
required.

## 8. Safety / unchanged contracts

A2 intentionally does not change Capital Rotation weights, thresholds, state
classifier implementation, taxonomy, READY authority, PAPER authority,
Telegram, BE handoff, or live-order behavior.

Restoring a previously missing scoring input can change research shadow scores
and research shadow states. That is the intended evidence repair; it does not
grant downstream trading authority.

## 9. Deployment state

This PR is Git-first source work.

~~~text
PRODUCTION_RUNTIME_MUTATION = NO
RUNTIME_CUTOVER = NOT_IN_THIS_PR
~~~

Runtime adoption must use the merged exact Git SHA and a separate auditable
cutover/receipt path.

## 10. A2 acceptance

- [x] Promoted/cohort RS 1H coverage materially improves in bounded dry-run.
- [x] No synthetic fallback.
- [x] No Futures runtime dependency.
- [x] Null semantics preserved.
- [x] Source timestamp/provenance emitted.
- [x] Stale/future source rejected.
- [x] No duplicate RS calculator.
- [x] Weights/thresholds/classifier implementation unchanged.
- [x] READY/PAPER/Telegram/BE/live-order authority unchanged.

**A2 verdict: PASS_SOURCE — ready for review/merge.**

Next planned bounded source session: **A3 — multi-horizon RS projection**.
