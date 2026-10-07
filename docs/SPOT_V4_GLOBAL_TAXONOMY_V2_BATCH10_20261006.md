# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 10 — 2026-10-06

Status: **SOURCE VALIDATED / RESEARCH ONLY / NOT CANONICAL**

## Scope

Batch 10 adds eight official-source research classifications:

~~~text
DIAUSDT
BICOUSDT
SUPERUSDT
RPLUSDT
SUSHIUSDT
CKBUSDT
JOEUSDT
SPELLUSDT
~~~

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| DIAUSDT | ORACLE | — |
| BICOUSDT | INFRASTRUCTURE_WEB3_INFRA | — |
| SUPERUSDT | GAMING_METAVERSE | AI_DATA_COMPUTE, DEFI |
| RPLUSDT | STAKING_RESTAKING | — |
| SUSHIUSDT | DEX_TRADING_PERPS | DEFI |
| CKBUSDT | L1_L2_SCALING | — |
| JOEUSDT | DEX_TRADING_PERPS | DEFI |
| SPELLUSDT | DEFI | STAKING_RESTAKING |

## Milestone note

Batch 10 brings proposal-evidence coverage to exactly 20.0% of the frozen 405-symbol active universe.

This milestone is research coverage only. It does not change the canonical T1 registry, canonical classification denominator, exhaustive status, or trading authority.

## Measured result

Starting from deployed Batch 09:

~~~text
EXISTING_EVIDENCE_ROWS               = 73
BATCH10_ROWS                         = 8
TOTAL_EVIDENCE_ROWS                  = 81
T2_EVIDENCE_ACCEPTED                 = 81
T2_EVIDENCE_REJECTED                 = 0
T2_PROPOSALS                         = 81
T2_AMBIGUOUS                         = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT       = 20.0

T3_REVIEWED_SYMBOLS                  = 81
T3_REVIEW_REJECTED                   = 0
T3_UNREVIEWED_PROPOSALS              = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT      = 100.0

CANONICAL_RESOLUTION_COVERAGE_PCT    = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE    = null
CANONICAL_REGISTRY_MUTATION          = false
~~~

Every Batch 10 review remains:

~~~text
canonical_write = false
taxonomy_confidence = null
~~~

## Validation

~~~text
TARGETED_BATCH10_REGRESSION = 17 PASS
RUNTIME_PREVIEW             = PASS
FULL_CR_PLUS_BATCH10        = 200 PASS / 1 SKIP
~~~
