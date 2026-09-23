# Spot V4 — Discovery Observability V1

**Status:** IMPLEMENTATION CANDIDATE  
**Date:** 2026-09-23

## Purpose

Instrument discovery before changing any threshold. This release is
observability-only for candidate rejection, source-rank movement, source union,
and empty-cycle semantics.

No discovery admission threshold is relaxed or tightened.

## Fresh Rotation funnel evidence

Schema advances from `1.2.0` to `1.3.0` only to expose observability fields.

Per-cycle reject evidence is emitted for:

```text
PREFILTER
D1_4H_QUALIFICATION
1H_FLOW_QUALIFICATION
```

Current reject rules are unchanged.

## Live dry-run evidence

```text
SCANNER_RC                     = 0
UNIVERSE                       = 400
PREFILTER                      = 270
D1_4H_QUALIFIED                = 43
FLOW_QUALIFIED                 = 19
TOP_N                          = 10
EVIDENCE_WRITE_STATUS          = PASS
EVIDENCE_ROWS_WRITTEN          = 381

PREFILTER:
  CHANGE24_GT_10PCT            = 34
  LOW_QUOTE_VOLUME             = 95
  REFERENCE_ASSET_BTC          = 1

D1/4H:
  EMA50_DISTANCE_GT_10PCT      = 210
  RET7_GT_20PCT                = 167
  EMA50_DISTANCE_LT_NEG35PCT   = 1
  INSUFFICIENT_D1_4H_DATA      = 1

1H FLOW:
  FLOW_VOTES_LT_2              = 24
  IMMEDIATE_FLOW_MISSING       = 20

ROOM_REJECTIONS                = 0
ROOM_DISTANCE_HARD_GATE        = FALSE
THRESHOLD_RELAXATION           = FALSE
CHANGES_ADMISSION              = FALSE
```

Counts can overlap when one symbol violates more than one D1/4H condition.

## Pure BS age semantics

```text
active_hours                   = 8
semantic                       = LAST_SEEN_RECENCY_NOT_SETUP_AGE
setup_age_timeout              = false
```

No 12h/24h tuning is applied because the current implementation does not expire
an otherwise-observed setup based on first-discovered age.

## Unified Opportunity

Schema advances from `1.1.0` to `1.2.0`.

```text
source combination             = SOURCE_PRESERVING_UNION_NO_SCORE_FUSION
overlap_bonus                  = false
unified_priority_score         = none
rank_change                    = telemetry only
valid empty union              = explicit
source failure                 = FAIL_CLOSED + downstream SKIP
fabricated empty on failure    = forbidden
```

Production-state replay:

```text
OLD_UNION                      = 70
NEW_UNION                      = 70
CURRENT_ID_PARITY              = 70/70
CURRENT_ID_CHURN               = 0
```

## Validation

```text
PYTHON_COMPILE                 = PASS
DISCOVERY_OBSERVABILITY_TESTS  = 5/5 PASS
UNIFIED_OPPORTUNITY_TESTS      = 13/13 PASS
TOTAL                          = 18/18 PASS
LIVE_SCANNER_DRY_RUN           = PASS
UNIFIED_STATE_REPLAY           = PASS
```

## Safety

```text
READY_MUTATION                 = NO
PAPER_MUTATION                 = NO
TELEGRAM_MUTATION              = NO
BE_MUTATION                    = NO
LIVE_ORDER_CHANGE              = NO
THRESHOLD_CHANGE               = NO
AUTO_PROMOTION                 = NO
```


## Integration guard update

Fresh Rotation refresh V2 pins the scanner by Git blob. The observability scanner
blob is:

```text
3b212a9185509a19aa68781ad7cef73ca12047a3
```

The refresh wrapper must pin this exact blob before production activation.
A mismatch correctly fails closed and prevents downstream Unified Opportunity
from consuming an unreviewed scanner.


## Production activation — 2026-09-23

```text
IMPLEMENTATION_PR                = 249
IMPLEMENTATION_SHA               = 0ee56eb353866617a26c354522d3a6379f5473d4
INTEGRATION_GUARD_PR             = 250
INTEGRATION_GUARD_SHA            = c82c2668af310fab3ec260257ba816c830dfbfd5
RUNTIME_BLOB_PARITY              = 5/5 PASS
NATURAL_UNIFIED_BS_CYCLE         = PASS
UNIFIED_BS_EXIT                  = 0

FRESH_SCHEMA_VERSION             = 1.3.0
FRESH_UNIVERSE                   = 399
FRESH_PREFILTER                  = 275
FRESH_D1_4H_QUALIFIED            = 43
FRESH_FLOW_QUALIFIED             = 19
FRESH_TOP_N                      = 10
FRESH_EVIDENCE_WRITE_STATUS      = PASS
FRESH_EVIDENCE_ROWS_WRITTEN      = 380

CHANGE24_GT_10PCT                = 29
LOW_QUOTE_VOLUME                 = 94
EMA50_DISTANCE_GT_10PCT          = 216
RET7_GT_20PCT                    = 171
FLOW_VOTES_LT_2                  = 24
IMMEDIATE_FLOW_MISSING           = 20
ROOM_REJECTION                   = 0

UNIFIED_OPPORTUNITY_SCHEMA       = 1.2.0
UNIFIED_CURRENT_UNION            = 70
SOURCE_COMBINATION               = SOURCE_PRESERVING_UNION_NO_SCORE_FUSION
OVERLAP_BONUS                    = FALSE
UNIFIED_PRIORITY_SCORE_AUTHORITY = NONE
VALID_EMPTY_DISTINCT_FROM_FAIL   = TRUE
```

The evidence confirms that the dominant current discovery compression comes
from D1 EMA50-distance and 7D expansion rules, not from room-to-30D-high.
No threshold is changed by this release.

### READY continuity observation

Current Canonical READY count moved from 4 to 3 during forward operation because
`RLCUSDT` rolled from opportunity episode
`UO-5a9e4faa17229234ff89` to
`UO-76f8d774454b48ee507a` after Pure BS exposed a changed native
`first_discovered_at`.

The old RLC READY signal remains preserved historically:

```text
signal_id      = BSP-acd1dbd5eb5a8668cc3d8b59
generation_id  = UG-3cc9225f01f8465c22d8
old opportunity= UO-5a9e4faa17229234ff89
new opportunity= UO-76f8d774454b48ee507a
new episode    = 2
```

This was not caused by a discovery-threshold change. It is forward evidence for
the separate post-READY lifecycle requirement that must be completed before BE
activation.

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_DISCOVERY_OBSERVABILITY_V1-0ee56eb3/deploy.receipt.txt
```
