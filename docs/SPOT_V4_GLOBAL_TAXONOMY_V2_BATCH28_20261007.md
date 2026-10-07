# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 28 — 2026-10-07

Status: **SOURCE VALIDATED / RESEARCH ONLY / BATCH 27 RUNTIME DEPENDENCY READY**

## Scope

Batch 28 adds eight official/first-party-source research classifications:

~~~text
BIGTIMEUSDT
NXPCUSDT
HMSTRUSDT
ANIMEUSDT
NOTUSDT
PORTALUSDT
DOGSUSDT
PENGUUSDT
~~~

All eight are confirmed at runtime to exist in the frozen 405-symbol T1 registry, remain PENDING_CLASSIFICATION, and be absent from production T2 after Batch 27.

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| BIGTIMEUSDT | GAMING_METAVERSE | — |
| NXPCUSDT | GAMING_METAVERSE | L1_L2_SCALING |
| HMSTRUSDT | GAMING_METAVERSE | — |
| ANIMEUSDT | SOCIAL_CONSUMER | L1_L2_SCALING |
| NOTUSDT | SOCIAL_CONSUMER | GAMING_METAVERSE |
| PORTALUSDT | GAMING_METAVERSE | INFRASTRUCTURE_WEB3_INFRA |
| DOGSUSDT | MEME_MEME_INFRA | SOCIAL_CONSUMER |
| PENGUUSDT | MEME_MEME_INFRA | SOCIAL_CONSUMER |

This remains T2/T3 proposal/review only. Secondary memberships are descriptive and cannot create canonical breadth double-counting.

## Expected source-cumulative result

~~~text
PREVIOUS_BATCH_T2_T3              = 217 / 217
BATCH28_ROWS                      = 8
EXPECTED_T2_PROPOSALS             = 225
EXPECTED_T3_REVIEWED              = 225
EXPECTED_REJECTED                 = 0
EXPECTED_AMBIGUOUS                = 0
EXPECTED_PROPOSAL_COVERAGE_PCT    = 55.55555555555556
CANONICAL_RESOLUTION_COVERAGE_PCT = 8.148148148148149
CANONICAL_CLASSIFICATION          = null
~~~

55.5556% is proposal-evidence coverage only. Canonical resolution remains unchanged until T4/T5.

## Runtime dependency lock

~~~text
PREVIOUS_BATCH=27
PREVIOUS_T2_PROPOSALS=217
PREVIOUS_T3_REVIEWED=217
PREVIOUS_BATCH_LOCK=PASS
LIVE_T1_MINUS_T2_GUARD=PASS
~~~

## Validation

~~~text
RUNTIME_PREFLIGHT            = PASS
TARGETED_BATCH28_REGRESSION  = 18 PASS
FULL_CR_PLUS_BATCH28         = 237 PASS / 1 SKIP
CUTOVER_BASH_SYNTAX          = PASS
RUNTIME_SOURCE_PREVIEW       = 225 / 225 PASS
EVIDENCE_REJECTED            = 0
AMBIGUOUS                    = 0
T3_UNREVIEWED                = 0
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
