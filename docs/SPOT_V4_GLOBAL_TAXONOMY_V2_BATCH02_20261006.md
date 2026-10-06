# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 02 — 2026-10-06

Status: **SOURCE VALIDATED / RESEARCH ONLY / NOT CANONICAL**

## Scope

Batch 02 adds eight official-source research classifications:

~~~text
SUIUSDT
SEIUSDT
KAVAUSDT
FLOWUSDT
DYDXUSDT
EIGENUSDT
FILUSDT
LINKUSDT
~~~

## Proposed classifications

| Symbol | PRIMARY | SECONDARY | Source basis |
| --- | --- | --- | --- |
| SUIUSDT | L1_L2_SCALING | — | Sui official architecture explicitly calls Sui a layer 1 blockchain |
| SEIUSDT | L1_L2_SCALING | DEX_TRADING_PERPS | Sei official site calls Sei an EVM Layer 1 and positions it as a blockchain for trading |
| KAVAUSDT | L1_L2_SCALING | INTEROPERABILITY_BRIDGES | Kava official docs call Kava a Layer-1 and document Cosmos/Ethereum co-chain interoperability |
| FLOWUSDT | L1_L2_SCALING | SOCIAL_CONSUMER | Flow official developer portal calls Flow a consumer layer-one network |
| DYDXUSDT | DEX_TRADING_PERPS | L1_L2_SCALING | dYdX official help documents perpetual markets/order types and states dYdX Chain is its own blockchain |
| EIGENUSDT | STAKING_RESTAKING | — | EigenLayer official whitepaper defines EigenLayer as a restaking collective |
| FILUSDT | STORAGE | — | Filecoin official site calls Filecoin a decentralized storage network/layer |
| LINKUSDT | ORACLE | — | Chainlink official FAQ defines the network as decentralized oracle networks |

## Official sources

~~~text
SUI   https://docs.sui.io/develop/sui-architecture
SEI   https://www.sei.io/
KAVA  https://docs.kava.io/docs/intro/
FLOW  https://developers.flow.com/
DYDX  https://help.dydx.trade/en/articles/166981-perpetual-order-types-on-dydx-chain
EIGEN https://docs.eigenlayer.xyz/assets/files/EigenLayer_WhitePaper-88c47923ca0319870c611decd6e562ad.pdf
FIL   https://www.filecoin.io/
LINK  https://chain.link/faqs
~~~

## T2 + T3 measured result

Starting from deployed Batch 01:

~~~text
EXISTING_EVIDENCE_ROWS               = 9
BATCH02_ROWS                         = 8
TOTAL_EVIDENCE_ROWS                  = 17
T2_EVIDENCE_ACCEPTED                 = 17
T2_EVIDENCE_REJECTED                 = 0
T2_PROPOSALS                         = 17
T2_AMBIGUOUS                         = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT       = 4.197530864197531

T3_REVIEWED_SYMBOLS                  = 17
T3_REVIEW_REJECTED                   = 0
T3_UNREVIEWED_PROPOSALS              = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT      = 100.0

CANONICAL_RESOLUTION_COVERAGE_PCT    = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE    = null
CANONICAL_REGISTRY_MUTATION          = false
~~~

## Boundary

All Batch 02 review rows use ACCEPT_PROPOSAL because each T2 proposal is non-ambiguous.

Every reviewed row remains:

~~~text
canonical_write = false
taxonomy_confidence = null
~~~

Batch 02 does not promote T1, does not alter exhaustive status, and does not change trading authority.

## Validation

~~~text
TARGETED_BATCH02_REGRESSION = 20 PASS
RUNTIME_PREVIEW             = PASS
FULL_CR_PLUS_BATCH02        = 150 PASS / 1 SKIP
~~~
