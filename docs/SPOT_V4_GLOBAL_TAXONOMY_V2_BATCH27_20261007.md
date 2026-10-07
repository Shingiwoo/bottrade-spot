# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 27 — 2026-10-07

Status: **SOURCE VALIDATED / RESEARCH ONLY / BATCH 26 RUNTIME DEPENDENCY READY**

## Scope

Batch 27 adds eight official Chiliz-source Fan Token classifications:

~~~text
ACMUSDT
ASRUSDT
ATMUSDT
BARUSDT
CITYUSDT
JUVUSDT
OGUSDT
PSGUSDT
~~~

All eight are confirmed at runtime to exist in the frozen 405-symbol T1 registry, remain PENDING_CLASSIFICATION, and be absent from production T2 after Batch 26.

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| ACMUSDT | SOCIAL_CONSUMER | — |
| ASRUSDT | SOCIAL_CONSUMER | — |
| ATMUSDT | SOCIAL_CONSUMER | — |
| BARUSDT | SOCIAL_CONSUMER | — |
| CITYUSDT | SOCIAL_CONSUMER | — |
| JUVUSDT | SOCIAL_CONSUMER | — |
| OGUSDT | SOCIAL_CONSUMER | — |
| PSGUSDT | SOCIAL_CONSUMER | — |

The classification reflects the documented Fan Token function: supporter engagement, polls/voting, rewards, games, experiences and community access. It remains T2/T3 research-only.

## Expected source-cumulative result

~~~text
PREVIOUS_BATCH_T2_T3              = 209 / 209
BATCH27_ROWS                      = 8
EXPECTED_T2_PROPOSALS             = 217
EXPECTED_T3_REVIEWED              = 217
EXPECTED_REJECTED                 = 0
EXPECTED_AMBIGUOUS                = 0
EXPECTED_PROPOSAL_COVERAGE_PCT    = 53.58024691358024
CANONICAL_RESOLUTION_COVERAGE_PCT = 8.148148148148149
CANONICAL_CLASSIFICATION          = null
~~~

53.5802% is proposal-evidence coverage only. Canonical resolution remains unchanged until T4/T5.

## Runtime dependency lock

~~~text
PREVIOUS_BATCH=26
PREVIOUS_T2_PROPOSALS=209
PREVIOUS_T3_REVIEWED=209
PREVIOUS_BATCH_LOCK=PASS
LIVE_T1_MINUS_T2_GUARD=PASS
~~~

## Validation

~~~text
RUNTIME_PREFLIGHT            = PASS
TARGETED_BATCH27_REGRESSION  = 18 PASS
FULL_CR_PLUS_BATCH27         = 232 PASS / 1 SKIP
CUTOVER_BASH_SYNTAX          = PASS
RUNTIME_SOURCE_PREVIEW       = 217 / 217 PASS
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
