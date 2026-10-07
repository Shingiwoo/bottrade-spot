# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 26 — 2026-10-07

Status: **SOURCE VALIDATED / RESEARCH ONLY / BATCH 25 RUNTIME DEPENDENCY READY**

## Scope

Batch 26 proposes eight official-source research classifications:

~~~text
AGLDUSDT
BOMEUSDT
GMTUSDT
DEXEUSDT
GASUSDT
EDUUSDT
FLOKIUSDT
BLURUSDT
~~~

The frozen T1 universe remains the only runtime denominator. Current Binance Spot has drifted beyond the 405-symbol T1 snapshot, so Batch 26 does **not** assume current-listing membership equals frozen-T1 membership.

The cutover adds a fail-closed LIVE_T1_MINUS_T2_GUARD before backup or mutation:

~~~text
candidate exists in frozen T1
AND resolution_status == PENDING_CLASSIFICATION
AND candidate absent from current T2
→ continue

otherwise
→ abort before mutation
~~~

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| AGLDUSDT | GAMING_METAVERSE | L1_L2_SCALING |
| BOMEUSDT | MEME_MEME_INFRA | SOCIAL_CONSUMER |
| GMTUSDT | SOCIAL_CONSUMER | GAMING_METAVERSE |
| DEXEUSDT | INFRASTRUCTURE_WEB3_INFRA | — |
| GASUSDT | L1_L2_SCALING | — |
| EDUUSDT | SOCIAL_CONSUMER | L1_L2_SCALING |
| FLOKIUSDT | MEME_MEME_INFRA | GAMING_METAVERSE, DEFI |
| BLURUSDT | DEX_TRADING_PERPS | DEFI |

This remains T2/T3 proposal/review only. Secondary memberships are descriptive and must not be double-counted in canonical breadth.

## Official-source basis

- **AGLD** — Adventure Gold describes AGLD as the Lootverse cornerstone/in-game currency and Loot Chain as an optimistic Layer-2 built for the Lootverse.
- **BOME** — Book of Meme explicitly describes BOME as a Solana memecoin and includes decentralized social-media functionality.
- **GMT** — STEPN defines itself as a Web3 lifestyle application integrating game/social elements and defines GMT as its governance token.
- **DEXE** — DeXe documents its protocol as smart-contract infrastructure for DAO creation, governance and operation.
- **GAS** — Neo documents GAS as a native network fuel token used for transactions, asset operations and DApp execution.
- **EDU** — Open Campus documents EDU as the governance/utility asset of its education ecosystem and the token powering EDU Chain, an Arbitrum Orbit L3.
- **FLOKI** — Floki states that it started as a meme and now spans metaverse gaming, DeFi, education and other consumer utilities.
- **BLUR** — Blur Foundation documents Blur marketplace/aggregator infrastructure and Blend lending, governed by BLUR.

## Expected source-cumulative result

~~~text
PREVIOUS_BATCH_T2_T3              = 201 / 201
BATCH26_ROWS                      = 8
EXPECTED_T2_PROPOSALS             = 209
EXPECTED_T3_REVIEWED              = 209
EXPECTED_REJECTED                 = 0
EXPECTED_AMBIGUOUS                = 0
EXPECTED_PROPOSAL_COVERAGE_PCT    = 51.60493827160494
CANONICAL_RESOLUTION_COVERAGE_PCT = 8.148148148148149
CANONICAL_CLASSIFICATION          = null
~~~

Crossing 50% is a **research proposal-evidence milestone only**. It is not canonical taxonomy coverage and does not authorize T4/T5 or trading behavior.

## Runtime dependency lock

~~~text
PREVIOUS_BATCH=25
PREVIOUS_T2_PROPOSALS=201
PREVIOUS_T3_REVIEWED=201
PREVIOUS_BATCH_LOCK=PASS_REQUIRED
LIVE_T1_MINUS_T2_GUARD=PASS_REQUIRED
~~~

## Session validation state

~~~text
OFFICIAL_SOURCE_REVIEW            = 8 / 8
GIT_BASE_MAIN_SHA                 = 65d9dc39d708224f0cfe31845d3dc68bbd6ad8f2
SOURCE_BRANCH                     = feat/global-taxonomy-v2-evidence-batch26
TARGETED_PYTEST                   = 18 PASS
FULL_REGRESSION                   = 227 PASS / 1 SKIP
RUNTIME_PREVIEW                   = PASS 209 / 209
SENTINELX_RUNTIME_ACCESS          = PASS / OPERATIONAL
CUTOVER_BASH_SYNTAX               = PASS\nFROZEN_T1_MINUS_T2_PREFLIGHT       = PASS\nCUTOVER                           = NOT_RUN
MERGE                             = NOT_RUN
~~~

No alternate VPS access path is permitted. Runtime work must resume through SentinelX.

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
