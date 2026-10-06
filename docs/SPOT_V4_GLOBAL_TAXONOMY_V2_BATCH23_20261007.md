# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 23 — 2026-10-07

Status: **SOURCE PREPARED / RESEARCH ONLY / BATCH 22 RUNTIME DEPENDENCY**

## Scope

Batch 23 adds eight official-source research classifications:

~~~text
SOLUSDT
DYMUSDT
SCRUSDT
SAGAUSDT
RENDERUSDT
NMRUSDT
QKCUSDT
DOGEUSDT
~~~

All eight symbols are present in frozen active T1 and absent from production T2 at preparation time.

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| SOLUSDT | L1_L2_SCALING | — |
| DYMUSDT | L1_L2_SCALING | INFRASTRUCTURE_WEB3_INFRA |
| SCRUSDT | L1_L2_SCALING | — |
| SAGAUSDT | L1_L2_SCALING | INFRASTRUCTURE_WEB3_INFRA |
| RENDERUSDT | DEPIN | AI_DATA_COMPUTE |
| NMRUSDT | AI_DATA_COMPUTE | — |
| QKCUSDT | L1_L2_SCALING | INFRASTRUCTURE_WEB3_INFRA |
| DOGEUSDT | PAYMENTS | MEME_MEME_INFRA |

This remains T2/T3 proposal/review only. Secondary memberships are descriptive and must not be double-counted in canonical breadth.

## Expected source-cumulative result

~~~text
PREVIOUS_BATCH_T2_T3              = 177 / 177
BATCH23_ROWS                      = 8
EXPECTED_T2_PROPOSALS             = 185
EXPECTED_T3_REVIEWED              = 185
EXPECTED_REJECTED                 = 0
EXPECTED_AMBIGUOUS                = 0
EXPECTED_PROPOSAL_COVERAGE_PCT    = 45.67901234567901
CANONICAL_RESOLUTION_COVERAGE_PCT = 8.148148148148149
CANONICAL_CLASSIFICATION          = null
~~~

45.6790% is proposal-evidence coverage only, not canonical classification coverage.

## Runtime dependency lock

~~~text
PREVIOUS_BATCH=22
PREVIOUS_T2_PROPOSALS=177
PREVIOUS_T3_REVIEWED=177
PREVIOUS_BATCH_LOCK=PASS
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
