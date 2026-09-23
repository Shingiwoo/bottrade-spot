# Spot V4 — Signal Dev UI Observability V1

**Status:** PASS_PRODUCTION_ACTIVATION  
**Date:** 2026-09-23

## Scope

Presentation and PAPER lifecycle observability only.

No BS decision, entry, invalidation, target geometry, READY authority, exit
allocation, BE, or live-order behavior changes.

## Defects fixed

1. Live Monitor rendered `NOW` as `—` because the presentation adapter
   expected `current_move_pct`, while the paper lifecycle never persisted it.
2. Signal Performance displayed raw JSON instead of a structured plan view.
3. Signal Performance did not expose entry time, invalid time, lifecycle
   duration, TP2..TP10 status filters, or per-target hit duration.
4. MFE/MAE were rendered as long raw decimals rather than consistent percent.
5. Signal Dev active rows did not show how long a signal had been active since
   paper fill.

## Lifecycle observability

Signal Dev PAPER schema:

```text
1.0.0 -> 1.1.0
```

For each processed closed 1m bar:

```text
current_price    = bar.close
current_move_pct = (bar.close - fill_price) / fill_price * 100
```

The existing lifecycle already owns that bar for MFE/MAE and TP/invalid checks,
so the UI performs no independent market fetch.

Immutable plan and target hashes are unchanged.

## UI behavior

Live Monitor active table now adds:

```text
Durasi Aktif
```

calculated from `fill_at` to current server/UI time for active signals and
frozen at terminal timestamp for terminal pinned rows.

Signal Performance adds:

```text
Decision WIB
Entry WIB
Invalid WIB
Durasi
TP1+ .. TP10+ filters
MFE / MAE formatted as %
structured plan detail
per-target price / return / RR / hit status / hit time / duration from entry
```

The detail view reads only the immutable target list actually present in the
plan. It does not invent missing TP levels.

## Predeploy validation

```text
PYTHON_COMPILE                  = PASS
JAVASCRIPT_SYNTAX               = PASS
SIGNAL_DEV_TARGETED             = 6/6 PASS
UI_OBSERVABILITY_ASSERTIONS     = 7/7 PASS
CURRENT_MOVE_REPLAY             = PASS
SIGNAL_DEV_SCHEMA               = 1.1.0
PLAN_HASH_PARITY                = PASS
TARGET_HASH_PARITY              = PASS
PRODUCTION_ADAPTER_READ_ONLY    = PASS
```

Official Binance documentation was checked. Kline/candlestick market data
defines open/high/low/close fields; this change reuses the close from the same
1m bar already consumed by the paper lifecycle rather than adding a new market
data path.

## Safety

```text
BS_DECISION_CHANGE              = NO
ENTRY_CHANGE                    = NO
INVALIDATION_CHANGE             = NO
TARGET_GEOMETRY_CHANGE          = NO
READY_CHANGE                    = NO
EXIT_POLICY_CHANGE              = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
UI_MARKET_FETCH                 = NO
```


## Production activation — PASS

Implementation PR #258 was squash-merged and deployed at exact SHA:

```text
DEPLOY_SHA                       = 5050e1820506b9cea42e9016a949c73db219427e
CURRENT_PRESENTATION             = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/5050e1820506b9cea42e9016a949c73db219427e
PREVIOUS_PRESENTATION            = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/c2d2af434ec93c8e8fcf809c988e1329282077fc
UI_STATUS                        = FRESH
```

Root cutover acceptance:

```text
HTTP_LIVE_MONITOR_ACCEPTANCE     = PASS
HTTP_PERFORMANCE_ACCEPTANCE      = PASS
API_ACCEPTANCE                   = PASS
ACTIVE_DURATION_COLUMN           = PASS
TP1_TO_TP10_FILTERS              = PASS
STRUCTURED_DETAIL                = PASS
NOW_CURRENT_MOVE                 = PASS
MFE_MAE_PERCENT_PRESENTATION     = PASS
PRESENTATION_SERVICE_RESTART     = YES
UNIFIED_BS_RESTART               = NO
SIGNAL_DEV_RESTART               = NO
BE_MUTATION                      = NO
LIVE_ORDER_CHANGE                = NO
```

Post-cutover API evidence:

```text
SIGNAL_HISTORY                   = 42
ACTIVE_SIGNALS                   = 24
ACTIVE_FILLED                    = 23
ACTIVE_WITH_NOW                  = 23
MULTI_TARGET_HISTORY             = 23
WITH_INVALID_AT                  = 18
```

Example active runtime values:

```text
NOMUSDT   NOW +0.564%
TUTUSDT   NOW +1.197%
SKYUSDT   NOW +0.834%
PROMUSDT  NOW -0.385%
DOLOUSDT  NOW +0.165%
FETUSDT   NOW +0.486%
```

The UI now derives active duration from persisted `fill_at` and current server
time. Invalid rows derive terminal duration from `fill_at -> invalid_at`.
Target-hit duration is available from `first_hit_at[TPn]` whenever a target
has been hit.

At this activation snapshot no current history row had a populated target hit
timestamp, so target-duration presentation is deployed and waiting for natural
TP hits rather than fabricating examples.

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_SIGNAL_DEV_UI_OBSERVABILITY-5050e182/ui-cutover.receipt.txt
```

Final status:

```text
FINAL_STATUS = PASS_SIGNAL_DEV_UI_OBSERVABILITY_CUTOVER
```
