# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 22 — 2026-10-07

Status: **SOURCE VALIDATED / RESEARCH ONLY / BATCH 21 RUNTIME DEPENDENCY READY**

## Scope

Batch 22 adds eight official-source research classifications:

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
PREVIOUS_BATCH_T2_T3              = 169 / 169
BATCH22_ROWS                      = 8
EXPECTED_T2_PROPOSALS             = 177
EXPECTED_T3_REVIEWED              = 177
EXPECTED_REJECTED                 = 0
EXPECTED_AMBIGUOUS                = 0
EXPECTED_PROPOSAL_COVERAGE_PCT    = 43.7037037037037
CANONICAL_RESOLUTION_COVERAGE_PCT = 8.148148148148149
CANONICAL_CLASSIFICATION          = null
~~~

43.7037% is proposal-evidence coverage only, not canonical classification coverage.

## Runtime dependency lock

~~~text
PREVIOUS_BATCH=21
PREVIOUS_T2_PROPOSALS=169
PREVIOUS_T3_REVIEWED=169
PREVIOUS_BATCH_LOCK=PASS
~~~

## Source notes

SOL is L1/L2/scaling because official Solana documentation describes the production blockchain network, validator clusters, programs and transactions.

DYM is L1/L2-first because Dymension explicitly defines itself as a Layer 1 blockchain connecting RollApps; Web3 infrastructure is secondary.

SCR is L1/L2 because Scroll explicitly defines itself as an Ethereum Layer 2 zero-knowledge rollup.

SAGA is L1/L2-first because Saga's Chainlet technology provides application-specific blockchains and dedicated execution environments.

RENDER is DePIN-first because the Render Network supplies decentralized GPU compute, with AI/Data secondary.

NMR is AI/Data because Numerai centers on machine-learning models, financial datasets and prediction aggregation.

QKC is L1/L2-first because current QuarkChain materials define a decentralized Ethereum L2 focused on scalability and infrastructure.

DOGE is Payments-first because Dogecoin defines itself as a peer-to-peer digital currency for fund transfer; meme identity is secondary.

## Validation

~~~text
TARGETED_BATCH22_REGRESSION = 17 PASS
FULL_CR_PLUS_BATCH22        = 248 PASS / 1 SKIP
CUTOVER_BASH_SYNTAX         = PASS
RUNTIME_SOURCE_PREVIEW      = PASS
PREVIOUS_RUNTIME            = 169 / 169
EXPECTED_AFTER_CUTOVER      = 177 / 177
COUNT_BOUNDARY_GUARD        = PASS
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
