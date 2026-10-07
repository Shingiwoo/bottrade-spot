# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 29 — 2026-10-07

Status: **SOURCE VALIDATED / RESEARCH ONLY / BATCH 28 RUNTIME DEPENDENCY READY**

## Scope

Batch 29 adds eight official-project-source research classifications:

~~~text
IOUSDT
AWEUSDT
PLUMEUSDT
HUMAUSDT
KERNELUSDT
LAYERUSDT
SAHARAUSDT
GPSUSDT
~~~

All eight were confirmed at runtime to exist in the frozen 405-symbol T1 registry, remain PENDING_CLASSIFICATION, and be absent from production T2 after Batch 28.

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| IOUSDT | AI_DATA_COMPUTE | DEPIN |
| AWEUSDT | AI_DATA_COMPUTE | INFRASTRUCTURE_WEB3_INFRA |
| PLUMEUSDT | RWA | L1_L2_SCALING, DEFI |
| HUMAUSDT | PAYMENTS | RWA, DEFI |
| KERNELUSDT | STAKING_RESTAKING | DEFI |
| LAYERUSDT | L1_L2_SCALING | STAKING_RESTAKING, INFRASTRUCTURE_WEB3_INFRA |
| SAHARAUSDT | AI_DATA_COMPUTE | L1_L2_SCALING |
| GPSUSDT | INFRASTRUCTURE_WEB3_INFRA | — |

LAYER uses the project's current positioning: Solayer Chain / InfiniSVM is the primary network identity; restaking remains secondary historical/protocol-suite context.

## Expected source-cumulative result

~~~text
PREVIOUS_BATCH_T2_T3              = 225 / 225
BATCH29_ROWS                      = 8
EXPECTED_T2_PROPOSALS             = 233
EXPECTED_T3_REVIEWED              = 233
EXPECTED_REJECTED                 = 0
EXPECTED_AMBIGUOUS                = 0
EXPECTED_PROPOSAL_COVERAGE_PCT    = 57.53086419753086
CANONICAL_RESOLUTION_COVERAGE_PCT = 8.148148148148149
CANONICAL_CLASSIFICATION          = null
~~~

57.5309% is proposal-evidence coverage only. Canonical resolution remains unchanged until T4/T5.

## Runtime dependency lock

~~~text
PREVIOUS_BATCH=28
PREVIOUS_T2_PROPOSALS=225
PREVIOUS_T3_REVIEWED=225
PREVIOUS_BATCH_LOCK=PASS
LIVE_T1_MINUS_T2_GUARD=PASS
~~~

## Acceptance hardening

Batch 29 fixes a stale-symbol weakness found while deriving the cutover template from Batch 28.

The prior Batch 28 acceptance block still carried the older Batch 26 expected symbol set. Batch 28 remained protected by:
- exact batch evidence/review tests;
- live T1-minus-T2 guard for the actual Batch 28 symbols;
- cumulative count gates at 225/225;
- zero reject/ambiguous/unreviewed assertions.

Batch 29 strengthens the contract so the final acceptance block itself must contain and verify all eight current Batch 29 symbols. A deploy regression test prevents the stale Batch 26 set from satisfying the acceptance contract.

## Validation

~~~text
RUNTIME_PREFLIGHT            = PASS
TARGETED_BATCH29_REGRESSION  = 19 PASS
FULL_CR_PLUS_BATCH29         = 243 PASS / 1 SKIP
CUTOVER_BASH_SYNTAX          = PASS
RUNTIME_SOURCE_PREVIEW       = 233 / 233 PASS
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
