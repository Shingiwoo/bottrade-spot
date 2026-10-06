# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 23 — 2026-10-07

Status: **SOURCE VALIDATED / RESEARCH ONLY / BATCH 22 RUNTIME DEPENDENCY READY**

## Scope

Batch 23 adds eight official-source research classifications:

~~~text
GLMRUSDT
XTZUSDT
XRPUSDT
UNIUSDT
STGUSDT
TAOUSDT
LUNAUSDT
SUNUSDT
~~~

All eight symbols are present in frozen active T1 and absent from production T2 at preparation time.

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| GLMRUSDT | L1_L2_SCALING | INTEROPERABILITY_BRIDGES |
| XTZUSDT | L1_L2_SCALING | — |
| XRPUSDT | PAYMENTS | — |
| UNIUSDT | DEX_TRADING_PERPS | DEFI |
| STGUSDT | INTEROPERABILITY_BRIDGES | DEFI |
| TAOUSDT | AI_DATA_COMPUTE | — |
| LUNAUSDT | L1_L2_SCALING | — |
| SUNUSDT | DEX_TRADING_PERPS | DEFI |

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

## Source notes

GLMR is L1/L2-first because Moonbeam is a smart-contract platform/parachain; interoperability is secondary.

XTZ and LUNA are L1/L2 because their official documentation defines full blockchain execution environments.

XRP is Payments-first because XRPL documentation centers direct and cross-currency payments and financial transactions.

UNI and SUN are DEX-first with DeFi secondary because official documentation centers swaps, pools and liquidity.

STG is Interoperability-first because Stargate explicitly defines a cross-chain liquidity transport protocol.

TAO is AI/Data-first because Bittensor subnets produce compute, inference, storage and prediction commodities.

## Validation

~~~text
TARGETED_BATCH23_REGRESSION = 17 PASS
FULL_CR_PLUS_BATCH23        = 252 PASS / 1 SKIP
CUTOVER_BASH_SYNTAX         = PASS
RUNTIME_SOURCE_PREVIEW      = PASS
PREVIOUS_RUNTIME            = 177 / 177
EXPECTED_AFTER_CUTOVER      = 185 / 185
COUNT_BOUNDARY_GUARD        = PASS
STALE_CANDIDATE_GUARD       = PASS_BEFORE_PR
~~~

A stale unresolved set from before Batch 22 was initially drafted. Live T1-minus-T2 reconciliation at runtime 177/177 detected the collision before regression, PR, or runtime mutation. The Batch 23 source set was replaced with symbols absent from live T2.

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
