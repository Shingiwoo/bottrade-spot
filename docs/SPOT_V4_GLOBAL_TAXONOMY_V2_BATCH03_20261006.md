# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 03 — 2026-10-06

Status: **SOURCE VALIDATED / RESEARCH ONLY / NOT CANONICAL**

## Scope

Batch 03 adds eight official-source research classifications:

~~~text
TIAUSDT
ATOMUSDT
AXSUSDT
GALAUSDT
CAKEUSDT
CRVUSDT
COMPUSDT
LDOUSDT
~~~

## Proposed classifications

| Symbol | PRIMARY | SECONDARY | Source basis |
| --- | --- | --- | --- |
| TIAUSDT | INFRASTRUCTURE_WEB3_INFRA | — | Celestia official docs describe Celestia as a modular data-availability network/layer |
| ATOMUSDT | INTEROPERABILITY_BRIDGES | — | Cosmos official IBC docs describe trustless communication and transfer across heterogeneous blockchains |
| AXSUSDT | GAMING_METAVERSE | — | Axie Infinity official site describes a blockchain game/virtual world and game ecosystem |
| GALAUSDT | GAMING_METAVERSE | — | Gala official material describes Gala Games as a growing collection of games |
| CAKEUSDT | DEX_TRADING_PERPS | DEFI | PancakeSwap official docs identify PancakeSwap as a decentralized exchange with swap/liquidity/yield products |
| CRVUSDT | DEX_TRADING_PERPS | DEFI | Curve official docs identify Curve as a decentralized exchange and AMM with related DeFi components |
| COMPUSDT | DEFI | — | Compound official docs describe collateral supply, borrowing and interest-earning protocol functionality |
| LDOUSDT | STAKING_RESTAKING | — | Lido official docs define Lido as a liquid staking solution/protocol family |

## Official sources

~~~text
TIA  https://docs.celestia.org/learn/celestia-101/data-availability/
ATOM https://legacy.cosmos.network/ibc/
AXS  https://axieinfinity.com/
GALA https://news.gala.com/gala-games/discover-whats-new-at-gala-games/
CAKE https://docs.pancakeswap.finance/
CRV  https://docs.curve.finance/developer/documentation-overview/
COMP https://docs.compound.finance/
LDO  https://docs.lido.fi/
~~~

## Measured result

Starting from deployed Batch 02:

~~~text
EXISTING_EVIDENCE_ROWS               = 17
BATCH03_ROWS                         = 8
TOTAL_EVIDENCE_ROWS                  = 25
T2_EVIDENCE_ACCEPTED                 = 25
T2_EVIDENCE_REJECTED                 = 0
T2_PROPOSALS                         = 25
T2_AMBIGUOUS                         = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT       = 6.172839506172839

T3_REVIEWED_SYMBOLS                  = 25
T3_REVIEW_REJECTED                   = 0
T3_UNREVIEWED_PROPOSALS              = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT      = 100.0

CANONICAL_RESOLUTION_COVERAGE_PCT    = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE    = null
CANONICAL_REGISTRY_MUTATION          = false
~~~

Every Batch 03 review remains:

~~~text
canonical_write = false
taxonomy_confidence = null
~~~

## Validation

~~~text
TARGETED_BATCH03_REGRESSION = 20 PASS
RUNTIME_PREVIEW             = PASS
FULL_CR_PLUS_BATCH03        = 157 PASS / 1 SKIP
~~~
