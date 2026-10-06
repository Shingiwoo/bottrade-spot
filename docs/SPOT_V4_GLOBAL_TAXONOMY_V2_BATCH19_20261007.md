# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 19 — 2026-10-07

Status: **SOURCE VALIDATED / RESEARCH ONLY / BATCH 18 RUNTIME DEPENDENCY READY**

## Scope

Batch 19 adds eight official-source research classifications:

~~~text
DCRUSDT
FLUXUSDT
JASMYUSDT
MAGICUSDT
RVNUSDT
WAXPUSDT
ZENUSDT
LPTUSDT
~~~

All eight symbols are present in frozen active T1 and absent from production T2 at preparation time.

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| DCRUSDT | L1_L2_SCALING | — |
| FLUXUSDT | DEPIN | INFRASTRUCTURE_WEB3_INFRA, AI_DATA_COMPUTE |
| JASMYUSDT | INFRASTRUCTURE_WEB3_INFRA | — |
| MAGICUSDT | GAMING_METAVERSE | — |
| RVNUSDT | INFRASTRUCTURE_WEB3_INFRA | RWA |
| WAXPUSDT | GAMING_METAVERSE | SOCIAL_CONSUMER, INTEROPERABILITY_BRIDGES |
| ZENUSDT | PRIVACY | L1_L2_SCALING |
| LPTUSDT | DEPIN | AI_DATA_COMPUTE, INFRASTRUCTURE_WEB3_INFRA |

This remains T2/T3 proposal/review only. Secondary memberships are descriptive and must not be double-counted in canonical breadth.

## Expected source-cumulative result

~~~text
PREVIOUS_BATCH_T2_T3              = 145 / 145
BATCH19_ROWS                      = 8
EXPECTED_T2_PROPOSALS             = 153
EXPECTED_T3_REVIEWED              = 153
EXPECTED_REJECTED                 = 0
EXPECTED_AMBIGUOUS                = 0
EXPECTED_PROPOSAL_COVERAGE_PCT    = 37.77777777777778
CANONICAL_RESOLUTION_COVERAGE_PCT = 8.148148148148149
CANONICAL_CLASSIFICATION          = null
~~~

37.7778% is proposal-evidence coverage only, not canonical classification coverage.

## Runtime dependency lock

~~~text
PREVIOUS_BATCH=18
PREVIOUS_T2_PROPOSALS=145
PREVIOUS_T3_REVIEWED=145
PREVIOUS_BATCH_LOCK=PASS
~~~

## Source notes

DCR is kept L1/scaling because the available framework has no separate governance-chain family; official Decred docs identify it as an independent blockchain protocol.

FLUX and LPT are DePIN-first because official materials describe globally distributed user-operated compute/GPU networks.

JASMY remains Web3 infrastructure only; the official material supports IoT + blockchain data infrastructure, but this batch deliberately does not force a DePIN label.

MAGIC is gaming-first based on Treasure's official decentralized gaming-network governance material.

RVN remains Web3 infrastructure first and RWA secondary; the official whitepaper supports general asset issuance/transfer, not only real-world assets.

WAXP is gaming-first with consumer and bridge secondaries based on the official WAX ecosystem.

ZEN is privacy-first because current Horizen documentation defines a privacy-focused EVM L3.

## Validation

~~~text
TARGETED_BATCH19_REGRESSION = 17 PASS
FULL_CR_PLUS_BATCH19        = 236 PASS / 1 SKIP
CUTOVER_BASH_SYNTAX         = PASS
RUNTIME_SOURCE_PREVIEW      = PASS
PREVIOUS_RUNTIME            = 145 / 145
EXPECTED_AFTER_CUTOVER      = 153 / 153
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
