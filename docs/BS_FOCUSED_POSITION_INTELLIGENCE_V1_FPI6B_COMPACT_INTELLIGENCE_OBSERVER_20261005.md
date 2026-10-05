# BS Focused Position Intelligence V1 — FPI-6B Compact Intelligence Observer

Status: **SOURCE VALIDATED / CUTOVER PENDING**
Date: **2026-10-05**
Change ID: **SPOT_V4_FPI6B_COMPACT_INTELLIGENCE_OBSERVER_V1**

## Scope

This closes the gap where the root Focused Positions panel always displayed a static `MONITORING` badge even though FPI-2/3/4 already existed.

Runtime path:

```text
Focused Position Registry
→ existing FPI Evidence Adapter
→ actual-entry Position Truth
→ FPI-4 State Engine SHADOW
→ compact derived snapshot
→ GET /api/v2/focused-positions
```

No new market collector is added.

## Runtime cadence

```text
target cadence          = 60 seconds
active focused symbols  = only
new systemd timer       = NO
new market collector    = NO
full-market scan change = NO
```

The observer runs inside the existing Web service and reuses the existing Web price helper and `SPOT_KLINE_CACHE`.

Artifacts:

```text
research/spot_v4_focused_position_intelligence_v1/intelligence_latest.json
research/spot_v4_focused_position_intelligence_v1/fuel_history.jsonl
```

The registry-owned `latest.json` is not overwritten.

## Shadow UI projection

```text
HOLD_HEALTHY / CONTINUATION_READY / CONTINUATION_ACTIVE → HOLD
SECOND_IGNITION_READY                                  → WATCH
SECOND_IGNITION_ACTIVE                                 → EXTEND
HOLD_STALLED                                           → WATCH
PROFIT_PROTECTION                                      → PROTECT
HOLD_DEGRADED / EXIT_WARNING                           → EXIT WARN
INVALID                                                → EXIT
DATA_STALE                                             → WATCH
```

This is still shadow evidence:

```text
shadow_only         = true
automatic_promotion = false
recommendation      = null
user_visible_action = null
decision_authority  = NONE_CANONICAL
execution_effect    = NONE
```

Root examples:

```text
HOLD
SHADOW · CONTINUATION · BUILDING

EXTEND
SHADOW · 2ND IGNITION · STRONG

EXIT WARN
SHADOW · FAILED_RECLAIM · WEAK
```

Absent/stale snapshot degrades to WARMING/WATCH and is disclosed.

## Root performance boundary

The compact endpoint remains compact.

```text
deep_evidence_loaded        = false
browser_binance_connections = 0
```

FPI-7 lazy detail is not implemented by this change.

## Safety

Observer failure is fail-open relative to Unified BS. Snapshot reads fail closed if shadow authority invariants are invalid.

```text
READY mutation              = NO
PAPER mutation              = NO
canonical Telegram mutation = NO
BE mutation                 = NO
LIVE order change           = NO
```

## Validation

```text
relevant regression          = 117/117 PASS
isolated startup observer    = PASS
root remains compact         = PASS
app.js syntax                = PASS
cutover bash syntax          = PASS
```

FPI-4/FPI-5 thresholds remain research-only. This projection exists to collect natural forward evidence before promotion.

Next phase remains **FPI-7 Focused Detail Modal** after production verification of this observer.

## Production closeout — 2026-10-05

Status: **PRODUCTION ACTIVE / VERIFIED**

Exact deployed SHA:

```text
091e383e160f9fa2912e2d32977662edccd36364
```

Active presentation:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/091e383e160f9fa2912e2d32977662edccd36364
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FPI6_ROOT_WEB_UI-091e383e-20261005T122104Z/deploy.receipt.txt
```

Rollback script:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FPI6_ROOT_WEB_UI-091e383e-20261005T122104Z/rollback.sh
```

Cutover evidence:

```text
STAGE_PARITY                         = 45/45 PASS
RELEASE_PARITY                       = 45/45 PASS
FOCUSED_COMPACT_OBSERVER_FIRST_CYCLE = PASS
HTTP_FPI6_ACCEPTANCE                 = PASS
RUNTIME_SOURCE_PARITY                = 45/45 PASS
FINAL_STATUS                         = PASS_FPI6_ROOT_WEB_UI_EXACT_SHA_CUTOVER
```

Independent production verification:

```text
intelligence_snapshot_status = FRESH
observer_cadence_seconds     = 60
shadow_only                  = true
automatic_promotion          = false
active_count                 = 2
```

Observed compact states after activation:

```text
PENGUUSDT
  internal_state = HOLD_STALLED
  ui_state       = WATCH
  confidence     = LOW
  summary        = STALLED · WEAK

SAGAUSDT
  internal_state = HOLD_HEALTHY
  ui_state       = HOLD
  confidence     = LOW
  summary        = HEALTHY · NEUTRAL
```

Two consecutive observer cycles were verified:

```text
2026-10-05T12:22:14Z
2026-10-05T12:23:14Z
```

The compact states remained the same across these two cycles, while `shadow_snapshot_observed_at` advanced by ~60 seconds. This confirms the root state is refreshed by the observer rather than rendered from a static MONITORING label.

Runtime safety after activation:

```text
fresh-rotation-web.service                  = active / enabled
spot-v4-unified-bs-v1.timer                 = active / enabled
spot-v4-canonical-signal-dev-paper-v1.timer = active / enabled
spot-v4-custom-signal-v1.timer              = active / enabled
BE enabled timers                           = 0
MI live provider                            = inactive
```

Authority remains unchanged:

```text
READY mutation              = NO
PAPER mutation              = NO
canonical Telegram mutation = NO
BE mutation                 = NO
LIVE order change           = NO
```

This closes FPI-6B Compact Intelligence Observer as **PRODUCTION ACTIVE / VERIFIED**.
