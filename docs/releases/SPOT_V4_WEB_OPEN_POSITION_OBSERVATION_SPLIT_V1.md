# Spot V4 Web Open Position / Observation Split V1

Date: 2026-09-24

Status: **IMPLEMENTATION CANDIDATE**

## Problem

The production Web UI used Signal Dev `active_signals`, which means
observation-active lifecycle rows, as the primary "active" table and metric.

After PAPER execution started closing exposure at TP1, PRE_TP1 failure, and
historical duplicate-owner reconciliation, a signal could remain observation
active even though its economic PAPER position was already closed.

This produced a misleading presentation such as:

```text
observation-active rows = 46
economic OPEN positions = 12
```

The larger number is valid for outcome/counterfactual monitoring, but it is not
the number of active capital slots.

## Contract

The adapter keeps the legacy/backward-compatible `active_signals` field as the
observation-active cohort and adds explicit presentation projections:

```text
observation_active_signals
  = all non-terminal observation lifecycle rows

open_positions
  = observation-active rows where position_state == OPEN

ready_pending_positions
  = observation-active rows where position_state == READY

observation_monitoring
  = observation-active rows where position_state != OPEN
```

The Web UI uses:

```text
Open Positions metric/table
  -> open_positions only

Observation Active metric
  -> observation_active_signals count

Observation Monitoring table
  -> observation_monitoring
```

Closed-but-observed records remain visible with close reason and
`position_closed_at`, but no longer inflate the Open Positions count.

## Pin behavior

Pins remain presentation-only. A pinned closed signal may remain visible in the
Observation Monitoring surface, but it may not reappear in the Open PAPER
Positions table unless `position_state=OPEN`.

## Production replay before deployment

Read-only replay against current production state:

```text
UI_STATUS               = FRESH
OBSERVATION_ACTIVE      = 46
OPEN_POSITIONS          = 12
READY_PENDING           = 0
OBSERVATION_MONITORING  = 34

observation monitoring breakdown:
  CLOSED_PRE_TP1_FAILURE              = 13
  CLOSED_TP1                          = 19
  CLOSED_DUPLICATE_OWNER_RECONCILIATION = 2
```

Open symbols at validation time:

```text
UNIUSDT
TAOUSDT
XNOUSDT
GIGGLEUSDT
AVAUSDT
0GUSDT
ZAMAUSDT
FLUXUSDT
KERNELUSDT
ATMUSDT
RUNEUSDT
SENTUSDT
```

Counts are point-in-time and continue to update with the Signal Dev lifecycle.

## Validation

```text
JavaScript syntax          = PASS
Python compile             = PASS
production read-only replay= PASS
static presentation checks = PASS
```

The VPS web/runtime environments do not contain pytest; no production
dependency was installed or mutated merely to add a test runner.

## Binance boundary

Latest official Binance Spot documentation was reviewed before implementation.
This release performs no Binance request and does not alter order status,
execution, filters, account data, request weight, or trading behavior.

## Safety

```text
change type                 = PRESENTATION_ONLY
BS decision change          = NO
Canonical READY change      = NO
Signal Dev lifecycle change = NO
PAPER execution change      = NO
BE mutation                 = NO
LIVE order change           = NO
market fetch                = NO
```

Deployment closeout must record exact Git SHA, runtime parity, service/HTTP
acceptance, Open Position count, Observation Active count, receipt, and rollback.


## Production deployment closeout — 2026-09-24

Exact implementation/deployment SHA:

```text
d62ad500c8f3452c6fa9d2ddf7d4abf9abb5630f
```

Production runtime acceptance:

```text
FINAL_STATUS=PASS_WEB_OPEN_OBSERVATION_SPLIT
fresh-rotation-web.service = active/running
Result                     = success
ExecMainStatus             = 0
RUNTIME_PARITY             = PASS
HTTP_ACCEPTANCE            = PASS
API_STATUS                 = FRESH
CACHE_VERSION              = 10a9
```

The production HTTP surface confirms:

- `Open PAPER Positions` panel is active;
- `Observation Monitoring` panel is active;
- `Observation Active` metric is active;
- the Observation table is rendered from `observationRows`;
- `app.js?v=10a9` and `app.css?v=10a9` are served.

Point-in-time production split at closeout:

```text
OPEN_POSITIONS         = 12
OBSERVATION_ACTIVE     = 46
OBSERVATION_MONITORING = 34

MONITORING_STATES:
  CLOSED_TP1                           = 19
  CLOSED_PRE_TP1_FAILURE               = 13
  CLOSED_DUPLICATE_OWNER_RECONCILIATION = 2
```

Economic OPEN symbols at closeout:

```text
UNIUSDT
TAOUSDT
XNOUSDT
GIGGLEUSDT
AVAUSDT
0GUSDT
ZAMAUSDT
FLUXUSDT
KERNELUSDT
ATMUSDT
RUNEUSDT
SENTUSDT
```

The counts are lifecycle-driven and may change on later Signal Dev cycles. The
important invariant is that the Web `Open Positions` count is now sourced from
`position_state=OPEN`, while `Observation Active` remains the broader
non-terminal monitoring cohort.

Safety boundary remained unchanged:

```text
CHANGE_TYPE                 = PRESENTATION_ONLY
BS_DECISION_CHANGE          = NO
CANONICAL_READY_CHANGE      = NO
SIGNAL_DEV_LIFECYCLE_CHANGE = NO
PAPER_EXECUTION_CHANGE      = NO
BE_MUTATION                 = NO
LIVE_ORDER_CHANGE           = NO
MARKET_FETCH                = NO
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_WEB_OPEN_OBSERVATION_SPLIT-d62ad500-20260924T172039Z/
deploy.receipt.txt
```

Rollback:

```text
sudo bash /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_WEB_OPEN_OBSERVATION_SPLIT-d62ad500-20260924T172039Z/
rollback.sh
```
