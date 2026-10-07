# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 11 — 2026-10-06

Status: **SOURCE VALIDATED / RESEARCH ONLY / NOT CANONICAL**

## Scope

Batch 11 adds eight official-source research classifications:

~~~text
MAVUSDT
AEVOUSDT
YFIUSDT
LISTAUSDT
ARPAUSDT
RSRUSDT
PIXELUSDT
ALICEUSDT
~~~

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| MAVUSDT | DEX_TRADING_PERPS | DEFI |
| AEVOUSDT | DEX_TRADING_PERPS | L1_L2_SCALING |
| YFIUSDT | DEFI | — |
| LISTAUSDT | DEFI | STAKING_RESTAKING |
| ARPAUSDT | INFRASTRUCTURE_WEB3_INFRA | — |
| RSRUSDT | DEFI | STAKING_RESTAKING |
| PIXELUSDT | GAMING_METAVERSE | — |
| ALICEUSDT | GAMING_METAVERSE | SOCIAL_CONSUMER |

## Source interpretation notes

ARPA is classified as infrastructure from its current secure-computation / threshold-BLS network positioning; it is not forced into the Privacy bucket.

RSR is classified from the current Reserve DTF protocol and staking model, not from older Reserve narratives.

## Measured result

Starting from deployed Batch 10:

~~~text
EXISTING_EVIDENCE_ROWS               = 81
BATCH11_ROWS                         = 8
TOTAL_EVIDENCE_ROWS                  = 89
T2_EVIDENCE_ACCEPTED                 = 89
T2_EVIDENCE_REJECTED                 = 0
T2_PROPOSALS                         = 89
T2_AMBIGUOUS                         = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT       = 21.975308641975307

T3_REVIEWED_SYMBOLS                  = 89
T3_REVIEW_REJECTED                   = 0
T3_UNREVIEWED_PROPOSALS              = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT      = 100.0

CANONICAL_RESOLUTION_COVERAGE_PCT    = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE    = null
CANONICAL_REGISTRY_MUTATION          = false
~~~

Every Batch 11 review remains:

~~~text
canonical_write = false
taxonomy_confidence = null
~~~

## Validation

~~~text
TARGETED_BATCH11_REGRESSION = 17 PASS
RUNTIME_PREVIEW             = PASS
FULL_CR_PLUS_BATCH11        = 204 PASS / 1 SKIP
~~~
