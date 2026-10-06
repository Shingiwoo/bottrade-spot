# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 14 — 2026-10-06

Status: **SOURCE VALIDATED / RESEARCH ONLY / BATCH 13 RUNTIME DEPENDENCY READY**

## Scope

Batch 14 adds eight official-source research classifications:

~~~text
CFGUSDT
CGPTUSDT
CHRUSDT
CTSIUSDT
C98USDT
BTTCUSDT
DGBUSDT
GRTUSDT
~~~

This batch stays inside T2/T3. It does not canonicalize PRIMARY/SECONDARY membership, does not set confidence, and does not perform T5 exclusions.

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| CFGUSDT | RWA | — |
| CGPTUSDT | AI_DATA_COMPUTE | INFRASTRUCTURE_WEB3_INFRA |
| CHRUSDT | INFRASTRUCTURE_WEB3_INFRA | — |
| CTSIUSDT | L1_L2_SCALING | INFRASTRUCTURE_WEB3_INFRA |
| C98USDT | DEFI | — |
| BTTCUSDT | L1_L2_SCALING | INTEROPERABILITY_BRIDGES |
| DGBUSDT | PAYMENTS | L1_L2_SCALING |
| GRTUSDT | INFRASTRUCTURE_WEB3_INFRA | — |

## Expected source-cumulative result

~~~text
PREVIOUS_BATCH_T2_T3              = 105 / 105
BATCH14_ROWS                      = 8
EXPECTED_T2_PROPOSALS             = 113
EXPECTED_T3_REVIEWED              = 113
EXPECTED_REJECTED                 = 0
EXPECTED_AMBIGUOUS                = 0
EXPECTED_PROPOSAL_COVERAGE_PCT    = 27.901234567901234
CANONICAL_RESOLUTION_COVERAGE_PCT = 8.148148148148149
CANONICAL_CLASSIFICATION          = null
~~~

The 27.90% number is proposal-evidence coverage only, not canonical taxonomy coverage.

## Runtime dependency lock

Batch 14 must fail closed unless production Batch 13 is exactly:

~~~text
PREVIOUS_BATCH=13
PREVIOUS_T2_PROPOSALS=105
PREVIOUS_T3_REVIEWED=105
PREVIOUS_BATCH_LOCK=PASS
~~~

## Special anchor note

The current sector framework does not yet define the newer handoff categories `BTC_CORE` and `L1_SMART_CONTRACT`. BTC and ETH are therefore deliberately not forced into legacy categories in this batch. Their anchor/leader semantics require an explicit schema/framework change rather than a coverage shortcut.

## Validation

~~~text
TARGETED_BATCH14_REGRESSION = 17 PASS
FULL_CR_PLUS_BATCH14        = 216 PASS / 1 SKIP
CUTOVER_BASH_SYNTAX         = PASS
RUNTIME_SOURCE_PREVIEW      = PASS
PREVIOUS_RUNTIME            = 105 / 105
EXPECTED_AFTER_CUTOVER      = 113 / 113
~~~

PR governance manifest is recorded in PR #901; this source commit intentionally triggers a fresh governance run after the PR-body manifest was added.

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
