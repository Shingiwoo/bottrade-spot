# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 20 — 2026-10-07

Status: **SOURCE VALIDATED / RESEARCH ONLY / BATCH 19 RUNTIME DEPENDENCY READY**

## Scope

Batch 20 adds eight official-source research classifications:

~~~text
AUDIOUSDT
BATUSDT
CYBERUSDT
DUSKUSDT
HOTUSDT
PHAUSDT
REQUSDT
RIFUSDT
~~~

All eight symbols are present in frozen active T1 and absent from production T2 at preparation time.

## Proposed classifications

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| AUDIOUSDT | SOCIAL_CONSUMER | — |
| BATUSDT | SOCIAL_CONSUMER | PAYMENTS |
| CYBERUSDT | L1_L2_SCALING | SOCIAL_CONSUMER, AI_DATA_COMPUTE |
| DUSKUSDT | PRIVACY | RWA, L1_L2_SCALING |
| HOTUSDT | DEPIN | INFRASTRUCTURE_WEB3_INFRA |
| PHAUSDT | DEPIN | AI_DATA_COMPUTE, PRIVACY |
| REQUSDT | PAYMENTS | INFRASTRUCTURE_WEB3_INFRA |
| RIFUSDT | BTC_ECOSYSTEM | INFRASTRUCTURE_WEB3_INFRA, DEFI |

This remains T2/T3 proposal/review only. Secondary memberships are descriptive and must not be double-counted in canonical breadth.

## Expected source-cumulative result

~~~text
PREVIOUS_BATCH_T2_T3              = 153 / 153
BATCH20_ROWS                      = 8
EXPECTED_T2_PROPOSALS             = 161
EXPECTED_T3_REVIEWED              = 161
EXPECTED_REJECTED                 = 0
EXPECTED_AMBIGUOUS                = 0
EXPECTED_PROPOSAL_COVERAGE_PCT    = 39.75308641975309
CANONICAL_RESOLUTION_COVERAGE_PCT = 8.148148148148149
CANONICAL_CLASSIFICATION          = null
~~~

39.7531% is proposal-evidence coverage only, not canonical classification coverage.

## Runtime dependency lock

~~~text
PREVIOUS_BATCH=19
PREVIOUS_T2_PROPOSALS=153
PREVIOUS_T3_REVIEWED=153
PREVIOUS_BATCH_LOCK=PASS
~~~

## Source notes

AUDIO and BAT are consumer-facing content/attention ecosystems from official Audius and BAT documentation.

CYBER is L1/L2-first because Cyber documentation explicitly identifies an OP Stack Ethereum L2, with social and AI as secondary roles.

DUSK is privacy-first because Dusk documentation defines privacy-preserving infrastructure for regulated onchain finance; RWA and L1 are secondary.

HOT and PHA are DePIN-first because their official materials describe distributed hosting/cloud compute supplied by network participants.

REQ is payments-first because the Request protocol is built around payment requests, invoices and payment-network extensions.

RIF is Bitcoin-ecosystem-first because RIF is explicitly Rootstock/Bitcoin infrastructure with Bitcoin DeFi and open-source builder tools.

## Validation

~~~text
TARGETED_BATCH20_REGRESSION = 17 PASS
FULL_CR_PLUS_BATCH20        = 240 PASS / 1 SKIP
CUTOVER_BASH_SYNTAX         = PASS
RUNTIME_SOURCE_PREVIEW      = PASS
PREVIOUS_RUNTIME            = 153 / 153
EXPECTED_AFTER_CUTOVER      = 161 / 161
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
