# Spot V4 — Candidate Workspace CW-1 Root Layout V1

Status: **PRODUCTION ACTIVE / EXACT-SHA CUTOVER PASS**  
Date: **2026-10-02**  
Scope owner: **P7 Candidate Workspace / Presentation**  
Base Git main: `d0dbb73e11e4e49a3fdfc44593d757a58d38948a`

## Scope

CW-1 implements only the operator-frozen root layout correction:

~~~text
Trade Decision Board = full width / compact
Rotation Candidates  = full width / detailed
~~~

The existing root order remains:

~~~text
Market Movers
Trade Decision Board
Rotation Candidates
Open PAPER
Candidate Detail
~~~

## Changes

- root comparison container changed from two equal desktop columns to one full-width stacked column;
- explicit `candidate-workflow-stack` presentation marker added;
- TDB and Rotation panels remain existing read models and retain their current JavaScript behavior;
- CSS asset version bumped so the layout change cannot be hidden by the previous browser stylesheet cache;
- regression tests updated for the new frozen layout and a dedicated CW-1 guard added.

## Explicitly unchanged

~~~text
BS decision semantics
Discovery / Opportunity / Market Context
Lane / Strategy / Profile
Entry / Qualification / Target / Exit
READY
PAPER
Telegram canonical signal path
BE
LIVE orders
Candidate Detail semantics
SEB cohort / watermark
Binance browser connection count
~~~

CW-2, chart work and alert work are not part of this change.

## Validation

Pre-cutover validation used an isolated Git archive of the feature branch. Production activation was then completed through the dedicated exact-SHA CW-1 cutover.

~~~text
CW1 dedicated regression functions = 2/2 PASS
superseded FUI-2A zero-fixture regressions = 6/6 PASS
combined static regression = 8/8 PASS
~~~

The host system Python currently has no `pytest` module, so this document does not claim a full pytest-suite run. GitHub/CI or a project test environment should provide the full suite gate before/with production cutover.

## Deployment

~~~text
PRODUCTION_PRESENTATION_BEFORE = 8d5dffa1a93d0661388916586848bacbba306d40
DEPLOY_SHA = ce12d9d0273c8d752d8bcd33fb678436fc14f69e
CURRENT_PRESENTATION = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/ce12d9d0273c8d752d8bcd33fb678436fc14f69e
PRODUCTION_CUTOVER = PASS
STAGE_PARITY = 21/21 PASS
CW1_STATIC_PREFLIGHT = PASS
READ_ONLY_APP_PREFLIGHT = PASS
RELEASE_PARITY = PASS
SEB_WATERMARK_PRESERVED = PASS
HEALTH = PASS / status=FRESH / decision_authority=NONE
ROOT_MARKERS = PASS
ROLLBACK_TARGET = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/8d5dffa1a93d0661388916586848bacbba306d40
~~~

Production activation completed at exact merged SHA `ce12d9d0273c8d752d8bcd33fb678436fc14f69e`.

Receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_CW1-ce12d9d0-20261002T050110Z/deploy.receipt.txt`

Post-deploy verification was performed after Git main had advanced to `44230b6d1672e1e0f2197d90575372ff17c94fc2`. The deployed CW-1 SHA is an ancestor of that main, so no Git divergence was introduced.
