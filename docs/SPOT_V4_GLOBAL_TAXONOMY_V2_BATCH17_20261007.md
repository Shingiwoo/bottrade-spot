# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 17 — 2026-10-07

Status: **SOURCE VALIDATED / RESEARCH ONLY / BATCH 16 RUNTIME DEPENDENCY READY**

## Scope

Batch 17 adds eight official-source research classifications:

~~~text
DOTUSDT
ONEUSDT
QNTUSDT
VETUSDT
NEOUSDT
ZILUSDT
LSKUSDT
MOVRUSDT
~~~

All eight symbols are present in frozen active T1 and absent from production T2 at preparation time.

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| DOTUSDT | INTEROPERABILITY_BRIDGES | L1_L2_SCALING |
| ONEUSDT | L1_L2_SCALING | — |
| QNTUSDT | INTEROPERABILITY_BRIDGES | INFRASTRUCTURE_WEB3_INFRA |
| VETUSDT | L1_L2_SCALING | — |
| NEOUSDT | L1_L2_SCALING | — |
| ZILUSDT | L1_L2_SCALING | — |
| LSKUSDT | L1_L2_SCALING | — |
| MOVRUSDT | L1_L2_SCALING | — |

This remains T2/T3 proposal/review only. Secondary memberships are descriptive and must not be double-counted in canonical breadth.

## Expected source-cumulative result

~~~text
PREVIOUS_BATCH_T2_T3              = 129 / 129
BATCH17_ROWS                      = 8
EXPECTED_T2_PROPOSALS             = 137
EXPECTED_T3_REVIEWED              = 137
EXPECTED_REJECTED                 = 0
EXPECTED_AMBIGUOUS                = 0
EXPECTED_PROPOSAL_COVERAGE_PCT    = 33.827160493827165
CANONICAL_RESOLUTION_COVERAGE_PCT = 8.148148148148149
CANONICAL_CLASSIFICATION          = null
~~~

33.8272% is proposal-evidence coverage only, not canonical classification coverage.

## Runtime dependency lock

~~~text
PREVIOUS_BATCH=16
PREVIOUS_T2_PROPOSALS=129
PREVIOUS_T3_REVIEWED=129
PREVIOUS_BATCH_LOCK=PASS
~~~

## Source notes

DOT is interoperability-first because Polkadot's own developer documentation states that interoperability is central to the ecosystem and supports communication and asset movement across chains.

ONE, VET, NEO, ZIL, LSK, and MOVR are proposed as L1/L2/scaling platforms from their official protocol or developer documentation.

QNT is interoperability-first because Overledger is explicitly described as a universal connector across blockchain and traditional financial systems.

## Validation

~~~text
TARGETED_BATCH17_REGRESSION = 17 PASS
FULL_CR_PLUS_BATCH17        = 228 PASS / 1 SKIP
CUTOVER_BASH_SYNTAX         = PASS
RUNTIME_SOURCE_PREVIEW      = PASS
PREVIOUS_RUNTIME            = 129 / 129
EXPECTED_AFTER_CUTOVER      = 137 / 137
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
