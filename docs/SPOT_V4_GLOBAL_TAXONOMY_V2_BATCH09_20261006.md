# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 09 — 2026-10-06

Status: **SOURCE VALIDATED / RESEARCH ONLY / NOT CANONICAL**

## Scope

Batch 09 adds eight official-source research classifications:

~~~text
STRKUSDT
ZKUSDT
MASKUSDT
YGGUSDT
ILVUSDT
ENJUSDT
RONINUSDT
ALTUSDT
~~~

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| STRKUSDT | L1_L2_SCALING | — |
| ZKUSDT | L1_L2_SCALING | — |
| MASKUSDT | SOCIAL_CONSUMER | PRIVACY |
| YGGUSDT | AI_DATA_COMPUTE | GAMING_METAVERSE |
| ILVUSDT | GAMING_METAVERSE | — |
| ENJUSDT | GAMING_METAVERSE | L1_L2_SCALING |
| RONINUSDT | GAMING_METAVERSE | L1_L2_SCALING |
| ALTUSDT | L1_L2_SCALING | INFRASTRUCTURE_WEB3_INFRA |

## Current-source note

YGG is classified from its current 2026 official positioning, not only its historical gaming identity. The current site states that YGG is now focused on human feedback, data evaluation and AI-related work, while still retaining gaming data and its Web3 guild roots.

## Measured result

Starting from deployed Batch 08:

~~~text
EXISTING_EVIDENCE_ROWS               = 65
BATCH09_ROWS                         = 8
TOTAL_EVIDENCE_ROWS                  = 73
T2_EVIDENCE_ACCEPTED                 = 73
T2_EVIDENCE_REJECTED                 = 0
T2_PROPOSALS                         = 73
T2_AMBIGUOUS                         = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT       = 18.02469135802469

T3_REVIEWED_SYMBOLS                  = 73
T3_REVIEW_REJECTED                   = 0
T3_UNREVIEWED_PROPOSALS              = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT      = 100.0

CANONICAL_RESOLUTION_COVERAGE_PCT    = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE    = null
CANONICAL_REGISTRY_MUTATION          = false
~~~

Every Batch 09 review remains:

~~~text
canonical_write = false
taxonomy_confidence = null
~~~

## Validation

~~~text
TARGETED_BATCH09_REGRESSION = 17 PASS
RUNTIME_PREVIEW             = PASS
FULL_CR_PLUS_BATCH09        = 196 PASS / 1 SKIP
~~~
