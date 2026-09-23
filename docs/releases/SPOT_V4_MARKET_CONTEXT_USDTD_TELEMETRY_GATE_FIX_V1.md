# Spot V4 — Market Context USDT.D Telemetry Gate Fix V1

**Status:** IMPLEMENTATION CANDIDATE  
**Date:** 2026-09-23

## Defect

Unified Market Context declared USDT.D as:

```text
usdt_d_riskoff_policy = NOT_APPLIED_TELEMETRY_ONLY_V1
```

but `context_complete` still required `usdt_d_context_complete=true`.

Phase 3, Phase 6 and Phase 8 consume `context_complete`, so stale USDT.D
telemetry accidentally became a global decision blocker.

Current production evidence before the fix:

```text
market-context rows             = 70
BTC complete                    = 70
coin closed-bar complete        = 70
relative-strength complete      = 70
causal-boundary verified        = 70
USDT.D complete                 = 0
USDT.D policy telemetry-only    = 70
context_complete                = 0
```

## Fix

Unified Market Context schema advances from `1.0.0` to `1.1.0`.

When USDT.D policy is telemetry-only:

```text
required context =
  BTC
  + coin closed-bar context
  + relative strength

USDT.D gate applied = false
```

USDT.D remains attached to every context and can become a gate again only by
an explicit reviewed policy change.

## Predeploy validation

```text
PYTHON_COMPILE                   = PASS
UNIT_TESTS                       = 6/6 PASS
PRODUCTION_SEMANTIC_REPLAY_ROWS  = 70
OLD_CONTEXT_COMPLETE             = 0
NEW_CONTEXT_COMPLETE             = 70
```

Fail-closed positive controls remain:

- incomplete BTC -> context incomplete;
- incomplete relative strength -> context incomplete;
- missing coin closed-bar evidence -> context incomplete;
- a future non-telemetry USDT.D policy with missing USDT.D -> context incomplete.

## Downstream causal replay

Using the exact existing production market snapshot with only the completeness
semantics corrected:

```text
Phase 3 opportunities            = 70
Phase 3 geometry complete        = 62
Phase 3 geometry incomplete      = 8

Phase 4 generation active        = 33

Phase 5 ENTRYABLE                = 13
Phase 5 WAIT_RETEST              = 31
Phase 5 WAIT_REQUALIFICATION     = 15
Phase 5 WAIT_GEOMETRY            = 8
Phase 5 WAIT_THESIS_RESET        = 1
Phase 5 PRE_ACTIVATION           = 2
```

This proves the defect was suppressing entry geometry globally. The replay does
not bypass qualification or create READY by itself.

## Safety

```text
ENTRY_THRESHOLD_CHANGE           = NO
RISK_THRESHOLD_CHANGE            = NO
ANTI_CHASE_CHANGE                = NO
QUALIFICATION_THRESHOLD_CHANGE   = NO
TARGET_CHANGE                    = NO
READY_BYPASS                     = NO
PAPER_MUTATION                   = NO
TELEGRAM_MUTATION                = NO
BE_MUTATION                      = NO
LIVE_ORDER_CHANGE                = NO
```

Official Binance Spot documentation was checked before implementation. This
change does not alter exchange order placement or symbol-filter handling.
