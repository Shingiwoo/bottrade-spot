# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 12 — 2026-10-06

Status: **SOURCE VALIDATED / RESEARCH ONLY / NOT CANONICAL**

## Scope

Batch 12 adds eight official-source research classifications:

~~~text
HYPEUSDT
LINEAUSDT
METISUSDT
MANTAUSDT
EULUSDT
MORPHOUSDT
CETUSUSDT
ETCUSDT
~~~

This batch follows the T2/T3 boundary defined by Global Taxonomy V2. It adds evidence and reviewed proposals only. T4 remains the owner of canonical PRIMARY/SECONDARY membership support, and T5 remains the owner of canonical exclusion semantics.

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| HYPEUSDT | DEX_TRADING_PERPS | L1_L2_SCALING |
| LINEAUSDT | L1_L2_SCALING | — |
| METISUSDT | L1_L2_SCALING | — |
| MANTAUSDT | L1_L2_SCALING | PRIVACY |
| EULUSDT | DEFI | — |
| MORPHOUSDT | DEFI | — |
| CETUSUSDT | DEX_TRADING_PERPS | DEFI |
| ETCUSDT | L1_L2_SCALING | — |

## Source interpretation notes

HYPE is proposed as DEX/Trading/Perps primary because the current official protocol documentation centers the fully onchain perpetual/spot order-book stack; its L1 network identity is retained as secondary context.

MANTA retains Privacy as secondary because current official documentation separately describes Manta Pacific as an Ethereum L2 and Manta Atlantic as a ZK network for privacy-preserving credentials/identity.

ETC is retained as a research-only L1/L2/Scaling proposal because the cited official developer documentation clearly describes a standalone decentralized programmable blockchain, while canonical T4 review must preserve the exact provenance rather than infer confidence.

## Measured result

Starting from deployed Batch 11:

~~~text
EXISTING_EVIDENCE_ROWS               = 89
BATCH12_ROWS                         = 8
TOTAL_EVIDENCE_ROWS                  = 97
T2_EVIDENCE_ACCEPTED                 = 97
T2_EVIDENCE_REJECTED                 = 0
T2_PROPOSALS                         = 97
T2_AMBIGUOUS                         = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT       = 23.950617283950617

T3_REVIEWED_SYMBOLS                  = 97
T3_REVIEW_REJECTED                   = 0
T3_UNREVIEWED_PROPOSALS              = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT      = 100.0

CANONICAL_RESOLUTION_COVERAGE_PCT    = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE    = null
CANONICAL_REGISTRY_MUTATION          = false
~~~

Every Batch 12 review remains:

~~~text
canonical_write = false
taxonomy_confidence = null
~~~

The 25% proposal-evidence milestone has **not** been reached yet. Proposal coverage is a research metric and does not change canonical taxonomy coverage.

## Validation

~~~text
TARGETED_BATCH12_REGRESSION = 17 PASS
RUNTIME_PREVIEW             = PASS
FULL_CR_PLUS_BATCH12        = 208 PASS / 1 SKIP
CUTOVER_BASH_SYNTAX         = PASS
~~~

The full regression scope is the exact 107 PASS / 1 SKIP Capital Rotation suite from Historical Replay V2 plus all Global Taxonomy V2 tests through Batch 12.

## Safety

~~~text
PROPOSAL_ONLY                  = YES
REVIEW_ONLY                    = YES
CANONICAL_REGISTRY_MUTATION    = NO
CANONICAL_WRITE                = NO
DECISION_AUTHORITY             = NONE
EXECUTION_EFFECT               = NONE
WEB_RESTART                    = NO
PAPER_TIMER_CHANGE             = NO
NEW_SCHEDULER                  = NO
READY_MUTATION                 = NO
TELEGRAM_MUTATION              = NO
BE_MUTATION                    = NO
LIVE_ORDER_CHANGE              = NO
~~~
