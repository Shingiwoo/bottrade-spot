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
