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
