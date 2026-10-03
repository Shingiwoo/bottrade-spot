# Spot V4 — SONAR S3 Persistent Opportunity → Generation Requalification V1

Status: **DEPLOYED / RUNTIME CUTOVER PASS / FORWARD COLLECTION ACTIVE / MODE NORMALIZATION COMPLETE**
Date: **2026-10-03**

## Objective

S3 measures the P1.5 priority: persistent Opportunity → new causal evidence → requalification → Generation.

S3 does not create a production Generation. It joins the deployed S2 persistent SONAR lineage to the existing research-only SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1 contract.

## Architecture

    S2 persistent SONAR lineage
      → exact current opportunity_id + symbol
      → existing Unified Generation/Requalification V1
      → S3 forward comparison

Existing Phase-4 structural logic is reused rather than duplicated.

## Identity

S2 remains the lineage source: episode_id + symbol → persistent_opportunity_lineage_id → current_opportunity_id.

S3 candidate ownership is deduplicated at the current Opportunity level. Multiple SONAR lineages may converge on one Opportunity; their lineage IDs remain visible but only one Opportunity-level challenger row exists. Symbol-only fallback is prohibited.

## Classifications

- CANONICAL_GENERATION_PRESENT
- NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY
- WAIT_RETEST
- WAIT_REQUALIFICATION
- WAIT_REBASE
- WAIT_GEOMETRY
- THESIS_INVALIDATED
- WAIT_INTEGRITY
- WAIT_EXACT_PHASE4_JOIN
- IDENTITY_COLLISION

A NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY challenger requires an S2 current Opportunity, exact Phase-4 Opportunity+symbol join, no canonical Generation, Phase-4 lifecycle GENERATION_ACTIVE_RESEARCH, and a Phase-4 research generation_id.

This remains observation only; S3 does not mint or bind canonical Generation.

## Required event distinction

- NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY
- SAME_GENERATION_REQUALIFIED
- CANONICAL_GENERATION_BOUND
- S3_REQUALIFICATION_STATE_CHANGED

SAME_GENERATION_REQUALIFIED is emitted only when the same canonical Generation identity persists while the research lifecycle returns to GENERATION_ACTIVE_RESEARCH.

## Predeploy baseline probe

Read-only VPS probe during implementation:

    S2 lineages                              = 35
    current Opportunity groups              = 17
    exact Phase-4 joins                      = 17
    canonical Generation groups             = 5
    Opportunity groups without canonical Gen= 12
    new-generation challengers now          = 0
    WAIT_RETEST                              = 9
    WAIT_REQUALIFICATION                     = 2
    WAIT_GEOMETRY                            = 1
    identity collisions                      = 0

This is not an S3 outcome cohort. The S3 activation watermark starts when the deployed runner first materializes state.

## Causality and safety

    historical backfill    = FALSE
    outcome source read    = FALSE
    future source read     = FALSE
    symbol-only join       = FALSE
    market request         = FALSE
    Opportunity creation   = FALSE
    Generation creation    = FALSE
    Entry mutation         = FALSE
    Qualification mutation = FALSE
    READY mutation         = FALSE
    PAPER mutation         = FALSE
    Telegram mutation      = FALSE
    BE mutation            = FALSE
    LIVE mutation          = FALSE
    automatic promotion    = FALSE
    DECISION_AUTHORITY     = NONE
    EXECUTION_EFFECT       = NONE

S3 reads only S2 and Phase-4 research snapshots and performs no additional Binance request.

## Scheduler

No new scheduler. Existing External Intelligence chain becomes Early Evidence Bridge → Forward Validation → P1.5 Attribution → S2 Evidence Lineage → S3 Persistent Generation Requalification. S3 is fail-open.

## Validation

    focused suite = 43 / 43 PASS
    py_compile    = PASS
    diff check    = PASS

Coverage includes exact identity join, no symbol fallback, duplicate lineage deduplication, wait states, challenger classification, canonical Generation suppression, baseline no-event behavior, both required requalification event classes, canonical Generation observation, future-source rejection, and regressions for S2/Phase-4/External Intelligence.

## Promotion boundary

S3 evidence may support later S4/S6 work. It does not authorize global gate relaxation, direct SONAR entry, production Generation creation, READY/PAPER changes, or automatic promotion.


## Runtime deployment closeout

Implementation and runtime provenance:

```text
PR               = 706
DEPLOY_SHA       = c55b21a313cd0c6452cd9af098b0a689f817abc4
PREDEPLOY_TESTS  = 43 / 43 PASS
RUNTIME_PARITY   = 3 / 3 PASS
RUNTIME_COMPILE  = PASS
PARENT_SMOKE     = PASS
NEW_SCHEDULER    = NO
SERVICE_RESTART  = NO
```

