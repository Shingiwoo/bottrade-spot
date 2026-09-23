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


## Production activation — PASS

Implementation PR #254 was squash-merged and deployed at exact SHA:

```text
DEPLOY_SHA                       = c566b668540cbdc075286d7b4f2b701cdd7ce307
MARKET_CONTEXT_MODULE_BLOB       = 32e8393c3404f4e7bffb6e30f0786e9800a182bc
RUNTIME_BLOB_PARITY              = PASS
NATURAL_UNIFIED_BS_CYCLE         = PASS
UNIFIED_BS_EXIT                  = 0
```

Natural production cycle result:

```text
MARKET_CONTEXT_SCHEMA            = 1.1.0
MARKET_CONTEXT_COMPLETE          = 70 / 70
USDTD_GATE_APPLIED               = 0

PHASE3_GEOMETRY_COMPLETE         = 63 / 70
PHASE4_GENERATION_ACTIVE         = 35
PHASE5_ENTRYABLE                 = 9
PHASE6_QUALIFIED                 = 7
PHASE6_OWNER_CONFLICT            = 2
PHASE7_TARGET_EXIT_COMPLETE      = 7

PRE_FIX_CURRENT_CANONICAL_READY  = 3
POST_FIX_CURRENT_CANONICAL_READY = 10
NEW_CANONICAL_READY              = 7
```

The seven new post-fix READY plans were:

```text
ARKMUSDT  BSP-c37328d5ffb6787d48d6ff99
FORMUSDT  BSP-fc07576b3c8fe514178e142a
HOLOUSDT  BSP-74aa537ba437f41dff5c5455
PENGUUSDT BSP-6b9f96252bb2330a12c1f121
SENTUSDT  BSP-e0d234c68719afb2447c41e9
ZAMAUSDT  BSP-82c17e03faf8bea52c9c7372
ZROUSDT   BSP-ae52978ef83b3cacd405286d
```

All seven have the same new decision timestamp:

```text
2026-09-23T09:45:51.234911Z
```

## Signal Dev / Telegram acceptance

The existing Signal Dev PAPER consumer admitted all seven new READY plans.

```text
SIGNAL_DEV_STATUS                = PASS
ACTIVE_SIGNAL_COUNT              = 7
LIFECYCLE_ERROR_COUNT            = 0
TELEGRAM_MODE                    = live
TELEGRAM_ROUTE_POLICY            = EXPLICIT_SIGNAL_DEV_TOPIC_FAIL_CLOSED_NO_GENERAL_FALLBACK
TELEGRAM_NEW_MESSAGES            = 7
TELEGRAM_MESSAGE_IDS             = 18713..18719
PUBLIC_SIGNAL_IDS                = BS#900000120..BS#900000126
```

The plans are PAPER-only. BE remains disabled and no live order behavior changed.

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_MARKET_CONTEXT_USDTD_GATE-c566b668/deploy.receipt.txt
```

Final release status:

```text
FINAL_STATUS = PASS_NEW_CANONICAL_READY_RESTORED
```


## 2026-09-23 follow-up — producer ownership clarification

The telemetry-gate fix above repaired accidental Market Context completeness
semantics. It did **not** repair the independent legacy producer that fed
`usdt_d_history.jsonl`.

The follow-up `SPOT_V4_UNIFIED_USDTD_REFRESH_OWNERSHIP_V1` moves refresh
ownership into Unified Market Context itself and is the canonical producer fix.
The legacy Macro Context timer remains retired.
