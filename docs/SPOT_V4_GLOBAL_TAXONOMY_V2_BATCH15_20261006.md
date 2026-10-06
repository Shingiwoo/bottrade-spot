# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 15 — 2026-10-06

Status: **SOURCE VALIDATED / RESEARCH ONLY / BATCH 14 RUNTIME DEPENDENCY READY**

## Scope

Batch 15 adds eight official-source research classifications:

~~~text
ARBUSDT
OPUSDT
AIXBTUSDT
ARKMUSDT
ENAUSDT
BONKUSDT
CATIUSDT
ACEUSDT
~~~

All eight symbols are present in the active T1 universe and absent from production T2 at preparation time. JUP was considered but rejected from this batch because JUPUSDT is not present in the frozen 405-symbol T1 universe.

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| ARBUSDT | L1_L2_SCALING | — |
| OPUSDT | L1_L2_SCALING | INFRASTRUCTURE_WEB3_INFRA |
| AIXBTUSDT | AI_DATA_COMPUTE | — |
| ARKMUSDT | AI_DATA_COMPUTE | INFRASTRUCTURE_WEB3_INFRA |
| ENAUSDT | DEFI | — |
| BONKUSDT | MEME_MEME_INFRA | SOCIAL_CONSUMER |
| CATIUSDT | GAMING_METAVERSE | SOCIAL_CONSUMER |
| ACEUSDT | L1_L2_SCALING | GAMING_METAVERSE, SOCIAL_CONSUMER |

This remains T2/T3 only. Secondary memberships are descriptive and must not be double-counted in canonical breadth.

## Expected source-cumulative result

~~~text
PREVIOUS_BATCH_T2_T3              = 113 / 113
BATCH15_ROWS                      = 8
EXPECTED_T2_PROPOSALS             = 121
EXPECTED_T3_REVIEWED              = 121
EXPECTED_REJECTED                 = 0
EXPECTED_AMBIGUOUS                = 0
EXPECTED_PROPOSAL_COVERAGE_PCT    = 29.876543209876544
CANONICAL_RESOLUTION_COVERAGE_PCT = 8.148148148148149
CANONICAL_CLASSIFICATION          = null
~~~

29.8765% is proposal-evidence coverage only. It is not canonical coverage.

## Runtime dependency lock

~~~text
PREVIOUS_BATCH=14
PREVIOUS_T2_PROPOSALS=113
PREVIOUS_T3_REVIEWED=113
PREVIOUS_BATCH_LOCK=PASS
~~~

## Validation

~~~text
TARGETED_BATCH15_REGRESSION = 17 PASS
FULL_CR_PLUS_BATCH15        = 220 PASS / 1 SKIP
CUTOVER_BASH_SYNTAX         = PASS
RUNTIME_SOURCE_PREVIEW      = PASS
PREVIOUS_RUNTIME            = 113 / 113
EXPECTED_AFTER_CUTOVER      = 121 / 121
~~~

## Safety

~~~text
PROPOSAL_ONLY               = YES
REVIEW_ONLY                 = YES
CANONICAL_REGISTRY_MUTATION = NO
DECISION_AUTHORITY          = NONE
EXECUTION_EFFECT            = NONE
READY_MUTATION              = NO
PAPER_MUTATION              = NO
TELEGRAM_MUTATION           = NO
BE_MUTATION                 = NO
LIVE_ORDER_CHANGE           = NO
NEW_SCHEDULER               = NO
~~~
