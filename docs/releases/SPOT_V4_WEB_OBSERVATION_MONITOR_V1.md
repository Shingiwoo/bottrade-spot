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
