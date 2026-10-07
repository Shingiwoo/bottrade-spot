# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 16 — 2026-10-07

Status: **SOURCE VALIDATED / RESEARCH ONLY / BATCH 15 RUNTIME DEPENDENCY READY**

## Scope

Batch 16 adds eight official-source research classifications:

~~~text
APTUSDT
ARUSDT
NEARUSDT
OSMOUSDT
RLCUSDT
RUNEUSDT
TRXUSDT
XLMUSDT
~~~

All eight symbols are present in the frozen active T1 universe and absent from production T2 at preparation time.

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| APTUSDT | L1_L2_SCALING | — |
| ARUSDT | STORAGE | INFRASTRUCTURE_WEB3_INFRA |
| NEARUSDT | L1_L2_SCALING | — |
| OSMOUSDT | DEX_TRADING_PERPS | DEFI |
| RLCUSDT | DEPIN | AI_DATA_COMPUTE, INFRASTRUCTURE_WEB3_INFRA |
| RUNEUSDT | DEX_TRADING_PERPS | INTEROPERABILITY_BRIDGES, DEFI |
| TRXUSDT | L1_L2_SCALING | PAYMENTS |
| XLMUSDT | PAYMENTS | L1_L2_SCALING |

This remains T2/T3 proposal/review only. Secondary memberships are descriptive and must not be double-counted in canonical breadth.

## Expected source-cumulative result

~~~text
PREVIOUS_BATCH_T2_T3              = 121 / 121
BATCH16_ROWS                      = 8
EXPECTED_T2_PROPOSALS             = 129
EXPECTED_T3_REVIEWED              = 129
EXPECTED_REJECTED                 = 0
EXPECTED_AMBIGUOUS                = 0
EXPECTED_PROPOSAL_COVERAGE_PCT    = 31.851851851851855
CANONICAL_RESOLUTION_COVERAGE_PCT = 8.148148148148149
CANONICAL_CLASSIFICATION          = null
~~~

31.8519% is proposal-evidence coverage only, not canonical classification coverage.

## Runtime dependency lock

~~~text
PREVIOUS_BATCH=15
PREVIOUS_T2_PROPOSALS=121
PREVIOUS_T3_REVIEWED=121
PREVIOUS_BATCH_LOCK=PASS
~~~

## Source notes

APT and NEAR are L1 proposals from official protocol documentation.

AR is Storage-first because official Arweave materials define the network around permanent decentralized data storage.

OSMO is DEX-first with DeFi secondary because official Osmosis docs define it as an onchain decentralized exchange and liquidity hub.

RLC is DePIN-first because iExec documentation describes decentralized workerpools and confidential decentralized computation.

RUNE is DEX-first with cross-chain interoperability secondary because THORChain enables native cross-chain swaps without wrapping.

TRX remains L1-first with Payments secondary. XLM is Payments-first with L1 secondary because Stellar explicitly connects its L1 network to financial rails and first-class payment operations.

## Validation

~~~text
TARGETED_BATCH16_REGRESSION = 17 PASS
FULL_CR_PLUS_BATCH16        = 224 PASS / 1 SKIP
CUTOVER_BASH_SYNTAX         = PASS
RUNTIME_SOURCE_PREVIEW      = PASS
PREVIOUS_RUNTIME            = 121 / 121
EXPECTED_AFTER_CUTOVER      = 129 / 129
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
