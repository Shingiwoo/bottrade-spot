# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 04 — 2026-10-06

Status: **SOURCE VALIDATED / RESEARCH ONLY / NOT CANONICAL**

## Scope

Batch 04 adds eight official-source research classifications:

~~~text
GMXUSDT
SNXUSDT
PENDLEUSDT
PYTHUSDT
IMXUSDT
STXUSDT
ZECUSDT
SSVUSDT
~~~

## Proposed classifications

| Symbol | PRIMARY | SECONDARY | Source basis |
| --- | --- | --- | --- |
| GMXUSDT | DEX_TRADING_PERPS | DEFI | GMX official docs define GMX as a decentralized spot and perpetual exchange |
| SNXUSDT | DEX_TRADING_PERPS | — | Synthetix official docs center current protocol use on perpetual markets/trading |
| PENDLEUSDT | DEFI | — | Pendle official docs define Pendle as a permissionless yield-trading protocol integrating DeFi yield primitives |
| PYTHUSDT | ORACLE | — | Pyth official developer hub describes Pyth as a global price layer for smart contracts/applications |
| IMXUSDT | GAMING_METAVERSE | L1_L2_SCALING | Immutable official product page describes a gaming-focused zkEVM/chain using ZK proofs and Ethereum security |
| STXUSDT | BTC_ECOSYSTEM | L1_L2_SCALING | Stacks official docs define Stacks as a Bitcoin Layer 2 for smart contracts and applications |
| ZECUSDT | PRIVACY | PAYMENTS | Zcash official materials describe encrypted electronic cash and private peer-to-peer payments using zero-knowledge technology |
| SSVUSDT | STAKING_RESTAKING | INFRASTRUCTURE_WEB3_INFRA | SSV official docs define a decentralized ETH staking network using Distributed Validator Technology and distributed validator infrastructure |

## Official sources

~~~text
GMX    https://docs.gmx.io/
SNX    https://docs.synthetix.io/
PENDLE https://docs.pendle.finance/
PYTH   https://docs.pyth.network/
IMX    https://www.immutable.com/products/immutable-zkevm
STX    https://docs.stacks.co/learn
ZEC    https://z.cash/
SSV    https://docs.ssv.network/learn/introduction/
~~~

## Measured result

Starting from deployed Batch 03:

~~~text
EXISTING_EVIDENCE_ROWS               = 25
BATCH04_ROWS                         = 8
TOTAL_EVIDENCE_ROWS                  = 33
T2_EVIDENCE_ACCEPTED                 = 33
T2_EVIDENCE_REJECTED                 = 0
T2_PROPOSALS                         = 33
T2_AMBIGUOUS                         = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT       = 8.148148148148149

T3_REVIEWED_SYMBOLS                  = 33
T3_REVIEW_REJECTED                   = 0
T3_UNREVIEWED_PROPOSALS              = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT      = 100.0

CANONICAL_RESOLUTION_COVERAGE_PCT    = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE    = null
CANONICAL_REGISTRY_MUTATION          = false
~~~

The equal 8.148148148148149% proposal-evidence and canonical-resolution figures are coincidental: the 33 reviewed pending symbols are separate from the 33 legacy-classified T1 symbols. No pending Batch 01–04 symbol has been canonicalized.

Every Batch 04 review remains:

~~~text
canonical_write = false
taxonomy_confidence = null
~~~

## Cutover hardening

Batch 04 cutover also corrects inherited section labels to state Batch 04 explicitly and locks cumulative acceptance to:

~~~text
T2 evidence accepted = 33
T2 proposals         = 33
T3 reviewed symbols  = 33
~~~

This prevents a partial merge from passing only because the eight new Batch 04 symbols exist.

## Validation

~~~text
TARGETED_BATCH04_REGRESSION = 20 PASS
RUNTIME_PREVIEW             = PASS
FULL_CR_PLUS_BATCH04        = 164 PASS / 1 SKIP
~~~
