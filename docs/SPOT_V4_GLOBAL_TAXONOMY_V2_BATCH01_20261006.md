# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 01 — 2026-10-06

Status: **SOURCE VALIDATED / RESEARCH ONLY / NOT CANONICAL**

## Purpose

Batch 01 is the first source-backed evidence and review tranche for Global Taxonomy V2.

It deliberately targets a small set of active symbols whose network identity is documented clearly enough to test the T2 → T3 workflow without chasing coverage milestones.

## Symbols

~~~text
ADAUSDT
ALGOUSDT
ASTRUSDT
AVAXUSDT
BNBUSDT
CELOUSDT
CFXUSDT
EGLDUSDT
ETHUSDT
~~~

All nine were PENDING_CLASSIFICATION in the frozen T1 active-universe registry before this batch.

## Source-backed proposals

| Symbol | Proposed PRIMARY | Proposed SECONDARY | Official source basis |
| --- | --- | --- | --- |
| ADAUSDT | L1_L2_SCALING | — | Cardano glossary explicitly says Cardano is a Layer 1 |
| ALGOUSDT | L1_L2_SCALING | — | Algorand core-tech page describes direct Layer-1 application execution |
| ASTRUSDT | L1_L2_SCALING | INTEROPERABILITY_BRIDGES | Astar docs label Astar Network Layer 1 and describe Polkadot-connected interoperable applications |
| AVAXUSDT | L1_L2_SCALING | INTEROPERABILITY_BRIDGES | Avalanche docs identify the Primary Network as a special Avalanche L1 and document native cross-L1 interoperability |
| BNBUSDT | L1_L2_SCALING | — | BNB Chain docs explicitly identify BSC as a Layer 1 base network |
| CELOUSDT | L1_L2_SCALING | PAYMENTS | Celo docs state Celo is now an Ethereum Layer 2; official material emphasizes fast low-cost payments |
| CFXUSDT | L1_L2_SCALING | — | Conflux docs describe a public blockchain with its own PoW+PoS consensus and native network; this supports L1/L2/Scaling placement |
| EGLDUSDT | L1_L2_SCALING | — | MultiversX terminology explicitly states MultiversX is Layer 1 |
| ETHUSDT | L1_L2_SCALING | — | Ethereum Foundation documentation explicitly describes Ethereum L1 as the foundational programmable blockchain layer |

## Official source URLs

~~~text
ADA  https://cardano.org/glossary/layer-1/
ALGO https://algorand.co/technology/core-tech
ASTR https://docs.astar.network/docs/use/how-to-guides/layer-1/
AVAX https://build.avax.network/docs/avalanche-l1s
BNB  https://docs.bnbchain.org/bnb-opbnb/core-concepts/why-bsc-requires-opbnb/
CELO https://docs.celo.org/what-is-celo/about-celo-l1/protocol/transaction/native-currency
CFX  https://doc.confluxnetwork.org/docs/general/conflux-basics/what-is-conflux/
EGLD https://docs.multiversx.com/welcome/terminology/
ETH  https://blog.ethereum.org/2026/03/23/l1-l2-ethereum
~~~

CFX is intentionally retained as a research-only proposal because the official source documents the standalone blockchain architecture and native consensus but does not use the exact phrase "Layer 1" in the cited page. T4 canonicalization must preserve this provenance distinction.

## T2 result

Isolated runtime preview against the real T1 registry:

~~~text
EVIDENCE_ACCEPTED                  = 9
EVIDENCE_REJECTED                  = 0
PROPOSALS                          = 9
AMBIGUOUS_PROPOSALS                = 0
PENDING_SYMBOLS_WITH_PROPOSAL      = 9
PROPOSAL_EVIDENCE_COVERAGE_PCT     = 2.2222222222222223
CANONICAL_RESOLUTION_COVERAGE_PCT  = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE  = null
~~~

Proposal coverage is separate from canonical taxonomy coverage.

## T3 result

All nine non-ambiguous proposals were reviewed with action:

~~~text
ACCEPT_PROPOSAL
~~~

Reviewer identity:

~~~text
ASSISTANT_SOURCE_REVIEW_V1
~~~

Review result:

~~~text
REVIEW_ACCEPTED                    = 9
REVIEW_REJECTED                    = 0
REVIEWED_SYMBOLS                   = 9
UNREVIEWED_PROPOSALS               = 0
PROPOSAL_REVIEW_COVERAGE_PCT       = 100.0
CANONICAL_WRITE                    = false
TAXONOMY_CONFIDENCE                = null
~~~

This is a research review, not canonical approval.

## Cutover behavior

The Batch 01 cutover:

1. stages the exact Git SHA;
2. runs T2/T3/batch regression;
3. backs up current T2/T3 inputs and outputs;
4. merges evidence Batch 01 idempotently;
5. rebuilds T2 proposals;
6. merges review Batch 01 idempotently;
7. rebuilds T3 reviews;
8. verifies all nine symbols are present in T2 and T3;
9. verifies canonical coverage is unchanged;
10. atomically replaces research inputs/outputs;
11. stores immutable copies of both batch inputs;
12. provides rollback.

No Web/Paper/systemd/scheduler mutation occurs.

## Verification

~~~text
BATCH01_TARGETED_REGRESSION = 22 PASS
BATCH01_FULL_PREVIEW         = PASS
FULL_CR_PLUS_BATCH01         = 143 PASS / 1 SKIP
CANONICAL_REGISTRY_MUTATION  = NO
DECISION_AUTHORITY           = NONE
EXECUTION_EFFECT             = NONE
~~~

## Next step

After Batch 01 is deployed:

- continue evidence collection in bounded batches;
- keep proposal/review coverage separate from canonical coverage;
- implement T4 canonical PRIMARY + SECONDARY only after reviewed evidence exists;
- implement T5 explicit canonical exclusions separately;
- never use OTHER to accelerate coverage.
