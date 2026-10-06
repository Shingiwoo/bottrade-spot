# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 06 — 2026-10-06

Status: **SOURCE VALIDATED / RESEARCH ONLY / NOT CANONICAL**

## Scope

Batch 06 adds eight official-source research classifications:

~~~text
API3USDT
BANDUSDT
CELRUSDT
1INCHUSDT
COWUSDT
JTOUSDT
ETHFIUSDT
IOTXUSDT
~~~

## Proposed classifications

| Symbol | PRIMARY | SECONDARY | Source basis |
| --- | --- | --- | --- |
| API3USDT | ORACLE | — | API3 official docs describe API3 data feeds and first-party oracle infrastructure |
| BANDUSDT | ORACLE | — | Band official materials describe BandChain-powered decentralized price feeds |
| CELRUSDT | INTEROPERABILITY_BRIDGES | L1_L2_SCALING | Celer docs describe a platform-independent L2 scaling platform with explicit cross-chain interoperability |
| 1INCHUSDT | DEX_TRADING_PERPS | DEFI | 1inch official materials describe a leading DEX aggregator and Aggregation Protocol |
| COWUSDT | DEX_TRADING_PERPS | DEFI | CoW docs define CoW Protocol as a meta-DEX aggregation protocol |
| JTOUSDT | STAKING_RESTAKING | — | Jito docs describe Solana liquid staking and JitoSOL staking/MEV rewards |
| ETHFIUSDT | STAKING_RESTAKING | DEFI | ether.fi official materials describe liquid staking, restaking rewards and DeFi yield products |
| IOTXUSDT | DEPIN | L1_L2_SCALING | IoTeX official developer portal positions IoTeX as DePIN infrastructure and documents IoTeX L1 |

## Official sources

~~~text
API3  https://docs.api3.org/dapps/
BAND  https://www.bandprotocol.com/setup-price-feeds
CELR  https://celer.network/docs/celercore/channel/overview
1INCH https://blog.1inch.io/1inch-releases-new-swap-ui-24a683a51039
COW   https://docs.cow.fi/cow-protocol
JTO   https://www.jito.network/docs/jitosol/introduction-to-jito/
ETHFI https://www.ether.fi/legal/terms-of-use
IOTX  https://developers.iotex.io/
~~~

## Measured result

Starting from deployed Batch 05:

~~~text
EXISTING_EVIDENCE_ROWS               = 41
BATCH06_ROWS                         = 8
TOTAL_EVIDENCE_ROWS                  = 49
T2_EVIDENCE_ACCEPTED                 = 49
T2_EVIDENCE_REJECTED                 = 0
T2_PROPOSALS                         = 49
T2_AMBIGUOUS                         = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT       = 12.098765432098766

T3_REVIEWED_SYMBOLS                  = 49
T3_REVIEW_REJECTED                   = 0
T3_UNREVIEWED_PROPOSALS              = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT      = 100.0

CANONICAL_RESOLUTION_COVERAGE_PCT    = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE    = null
CANONICAL_REGISTRY_MUTATION          = false
~~~

Every Batch 06 review remains:

~~~text
canonical_write = false
taxonomy_confidence = null
~~~

## Validation

~~~text
TARGETED_BATCH06_REGRESSION = 20 PASS
RUNTIME_PREVIEW             = PASS
FULL_CR_PLUS_BATCH06        = 178 PASS / 1 SKIP
~~~
