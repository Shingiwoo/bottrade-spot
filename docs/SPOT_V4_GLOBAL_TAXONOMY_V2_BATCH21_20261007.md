# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 21 — 2026-10-07

Status: **SOURCE VALIDATED / RESEARCH ONLY / BATCH 20 RUNTIME DEPENDENCY READY**

## Scope

Batch 21 adds eight official-source research classifications:

~~~text
AAVEUSDT
FIDAUSDT
TRBUSDT
UMAUSDT
ORCAUSDT
RAYUSDT
KAITOUSDT
WOOUSDT
~~~

All eight symbols are present in frozen active T1 and absent from production T2 at preparation time.

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| AAVEUSDT | DEFI | — |
| FIDAUSDT | INFRASTRUCTURE_WEB3_INFRA | — |
| TRBUSDT | ORACLE | — |
| UMAUSDT | ORACLE | DEFI |
| ORCAUSDT | DEX_TRADING_PERPS | DEFI |
| RAYUSDT | DEX_TRADING_PERPS | DEFI |
| KAITOUSDT | AI_DATA_COMPUTE | INFRASTRUCTURE_WEB3_INFRA |
| WOOUSDT | DEX_TRADING_PERPS | DEFI |

This remains T2/T3 proposal/review only. Secondary memberships are descriptive and must not be double-counted in canonical breadth.

## Expected source-cumulative result

~~~text
PREVIOUS_BATCH_T2_T3              = 161 / 161
BATCH21_ROWS                      = 8
EXPECTED_T2_PROPOSALS             = 169
EXPECTED_T3_REVIEWED              = 169
EXPECTED_REJECTED                 = 0
EXPECTED_AMBIGUOUS                = 0
EXPECTED_PROPOSAL_COVERAGE_PCT    = 41.7283950617284
CANONICAL_RESOLUTION_COVERAGE_PCT = 8.148148148148149
CANONICAL_CLASSIFICATION          = null
~~~

41.7284% is proposal-evidence coverage only, not canonical classification coverage.

## Runtime dependency lock

~~~text
PREVIOUS_BATCH=20
PREVIOUS_T2_PROPOSALS=161
PREVIOUS_T3_REVIEWED=161
PREVIOUS_BATCH_LOCK=PASS
~~~

## Source notes

AAVE is DeFi-first because Aave documentation defines a non-custodial liquidity protocol for supplying and borrowing assets.

FIDA is Web3 infrastructure because Bonfida/SNS provides Solana naming and onchain identity infrastructure.

TRB and UMA are Oracle-first based on their official oracle protocol documentation.

ORCA and RAY are DEX-first because their official materials center swaps, AMMs and liquidity provision.

KAITO is AI/Data-first because Kaito indexes large volumes of Web3 information and uses AI/ML to turn unstructured data into searchable insights.

WOO is DEX-first because WOOFi Pro is an order-book perpetual DEX, with broader DeFi trading and staking infrastructure.

## Validation

~~~text
TARGETED_BATCH21_REGRESSION = 17 PASS
FULL_CR_PLUS_BATCH21        = 244 PASS / 1 SKIP
CUTOVER_BASH_SYNTAX         = PASS
RUNTIME_SOURCE_PREVIEW      = PASS
PREVIOUS_RUNTIME            = 161 / 161
EXPECTED_AFTER_CUTOVER      = 169 / 169
COUNT_BOUNDARY_GUARD        = PASS
~~~

A pre-merge transform defect was detected and corrected before any runtime mutation: the previous-lock and post-batch acceptance counts had been mechanically swapped. The deploy regression now parses both sections separately and locks 161/161 before cutover and 169/169 after merge.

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
