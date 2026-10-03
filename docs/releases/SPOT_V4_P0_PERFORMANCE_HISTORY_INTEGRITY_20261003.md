# Spot V4 P0 Performance History Integrity — 2026-10-03

Status: **PR-A IMPLEMENTED / PRE-DEPLOY VALIDATED**

## Objective

Close the Signal Dev performance-history integrity gap before any promotion
decision uses Web Performance evidence.

Required invariant:

```text
PAPER SIGNAL REGISTRY
        ==
ECONOMIC HISTORY PROJECTION + OPEN/READY EXPOSURE
        ==
WEB PERFORMANCE SOURCE COHORT
```

Any legacy difference must be explicit and auditable rather than silently
dropping rows.

## Audited source of truth

```text
BASE_MAIN_SHA = 239dacac803cbab13dd6df5cd58b601fb591caa6
RUNTIME       = /home/coin_screener_v4_0_0_rc1_1
PAPER_ROOT    = research/spot_v4_signal_dev_paper_v1
```

The preceding P0 economic-close repair (#714/#715) correctly froze the first
causal close event for modern rows, but intentionally did not persist
`position_state` into older rows created before that field existed.

## Runtime forensic before this repair

Read-only audit of all current PAPER signal files:

```text
signal files                    = 652
unique signal ids               = 652
bad json                        = 0
filled                          = 652
persisted economic closed       = 542
persisted open                  = 1
legacy without position_state   = 109
duplicate signal ids            = 0
lifecycle_error_count           = 0
```

The 109 legacy rows were not inactive junk:

```text
legacy observation INVALID          = 106
legacy observation TARGETS_REACHED  = 3
legacy filled                       = 109
legacy with TP1+ observation        = 7
```

All 652 PAPER signal IDs also have exact identity in the Canonical READY feed.
There are no PAPER signal IDs missing from READY provenance.

### BIGTIME control

`BIGTIMEUSDT BSP-de0b0e003acf43490e0840b4` is present exactly once.

```text
fill_at             = 2026-10-03T03:45:00Z
fill_price          = 0.00959
TP1 first hit       = 2026-10-03T03:46:00Z
TP2 first hit       = 2026-10-03T04:06:00Z
later invalidation  = 2026-10-03T07:35:00Z
position_state      = CLOSED_TP1
position_closed_at  = 2026-10-03T03:46:00Z
observation state   = INVALID
```

This preserves the existing distinction between economic exposure and later
market observation. BIGTIME remains excluded from **execution-qualified TP1**
precision because actual fill-to-TP1 geometry is below the P0 execution-quality
threshold; this PR does not change that metric.

## Repair

### 1. Economic history projection in the Web adapter

`spot_v4_web/adapter.py` now projects economic state for every PAPER row with
the same first-causal-close ordering used by the current producer:

1. execution rejection;
2. duplicate-owner reconciliation;
3. PRE_TP1_FAILURE exit;
4. structural invalidation;
5. `FULL_TP1_V1` TP1 close;
6. generic CLOSED/WINDOW_COMPLETE.

Timestamp is primary; priority is only the deterministic same-timestamp
tie-breaker.

For modern rows, projected state must match persisted `position_state`.
A mismatch fails closed.

For legacy rows without persisted `position_state`, the row is marked:

```text
economic_projection_source = LEGACY_DERIVED
```

Producer history itself is **not mutated**.

### 2. Explicit integrity block

The snapshot now exposes:

```text
performance_integrity.status
producer_signal_count
projected_signal_count
economic_history_projected_count
economic_open_or_ready_count
legacy_derived_count
duplicate_signal_id_count
unprojected_count
producer_projection_parity
economic_partition_parity
```

### 3. Web Performance denominator

`/api/v2/performance` keeps existing compatibility fields and additionally
exposes:

```text
summary.economic_history_denominator
summary.economic_open_or_ready
summary.economic_tp1_count
summary.economic_tp1_rate_pct
summary.legacy_derived_count
integrity
```

Lane/regime invalid-first metrics now use the economic projection when the
legacy persisted state is absent.

## Validation

The exact branch code stored in GitHub was syntax-compiled and its projection
function executed read-only against all 652 current runtime PAPER records:

```text
PY_COMPILE                     = PASS
RUNTIME_PROJECTION_ROWS        = 652
ECONOMIC_HISTORY_PROJECTED     = 651
ECONOMIC_OPEN_OR_READY         = 1
LEGACY_DERIVED                 = 109
UNPROJECTED                    = 0

PROJECTED_STATES:
CLOSED_DUPLICATE_OWNER_RECONCILIATION = 2
CLOSED_INVALID                        = 230
CLOSED_PRE_TP1_FAILURE                = 251
CLOSED_TP1                            = 168
OPEN                                  = 1

FINAL_STATUS = PASS_PERFORMANCE_HISTORY_INTEGRITY
```

A focused regression file covers:

- legacy TP1 before later invalidation -> `CLOSED_TP1`;
- invalidation before TP1 -> `CLOSED_INVALID`;
- modern persisted-state mismatch -> fail closed;
- modern persisted-close-time mismatch -> fail closed;
- filled row with no causal close -> `OPEN`.

## Binance semantics check

Binance Spot account/order documentation was rechecked on 2026-10-03. Exchange
order history distinguishes execution state and timestamps through fields such
as `executedQty`, `cummulativeQuoteQty`, `status`, `time`, and
`updateTime`. This PR remains PAPER/Web-evidence only and does not change BE
or Binance order handling.

Reference:
https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-api/account

## Safety boundary

```text
CANONICAL READY MUTATION = NO
PAPER PRODUCER MUTATION  = NO
ENTRY/FILL MUTATION      = NO
TARGET/PLAN MUTATION     = NO
TELEGRAM MUTATION        = NO
BE MUTATION              = NO
LIVE ORDER CHANGE        = NO
NEW MARKET FETCH         = NO
NEW SCHEDULER            = NO
```

## Governance

The PR declares the G0 change manifest explicitly. This is a presentation /
performance-evidence repair with `CANONICAL_BEHAVIOR_CHANGE=NO`; Canonical
READY, PAPER producer behavior, immutable trade plans, Telegram, BE, and LIVE
orders remain explicitly unchanged.

## Deployment state

```text
GIT_IMPLEMENTATION = COMPLETE
PREDEPLOY_AUDIT    = PASS
RUNTIME_DEPLOY     = NOT_STARTED
WEB_RESTART        = NOT_STARTED
```

Runtime cutover must use the exact merged Git SHA and then verify source hash
parity plus the same 652 -> 651 + 1 integrity invariant on a natural snapshot.
