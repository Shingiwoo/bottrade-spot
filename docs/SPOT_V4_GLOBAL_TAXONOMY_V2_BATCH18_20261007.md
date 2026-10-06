# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 18 — 2026-10-07

Status: **SOURCE VALIDATED / RESEARCH ONLY / BATCH 17 RUNTIME DEPENDENCY READY**

## Scope

Batch 18 adds eight official-source research classifications:

~~~text
KSMUSDT
IOSTUSDT
ONTUSDT
QTUMUSDT
SKLUSDT
XECUSDT
MINAUSDT
ROSEUSDT
~~~

All eight symbols are present in frozen active T1 and absent from production T2 at preparation time.

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| KSMUSDT | INTEROPERABILITY_BRIDGES | L1_L2_SCALING |
| IOSTUSDT | L1_L2_SCALING | RWA |
| ONTUSDT | L1_L2_SCALING | INFRASTRUCTURE_WEB3_INFRA |
| QTUMUSDT | L1_L2_SCALING | — |
| SKLUSDT | L1_L2_SCALING | INFRASTRUCTURE_WEB3_INFRA, INTEROPERABILITY_BRIDGES |
| XECUSDT | PAYMENTS | L1_L2_SCALING |
| MINAUSDT | L1_L2_SCALING | — |
| ROSEUSDT | PRIVACY | L1_L2_SCALING |

This remains T2/T3 proposal/review only. Secondary memberships are descriptive and must not be double-counted in canonical breadth.

## Expected source-cumulative result

~~~text
PREVIOUS_BATCH_T2_T3              = 137 / 137
BATCH18_ROWS                      = 8
EXPECTED_T2_PROPOSALS             = 145
EXPECTED_T3_REVIEWED              = 145
EXPECTED_REJECTED                 = 0
EXPECTED_AMBIGUOUS                = 0
EXPECTED_PROPOSAL_COVERAGE_PCT    = 35.80246913580247
CANONICAL_RESOLUTION_COVERAGE_PCT = 8.148148148148149
CANONICAL_CLASSIFICATION          = null
~~~

35.8025% is proposal-evidence coverage only, not canonical classification coverage.

## Runtime dependency lock

~~~text
PREVIOUS_BATCH=17
PREVIOUS_T2_PROPOSALS=137
PREVIOUS_T3_REVIEWED=137
PREVIOUS_BATCH_LOCK=PASS
~~~

## Source notes

KSM is interoperability-first because Kusama's relay/system-chain documentation centers on securing parachains and facilitating secure communication and bridging.

IOST is scaling-first with RWA secondary because current IOST 3.0 documentation explicitly combines Layer 2 technology with real-world asset tokenization.

ONT and QTUM are blockchain-platform classifications from their official developer documentation.

SKL is scaling-first because SKALE's official materials define a network of interoperable EVM AppChains for horizontal Ethereum scaling.

XEC is payments-first because eCash explicitly defines itself as internet-native electronic cash and a scalable public payments network.

MINA is L1/scaling because Mina documentation explicitly identifies Mina as a Layer 1 blockchain.

ROSE is privacy-first because Oasis documentation explicitly identifies Oasis as a privacy-first Layer 1 network with confidential smart-contract execution.

## Validation

~~~text
TARGETED_BATCH18_REGRESSION = 17 PASS
FULL_CR_PLUS_BATCH18        = 232 PASS / 1 SKIP
CUTOVER_BASH_SYNTAX         = PASS
RUNTIME_SOURCE_PREVIEW      = PASS
PREVIOUS_RUNTIME            = 137 / 137
EXPECTED_AFTER_CUTOVER      = 145 / 145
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
