# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 30 — 2026-10-07

Status: **SOURCE VALIDATED / RESEARCH ONLY / BATCH 29 RUNTIME DEPENDENCY READY**

## Scope

Batch 30 adds eight official-project-source research classifications:

~~~text
BERAUSDT
INITUSDT
WALUSDT
WCTUSDT
SKYUSDT
SOLVUSDT
MANTRAUSDT
SUSDT
~~~

All eight were confirmed at runtime to exist in the frozen 405-symbol T1 registry, remain PENDING_CLASSIFICATION, and be absent from production T2 after Batch 29.

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| BERAUSDT | L1_L2_SCALING | DEFI |
| INITUSDT | L1_L2_SCALING | INTEROPERABILITY_BRIDGES |
| WALUSDT | STORAGE | INFRASTRUCTURE_WEB3_INFRA |
| WCTUSDT | INFRASTRUCTURE_WEB3_INFRA | — |
| SKYUSDT | DEFI | — |
| SOLVUSDT | BTC_ECOSYSTEM | STAKING_RESTAKING, DEFI |
| MANTRAUSDT | RWA | L1_L2_SCALING, DEFI |
| SUSDT | L1_L2_SCALING | DEFI |

## Expected source-cumulative result

~~~text
PREVIOUS_BATCH_T2_T3              = 233 / 233
BATCH30_ROWS                      = 8
EXPECTED_T2_PROPOSALS             = 241
EXPECTED_T3_REVIEWED              = 241
EXPECTED_REJECTED                 = 0
EXPECTED_AMBIGUOUS                = 0
EXPECTED_PROPOSAL_COVERAGE_PCT    = 59.50617283950618
CANONICAL_RESOLUTION_COVERAGE_PCT = 8.148148148148149
CANONICAL_CLASSIFICATION          = null
~~~

59.5062% is proposal-evidence coverage only. Canonical resolution remains unchanged until T4/T5.

## Runtime dependency lock

~~~text
PREVIOUS_BATCH=29
PREVIOUS_T2_PROPOSALS=233
PREVIOUS_T3_REVIEWED=233
PREVIOUS_BATCH_LOCK=PASS
LIVE_T1_MINUS_T2_GUARD=PASS
CURRENT_BATCH_ACCEPTANCE_LOCK=PASS
~~~

## Validation

~~~text
RUNTIME_PREFLIGHT            = PASS
TARGETED_BATCH30_REGRESSION  = 19 PASS
FULL_CR_PLUS_BATCH30         = 249 PASS / 1 SKIP
CUTOVER_BASH_SYNTAX          = PASS
RUNTIME_SOURCE_PREVIEW       = 241 / 241 PASS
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
