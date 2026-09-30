# Spot V4 Web Observation Monitor V1

Date: 2026-09-24

Status: **IMPLEMENTATION CANDIDATE**

## Purpose

Signal Dev PAPER separates economic position state from post-exit observation.
The main Live Monitor must stay focused on open capital slots while the larger
closed-but-observed cohort remains accessible for profile and exit-policy
research.

This release moves the Observation Monitoring queue to a dedicated page:

```text
/observation
```

## Navigation

```text
Live Monitor
Observation
Signal Performance
```

Live Monitor retains:

- Open PAPER Positions;
- Observation Active metric;
- a link to the dedicated Observation page.

The full Observation queue is removed from the main page.

## Observation page

Data source remains the existing read-only presentation API:

```text
/api/latest
  -> observation_monitoring
```

No extra market fetch or Binance request is introduced.

The page shows summary metrics:

- Observation Active;
- Monitoring Rows;
- Closed TP1;
- PRE-TP1 Closed;
- Duplicate-owner Reconciled;
- Counterfactual TP2+.

## Filters

Client-side filters are:

```text
Position State:
  ALL
  CLOSED_TP1
  CLOSED_PRE_TP1_FAILURE
  CLOSED_DUPLICATE_OWNER_RECONCILIATION

Lane:
  ALL
  FAST
  MEDIUM
  SWING
  Historical / —

Observation Age:
  ALL
  <1h
  1-6h
  6-12h
  12-24h
  >24h

Counterfactual:
  ALL
  no extension
  TP1+ after early close
  TP2+
  TP3+
  TP4+
```

Observation age is measured from `position_closed_at` against the canonical
Signal Dev source evaluation timestamp.

## Counterfactual semantics

Baseline TP at economic close is derived conservatively:

```text
CLOSED_TP1 -> TP1 at close
all other monitored closed states -> TP0 at close
```

Therefore:

- a CLOSED_TP1 row reaching TP2 later is a post-close extension;
- a PRE_TP1 or duplicate-reconciliation row reaching TP1 later is a
  counterfactual TP1-after-early-close event;
- no counterfactual state reopens or adds PAPER exposure.

## Pagination

The queue is client-side paginated after filtering.

```text
page size = 10 / 25 / 50 / 100
default   = 25
controls  = Prev / Next at table header and footer
```

Page number is clamped whenever filters or refreshed data reduce the row count.

## Safety

```text
CHANGE_TYPE                 = PRESENTATION_ONLY
BS_DECISION_CHANGE          = NO
CANONICAL_READY_CHANGE      = NO
SIGNAL_DEV_LIFECYCLE_CHANGE = NO
PAPER_EXECUTION_CHANGE      = NO
BE_MUTATION                 = NO
LIVE_ORDER_CHANGE           = NO
NEW_BINANCE_REQUEST         = NO
```

Official Binance Spot documentation was reviewed before implementation. This
page consumes persisted local presentation data only and adds no exchange/API
traffic.

## Deployment requirements

Before activation:

- JavaScript syntax PASS;
- Python compile PASS;
- route `/observation` present;
- production read-only observation replay PASS;
- page/filter/pagination static contract PASS;
- exact merged Git SHA deployment;
- runtime blob parity;
- HTTP acceptance for Live, Observation, Performance and API;
- deployment receipt + rollback;
- post-deploy Git documentation closeout.


## Production deployment closeout — 2026-09-24

Exact implementation/deployment SHA:

```text
705c5a583e0b7fb3882375c78f0e987a2ca5af2b
```

Production runtime acceptance:

```text
FINAL_STATUS=PASS_WEB_OBSERVATION_MONITOR
fresh-rotation-web.service = active/running
Result                     = success
ExecMainStatus             = 0
RUNTIME_PARITY             = PASS
HTTP_ACCEPTANCE            = PASS
API_STATUS                 = FRESH
OBSERVATION_ASSET_CACHE    = 10a10
```

HTTP route acceptance:

```text
/            = 200
/observation = 200
/performance = 200
/api/latest  = 200
```

The deployed Observation page confirms all required controls are present:

```text
Position State filter  = present
Lane filter            = present
Observation Age filter = present
Counterfactual filter  = present
Page Size selector     = present
Prev / Next controls   = present
observation.js?v=10a10 = served
```

Pagination contract:

```text
default page size = 25
page sizes        = 10,25,50,100
```

Point-in-time production state at closeout:

```text
OPEN_POSITIONS         = 11
OBSERVATION_ACTIVE     = 49
OBSERVATION_MONITORING = 38
COUNTERFACTUAL_TP2+    = 8

MONITORING_STATES:
  CLOSED_TP1                            = 20
  CLOSED_PRE_TP1_FAILURE                = 16
  CLOSED_DUPLICATE_OWNER_RECONCILIATION = 2

LANES:
  FAST    = 27
  MEDIUM  = 1
  legacy/— = 10
```

These counts are lifecycle-driven and are expected to change on later Signal
Dev cycles. The UI does not snapshot or freeze them.

Live Monitor now keeps the full queue off the main page and links to
`/observation`. Observation Monitor remains read-only and uses the existing
local `/api/latest` presentation payload.

Safety boundary remained unchanged:

```text
CHANGE_TYPE                 = PRESENTATION_ONLY
BS_DECISION_CHANGE          = NO
CANONICAL_READY_CHANGE      = NO
SIGNAL_DEV_LIFECYCLE_CHANGE = NO
PAPER_EXECUTION_CHANGE      = NO
BE_MUTATION                 = NO
LIVE_ORDER_CHANGE           = NO
NEW_BINANCE_REQUEST         = NO
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_WEB_OBSERVATION_MONITOR-705c5a58-20260924T181754Z/
deploy.receipt.txt
```

Rollback:

```text
sudo bash /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_WEB_OBSERVATION_MONITOR-705c5a58-20260924T181754Z/
rollback.sh
```

## Evidence Control Center E5 extension — 2026-09-30

The Observation page now has an implementation-ready second evidence plane for
`FAST False-Negative Observation` while preserving the existing Post-Exit queue.

New read model:

```text
/api/v2/observation/false-negative
```

The false-negative read model is horizon-causal (2h/6h/12h), read-only, and
filters by FAST lane, producer classification, selected horizon, and outcome.
BTC regime remains explicitly unavailable because producer V1 does not persist
a causal regime at registration; the UI shows `NOT_RECORDED_IN_SOURCE_V1`
instead of backfilling from current market conditions.

This paragraph described the pre-cutover state. E5 production activation is now
complete; the exact-SHA production closeout is documented below.

## Evidence Control Center E5 production closeout — 2026-09-30

E5 is now active in production at exact presentation SHA
`c944eee494ca41fce9ce539ca6ebbe822007d056`.

Runtime acceptance passed for Post-Exit Observation, FAST False-Negative
Observation, the Evidence Registry, and the existing Sonar/Performance pages.
Presentation parity passed `16/16` before and after cutover.

BTC regime remains intentionally `NOT_RECORDED_IN_SOURCE_V1`; production does
not backfill historical false-negative rows from current BTC conditions.

Only `fresh-rotation-web.service` restarted. Unified BS and canonical Signal
Dev PAPER timers remained active.

No new Binance request, producer/scheduler change, BS/READY/PAPER/Telegram/BE/
LIVE mutation was introduced.
