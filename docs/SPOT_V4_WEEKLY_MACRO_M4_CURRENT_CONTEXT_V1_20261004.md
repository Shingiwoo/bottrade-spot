# Spot V4 Weekly Macro — MACRO-M4 Current Macro Context V1

Status: SOURCE IMPLEMENTED / PREDEPLOY VALIDATION PASS
Date: 2026-10-04
Planning base: merged PR #740
Git base at implementation start: f8c5dd234c10f32c19d8769c932a1ff00ca7df5f

## Scope

Implemented:
- SPOT_V4_CURRENT_MACRO_CONTEXT_V1;
- causal merge of active frozen baseline + latest causal M2/M3 evidence;
- current macro identity and point-in-time as_of;
- next scheduled event context;
- official actual/revision/surprise projection when causally available;
- M3 rates/DXY/oil/BTC reaction/flow projection when available;
- source freshness/completeness/degraded-source reporting;
- additive current_macro_context in Unified Market Context;
- bounded macro_context_ref on every opportunity;
- Unified Market Context schema bump 1.4.0 -> 1.5.0;
- stale/unavailable macro fail-open relative to existing core context.

Not implemented:
- Live UI macro chip/window;
- Alert context;
- Macro revision publisher/reforecast chain;
- accuracy audit;
- READY or execution authority.

## Causal contract

Only event/reaction state with observed_at <= Unified Market Context observed_at
may bind to that cycle. A future macro context is rejected. Earlier BS decisions
are not retroactively enriched by later actuals or reactions.

## Missing-data contract

SOP-ANALISIS-CRYPTO-v2.1 requires unavailable external/macro evidence to remain
UNAVAILABLE / REQUIRES_EXTERNAL_VERIFICATION, not inferred as fact.

M4 therefore does not make macro a required core completeness component. The
existing required components remain BTC, coin closed-bar data, and relative
strength. Macro status can be AVAILABLE, STALE, or UNAVAILABLE without turning
an otherwise complete market context into incomplete.

## Binance source recheck

Binance official developer documentation was rechecked before this change.
M4 adds no new Binance endpoint and preserves the current Binance collector
ownership already used by Unified Market Context / analysis packet.

## Predeploy evidence

PY_COMPILE=PASS
M4_TARGETED_TESTS=19/19 PASS
MACRO_UNAVAILABLE_FAIL_OPEN=PASS
MACRO_STALE_FAIL_OPEN=PASS
FUTURE_MACRO_BACKFILL_REJECTED=PASS
UNIFIED_MARKET_CONTEXT_SCHEMA_1_5_0=PASS
