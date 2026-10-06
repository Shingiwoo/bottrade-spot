# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 07 — 2026-10-06

Status: **SOURCE VALIDATED / RESEARCH ONLY / NOT CANONICAL**

## Scope

Batch 07 adds eight official-source research classifications:

~~~text
AXLUSDT
ANKRUSDT
GLMUSDT
CVXUSDT
GNSUSDT
INJUSDT
KNCUSDT
LQTYUSDT
~~~

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| AXLUSDT | INTEROPERABILITY_BRIDGES | — |
| ANKRUSDT | INFRASTRUCTURE_WEB3_INFRA | — |
| GLMUSDT | AI_DATA_COMPUTE | — |
| CVXUSDT | DEFI | STAKING_RESTAKING |
| GNSUSDT | DEX_TRADING_PERPS | DEFI |
| INJUSDT | L1_L2_SCALING | DEX_TRADING_PERPS |
| KNCUSDT | DEX_TRADING_PERPS | DEFI |
| LQTYUSDT | DEFI | — |

## Measured result

Starting from deployed Batch 06:

~~~text
EXISTING_EVIDENCE_ROWS               = 49
BATCH07_ROWS                         = 8
TOTAL_EVIDENCE_ROWS                  = 57
T2_EVIDENCE_ACCEPTED                 = 57
T2_EVIDENCE_REJECTED                 = 0
T2_PROPOSALS                         = 57
T2_AMBIGUOUS                         = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT       = 14.074074074074074

T3_REVIEWED_SYMBOLS                  = 57
T3_REVIEW_REJECTED                   = 0
T3_UNREVIEWED_PROPOSALS              = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT      = 100.0

CANONICAL_RESOLUTION_COVERAGE_PCT    = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE    = null
CANONICAL_REGISTRY_MUTATION          = false
~~~

Every Batch 07 review remains:

~~~text
canonical_write = false
taxonomy_confidence = null
~~~

## Validation

~~~text
TARGETED_BATCH07_REGRESSION = 20 PASS
RUNTIME_PREVIEW             = PASS
FULL_CR_PLUS_BATCH07        = 185 PASS / 1 SKIP
~~~
