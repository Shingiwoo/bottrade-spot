# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 08 — 2026-10-06

Status: **SOURCE VALIDATED / RESEARCH ONLY / NOT CANONICAL**

## Scope

Batch 08 adds eight official-source research classifications:

~~~text
ONDOUSDT
POLYXUSDT
COTIUSDT
ACHUSDT
ZRXUSDT
DODOUSDT
XVSUSDT
IDUSDT
~~~

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| ONDOUSDT | RWA | — |
| POLYXUSDT | RWA | — |
| COTIUSDT | PRIVACY | L1_L2_SCALING |
| ACHUSDT | PAYMENTS | — |
| ZRXUSDT | DEX_TRADING_PERPS | DEFI |
| DODOUSDT | DEX_TRADING_PERPS | DEFI |
| XVSUSDT | DEFI | STAKING_RESTAKING |
| IDUSDT | INFRASTRUCTURE_WEB3_INFRA | SOCIAL_CONSUMER |

## Measured result

Starting from deployed Batch 07:

~~~text
EXISTING_EVIDENCE_ROWS               = 57
BATCH08_ROWS                         = 8
TOTAL_EVIDENCE_ROWS                  = 65
T2_EVIDENCE_ACCEPTED                 = 65
T2_EVIDENCE_REJECTED                 = 0
T2_PROPOSALS                         = 65
T2_AMBIGUOUS                         = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT       = 16.049382716049383

T3_REVIEWED_SYMBOLS                  = 65
T3_REVIEW_REJECTED                   = 0
T3_UNREVIEWED_PROPOSALS              = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT      = 100.0

CANONICAL_RESOLUTION_COVERAGE_PCT    = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE    = null
CANONICAL_REGISTRY_MUTATION          = false
~~~

Every Batch 08 review remains:

~~~text
canonical_write = false
taxonomy_confidence = null
~~~

## Validation

~~~text
TARGETED_BATCH08_REGRESSION = 20 PASS
RUNTIME_PREVIEW             = PASS
FULL_CR_PLUS_BATCH08        = 192 PASS / 1 SKIP
~~~
