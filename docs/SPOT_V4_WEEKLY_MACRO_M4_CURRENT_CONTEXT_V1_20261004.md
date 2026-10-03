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

## Controlled deployment closeout

DEPLOY_SHA=da4a436c46863ed7be6851e688c28f8bde6025de
SOURCE_HASH_PARITY=3/3 PASS
PY_COMPILE=PASS
CURRENT_MACRO_UNAVAILABLE_ISOLATED_SMOKE=PASS
UMC_SCHEMA_1_5_0_ISOLATED_SMOKE=PASS
MACRO_UNAVAILABLE_CORE_FAIL_OPEN_SMOKE=PASS
PRODUCTION_UMC_STATE_MUTATION_DURING_SMOKE=NO
PRODUCTION_BASELINE_ACTIVE=NO
LEGACY_MACRO_SHADOW_ACTIVE=NO
NEW_SERVICE=NO
NEW_TIMER=NO
SERVICE_RESTART=NO

Natural scheduler cutover:
NATURAL_CYCLE_CUTOVER=PASS
UMC_SCHEMA=1.5.0
UMC_OBSERVED_AT=2026-10-03T23:50:22.340497Z
MACRO_STATUS=UNAVAILABLE
MACRO_DEGRADED=ACTIVE_BASELINE_MISSING
CONTEXTS=75
CORE_COMPLETE=75
MACRO_REF_ROWS=75
MACRO_CORE_GATE=FALSE
SERVICE_RESULT=success
SERVICE_EXIT=0
HTTP_LIVE_ROOT=200
HTTP_CANDIDATE=200
HTTP_CUSTOM_SIGNAL_FEED=200
DECISION_AUTHORITY=NONE
READY_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
FINAL_STATUS=PASS_MACRO_M4_CONTROLLED_DEPLOY

Runtime receipt:
research/frix_ops/deployments/SPOT_V4_WEEKLY_MACRO_M4-da4a436c46863ed7be6851e688c28f8bde6025de-20261003T234846Z/deploy.receipt.txt

The UNAVAILABLE macro status is expected because no real production weekly
baseline has been published yet. This state is explicit degraded telemetry,
not a hidden inference and not a core market-context failure.