S3 first materialization created the forward activation boundary:

```text
ACTIVATION_WATERMARK = 2026-10-03T04:37:00.237138Z
```

Activation baseline:

```text
S2_LINEAGES                              = 35
OPPORTUNITY_GROUPS                       = 17
EXACT_PHASE4_JOINS                       = 17
CANONICAL_GENERATION_GROUPS              = 6
OPPORTUNITY_WITHOUT_CANONICAL_GENERATION = 11
NEW_GENERATION_CHALLENGERS               = 0
WAIT_RETEST                              = 9
WAIT_REQUALIFICATION                     = 2
IDENTITY_COLLISIONS                      = 0
VERDICT                                  = COLLECT_S3_FORWARD_REQUALIFICATION
```

The first materialization is the baseline and intentionally emitted zero
forward transition events. Historical Phase-4 events were not backfilled into
the S3 forward event ledger.

Safety remained unchanged:

```text
CREATES_GENERATION   = FALSE
AUTOMATIC_PROMOTION  = FALSE
DECISION_AUTHORITY   = NONE
EXECUTION_EFFECT     = NONE
READY_MUTATION       = FALSE
PAPER_MUTATION       = FALSE
TELEGRAM_MUTATION    = FALSE
BE_MUTATION          = FALSE
LIVE_ORDER_CHANGE    = FALSE
```

Runtime scheduler after deployment:

```text
spot-v4-unified-bs-v1.timer = active / enabled
service Result              = success
ExecMainStatus              = 0
```

A natural Unified-BS cycle after the S3 activation boundary was **not yet
observed during this bounded deployment session**. Last observed timer trigger:

```text
Sat 2026-10-03 06:35:09 CEST
```

which precedes S3 activation at approximately 06:37 CEST. Therefore natural
post-deploy validation remains explicitly pending rather than being inferred
from the successful manual sidecar smoke.

Canonical deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_S3_PERSISTENT_GENERATION_REQUALIFICATION-c55b21a3-20261003T043725Z/
deploy.receipt.txt
```

### Runtime mode hygiene

All three runtime files are already owned by `root:root`, and content hash
parity is PASS. Safe-edit created the two new files with modes 0664 and 0660.

Functional execution is not blocked because the parent sidecar invokes the S3
runner through the Python interpreter. Normalization remains a root-only hygiene
action:

```bash
sudo chmod 0644 \
  /home/coin_screener_v4_0_0_rc1_1/app/screener_v33/spot_v4/sonar_persistent_generation_requalification_v1.py

sudo chmod 0755 \
  /home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_sonar_persistent_generation_requalification_v1.py
```

No restart is required after mode normalization.

Current staged status:

```text
S1 = DONE
S2 = DEPLOYED / COLLECTING
S3 = DEPLOYED / COLLECTING
S3 runtime mode normalization = PENDING ROOT HYGIENE
S4 = NOT STARTED
```


## Final runtime verification after root mode normalization

Root mode normalization was completed and verified:

```text
root:root 0644 screener_v33/spot_v4/sonar_persistent_generation_requalification_v1.py
root:root 0755 scripts/spot_v4_sonar_persistent_generation_requalification_v1.py
root:root 0755 scripts/spot_v4_external_intelligence_shadow_v1.py

POST_CHMOD_HASH_PARITY = 3 / 3 PASS
```

A natural Unified-BS cycle after S3 activation has also been observed:

```text
LAST_TRIGGER              = Sat 2026-10-03 06:45:07 CEST
S3_EVALUATED_AT           = 2026-10-03T04:46:27.745786Z
S3_AFTER_ACTIVATION       = TRUE
TIMER_ACTIVE              = active
TIMER_ENABLED             = enabled
SERVICE_RESULT            = success
SERVICE_EXIT              = 0
```

Natural forward state:

```text
S2_LINEAGES                              = 37
CURRENT_OPPORTUNITY_GROUPS               = 16
EXACT_PHASE4_JOINS                       = 16
CANONICAL_GENERATION_GROUPS              = 7
OPPORTUNITY_WITHOUT_CANONICAL_GENERATION = 9
NEW_GENERATION_CHALLENGERS               = 0
WAIT_RETEST                              = 5
WAIT_REQUALIFICATION                     = 2
IDENTITY_COLLISIONS                      = 0
EVENT_COUNT_THIS_CYCLE                   = 7
EVENTS_TOTAL                             = 9
```

Observed events are genuine post-activation S3 events. They currently include
Opportunity observations and requalification state changes. No
`NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY` challenger has occurred yet.

Canonical final runtime status:

```text
FINAL_STATUS = PASS_S3_RUNTIME_CUTOVER_COMPLETE
S3_STATUS    = DEPLOYED_COLLECTING
S4_STATUS    = NOT_STARTED
```
