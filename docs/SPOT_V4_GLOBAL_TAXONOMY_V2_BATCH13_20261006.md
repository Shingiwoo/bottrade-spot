# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 13 — 2026-10-06

Status: **SOURCE VALIDATED / RESEARCH ONLY / BATCH 12 RUNTIME DEPENDENCY REQUIRED**

## Scope

Batch 13 adds eight official-source research classifications:

~~~text
AEROUSDT
HBARUSDT
IOTAUSDT
LTCUSDT
DASHUSDT
HIVEUSDT
BNTUSDT
BCHUSDT
~~~

This batch remains strictly inside the Global Taxonomy V2 T2/T3 boundary. It does not canonicalize PRIMARY/SECONDARY membership and does not write exclusion state. T4/T5 retain those responsibilities.

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| AEROUSDT | DEX_TRADING_PERPS | DEFI |
| HBARUSDT | L1_L2_SCALING | — |
| IOTAUSDT | L1_L2_SCALING | — |
| LTCUSDT | PAYMENTS | — |
| DASHUSDT | PAYMENTS | PRIVACY |
| HIVEUSDT | SOCIAL_CONSUMER | L1_L2_SCALING |
| BNTUSDT | DEX_TRADING_PERPS | DEFI |
| BCHUSDT | PAYMENTS | — |

## Source interpretation notes

AERO is proposed from Aerodrome's current official description as Base's decentralized trading and liquidity hub.

HBAR and IOTA are supported directly by official Layer 1 descriptions.

LTC and BCH remain Payments-only proposals. BCH is deliberately not forced into BTC_ECOSYSTEM merely because it originated from Bitcoin history; this batch uses explicit current project-function evidence rather than lineage heuristics.

DASH receives Privacy only as a secondary proposal because official Dash documentation explicitly describes optional privacy alongside its payments focus.

HIVE uses Social/Consumer as primary because official developer documentation identifies decentralized social networking as its initial and most successful application category; its standalone blockchain identity is secondary context.

BNT uses Bancor's official project repository as source provenance because that repository explicitly documents the decentralized trading/yield protocol and onchain AMM functionality.

## Measured source-cumulative result

Starting from **merged source Batch 12** (not from production runtime):

~~~text
SOURCE_BATCH12_EVIDENCE_ROWS          = 97
BATCH13_ROWS                          = 8
TOTAL_EVIDENCE_ROWS                  = 105
T2_EVIDENCE_ACCEPTED                 = 105
T2_EVIDENCE_REJECTED                 = 0
T2_PROPOSALS                         = 105
T2_AMBIGUOUS                         = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT       = 25.925925925925924

T3_REVIEWED_SYMBOLS                  = 105
T3_REVIEW_REJECTED                   = 0
T3_UNREVIEWED_PROPOSALS              = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT      = 100.0

CANONICAL_RESOLUTION_COVERAGE_PCT    = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE    = null
CANONICAL_REGISTRY_MUTATION          = false
~~~

The research proposal-evidence metric has crossed the 25% milestone. This is **not** canonical taxonomy coverage and creates no trading authority.

## Runtime dependency lock

Production was still Batch 11 (89/89) when Batch 13 was prepared because Batch 12 exact-SHA cutover requires root privilege unavailable to the SentinelX agent policy.

Batch 13 therefore adds a fail-closed precondition:

~~~text
PREVIOUS_BATCH=12
PREVIOUS_T2_PROPOSALS=97
PREVIOUS_T3_REVIEWED=97
PREVIOUS_BATCH_LOCK=PASS
~~~

The Batch 13 cutover must abort before mutation unless production first reaches the exact Batch 12 state.

## Validation

~~~text
TARGETED_BATCH13_REGRESSION = 17 PASS
SOURCE_CUMULATIVE_PREVIEW   = PASS
FULL_CR_PLUS_BATCH13        = 212 PASS / 1 SKIP
CUTOVER_BASH_SYNTAX         = PASS
PRODUCTION_DEPENDENCY_READY = FALSE_WHILE_BATCH11_ACTIVE
~~~

The full regression scope preserves the exact 107 PASS / 1 SKIP Capital Rotation suite frozen by Historical Replay V2 plus all Global Taxonomy V2 tests through Batch 13.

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
