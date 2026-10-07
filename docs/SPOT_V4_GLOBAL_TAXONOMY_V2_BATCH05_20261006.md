# Spot V4 — Global Taxonomy V2 — Evidence + Review Batch 05 — 2026-10-06

Status: **SOURCE VALIDATED / RESEARCH ONLY / NOT CANONICAL**

## Scope

Batch 05 adds eight official-source research classifications:

~~~text
FETUSDT
THETAUSDT
ICPUSDT
ENSUSDT
CHZUSDT
MANAUSDT
SANDUSDT
APEUSDT
~~~

## Proposed classifications

| Symbol | PRIMARY | SECONDARY | Source basis |
| --- | --- | --- | --- |
| FETUSDT | AI_DATA_COMPUTE | — | ASI Alliance official materials state FET powers a decentralized AI ecosystem spanning AI services, agents, models, data and compute |
| THETAUSDT | AI_DATA_COMPUTE | DEPIN | Theta EdgeCloud official materials describe distributed AI infrastructure, GPU compute, inference and decentralized community nodes |
| ICPUSDT | INFRASTRUCTURE_WEB3_INFRA | — | ICP official docs describe a network of independent blockchain subnets hosting canisters and sovereign cloud infrastructure |
| ENSUSDT | INFRASTRUCTURE_WEB3_INFRA | — | ENS official docs define a distributed naming system on Ethereum mapping human-readable names to machine identifiers |
| CHZUSDT | SOCIAL_CONSUMER | L1_L2_SCALING | Chiliz official docs describe a self-sovereign blockchain for sports/entertainment and fan engagement |
| MANAUSDT | GAMING_METAVERSE | SOCIAL_CONSUMER | Decentraland official docs describe a decentralized social virtual world with games, events and user-owned assets |
| SANDUSDT | GAMING_METAVERSE | — | The Sandbox official docs describe a metaverse with games, social hubs and creator-built experiences |
| APEUSDT | GAMING_METAVERSE | SOCIAL_CONSUMER | ApeCoin official materials tie APE to Otherside metaverse play, commerce, community, gamers and creators |

## Measured result

Starting from deployed Batch 04:

~~~text
EXISTING_EVIDENCE_ROWS               = 33
BATCH05_ROWS                         = 8
TOTAL_EVIDENCE_ROWS                  = 41
T2_EVIDENCE_ACCEPTED                 = 41
T2_EVIDENCE_REJECTED                 = 0
T2_PROPOSALS                         = 41
T2_AMBIGUOUS                         = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT       = 10.123456790123457

T3_REVIEWED_SYMBOLS                  = 41
T3_REVIEW_REJECTED                   = 0
T3_UNREVIEWED_PROPOSALS              = 0
T3_PROPOSAL_REVIEW_COVERAGE_PCT      = 100.0

CANONICAL_RESOLUTION_COVERAGE_PCT    = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE    = null
CANONICAL_REGISTRY_MUTATION          = false
~~~

Research proposal coverage crossing 10% does not change canonical status.

Every Batch 05 review remains:

~~~text
canonical_write = false
taxonomy_confidence = null
~~~

## Validation

~~~text
TARGETED_BATCH05_REGRESSION = 20 PASS
RUNTIME_PREVIEW             = PASS
FULL_CR_PLUS_BATCH05        = 171 PASS / 1 SKIP
~~~
