# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 24 — 2026-10-07

Status: **SOURCE VALIDATED / RESEARCH ONLY / BATCH 23 RUNTIME DEPENDENCY READY**

## Scope

Batch 24 adds eight official-source research classifications:

~~~text
POLUSDT
ZROUSDT
XAIUSDT
SLPUSDT
STEEMUSDT
VELODROMEUSDT
BNSOLUSDT
QIUSDT
~~~

All eight symbols are present in frozen active T1 and absent from production T2 at preparation time.

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| POLUSDT | L1_L2_SCALING | INFRASTRUCTURE_WEB3_INFRA |
| ZROUSDT | INTEROPERABILITY_BRIDGES | INFRASTRUCTURE_WEB3_INFRA |
| XAIUSDT | GAMING_METAVERSE | L1_L2_SCALING |
| SLPUSDT | GAMING_METAVERSE | — |
| STEEMUSDT | SOCIAL_CONSUMER | L1_L2_SCALING |
| VELODROMEUSDT | DEX_TRADING_PERPS | DEFI |
| BNSOLUSDT | STAKING_RESTAKING | DEFI |
| QIUSDT | DEFI | STAKING_RESTAKING |

This remains T2/T3 proposal/review only. Secondary memberships are descriptive and must not be double-counted in canonical breadth.

## Expected source-cumulative result

~~~text
PREVIOUS_BATCH_T2_T3              = 185 / 185
BATCH24_ROWS                      = 8
EXPECTED_T2_PROPOSALS             = 193
EXPECTED_T3_REVIEWED              = 193
EXPECTED_REJECTED                 = 0
EXPECTED_AMBIGUOUS                = 0
EXPECTED_PROPOSAL_COVERAGE_PCT    = 47.654320987654316
CANONICAL_RESOLUTION_COVERAGE_PCT = 8.148148148148149
CANONICAL_CLASSIFICATION          = null
~~~

47.6543% is proposal-evidence coverage only, not canonical classification coverage.

## Runtime dependency lock

~~~text
PREVIOUS_BATCH=23
PREVIOUS_T2_PROPOSALS=185
PREVIOUS_T3_REVIEWED=185
PREVIOUS_BATCH_LOCK=PASS
~~~

## Source notes

POL is L1/L2-first because Polygon identifies POL as the native gas/staking token supporting Polygon PoS and the aggregated Polygon network.

ZRO is interoperability-first because LayerZero provides cross-chain omnichain messaging and token/data transfer infrastructure.

XAI is gaming-first because the Xai network is purpose-built for web3 gaming; its Arbitrum Orbit / Layer 3 architecture is secondary.

SLP is gaming-only because Sky Mavis documentation defines it as an Axie Infinity game asset.

STEEM is Social/Consumer-first because Steem is a blockchain platform centered on content, accounts and social applications; blockchain execution is secondary.

VELODROME is DEX-first with DeFi secondary because official documentation centers token swaps, pools, liquidity incentives and AMM infrastructure.

BNSOL is Staking/Restaking-first because Binance defines it as a liquid staking token representing staked SOL and accrued rewards; DeFi utility is secondary.

QI is DeFi-first because BENQI spans lending/borrowing and other DeFi primitives; liquid staking is secondary.

## Validation

~~~text
TARGETED_BATCH24_REGRESSION = 17 PASS
FULL_CR_PLUS_BATCH24        = 256 PASS / 1 SKIP
CUTOVER_BASH_SYNTAX         = PASS
RUNTIME_SOURCE_PREVIEW      = PASS
PREVIOUS_RUNTIME            = 185 / 185
EXPECTED_AFTER_CUTOVER      = 193 / 193
COUNT_BOUNDARY_GUARD        = PASS
LIVE_T1_MINUS_T2_GUARD      = PASS
~~~

Batch 24 candidates were selected from the live T1-minus-T2 set after Batch 23 was confirmed at 185/185, preventing reuse of stale unresolved symbols.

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
