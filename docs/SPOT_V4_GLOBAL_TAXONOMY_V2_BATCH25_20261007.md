# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 25 — 2026-10-07

Status: **SOURCE VALIDATED / RESEARCH ONLY / BATCH 24 RUNTIME DEPENDENCY READY**

## Scope

Batch 25 adds eight official-source research classifications:

~~~text
KAIAUSDT
BEAMXUSDT
SYNUSDT
XNOUSDT
TFUELUSDT
POWRUSDT
GNOUSDT
SXTUSDT
~~~

All eight symbols are present in frozen active T1 and absent from production T2 at preparation time.

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| KAIAUSDT | L1_L2_SCALING | — |
| BEAMXUSDT | L1_L2_SCALING | GAMING_METAVERSE |
| SYNUSDT | INTEROPERABILITY_BRIDGES | DEFI |
| XNOUSDT | PAYMENTS | — |
| TFUELUSDT | DEPIN | AI_DATA_COMPUTE, INFRASTRUCTURE_WEB3_INFRA |
| POWRUSDT | DEPIN | INFRASTRUCTURE_WEB3_INFRA |
| GNOUSDT | L1_L2_SCALING | STAKING_RESTAKING |
| SXTUSDT | AI_DATA_COMPUTE | INFRASTRUCTURE_WEB3_INFRA, L1_L2_SCALING |

This remains T2/T3 proposal/review only. Secondary memberships are descriptive and must not be double-counted in canonical breadth.

## Expected source-cumulative result

~~~text
PREVIOUS_BATCH_T2_T3              = 193 / 193
BATCH25_ROWS                      = 8
EXPECTED_T2_PROPOSALS             = 201
EXPECTED_T3_REVIEWED              = 201
EXPECTED_REJECTED                 = 0
EXPECTED_AMBIGUOUS                = 0
EXPECTED_PROPOSAL_COVERAGE_PCT    = 49.629629629629626
CANONICAL_RESOLUTION_COVERAGE_PCT = 8.148148148148149
CANONICAL_CLASSIFICATION          = null
~~~

49.6296% is proposal-evidence coverage only, not canonical classification coverage.

## Runtime dependency lock

~~~text
PREVIOUS_BATCH=24
PREVIOUS_T2_PROPOSALS=193
PREVIOUS_T3_REVIEWED=193
PREVIOUS_BATCH_LOCK=PASS
~~~

## Source notes

KAIA is L1/L2 because the Kaia white paper explicitly defines Kaia as an EVM-based Layer 1 blockchain.

BEAMX is L1/L2-first because Beam is a sovereign blockchain network; gaming is secondary because Beam provides gaming-specific SDKs, services and in-game asset infrastructure.

SYN is Interoperability-first because Synapse is an interchain programming and bridge protocol; DeFi is secondary.

XNO is Payments because Nano is explicitly a digital payment protocol designed for everyday transactions.

TFUEL is DePIN-first because Theta uses community-operated edge nodes for AI, rendering, video and distributed compute; AI/Data and Web3 infrastructure are secondary.

POWR is DePIN-first because Powerledger provides blockchain settlement infrastructure for distributed energy markets.

GNO is L1/L2-first because Gnosis Chain is an EVM blockchain and GNO secures it through staking; staking is secondary.

SXT is AI/Data-first because Space and Time is a decentralized data warehouse/query coprocessor; L1 and Web3 infrastructure are secondary.

## Validation

~~~text
TARGETED_BATCH25_REGRESSION = 17 PASS
FULL_CR_PLUS_BATCH25        = 260 PASS / 1 SKIP
CUTOVER_BASH_SYNTAX         = PASS
RUNTIME_SOURCE_PREVIEW      = PASS
PREVIOUS_RUNTIME            = 193 / 193
EXPECTED_AFTER_CUTOVER      = 201 / 201
COUNT_BOUNDARY_GUARD        = PASS
LIVE_T1_MINUS_T2_GUARD      = PASS
~~~

Batch 25 candidates were selected from the live T1-minus-T2 set after Batch 24 was confirmed at 193/193.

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
