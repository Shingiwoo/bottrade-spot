# Spot V4 Sonar Forward Repair R1-R6 — Runtime Closeout 2026-09-28

Status: **DEPLOYED / VERIFIED / FORWARD EVIDENCE ACCUMULATING**

## Scope

This closeout records the production-PAPER/runtime deployment of PR #473 after the
FAST Strength ingress work from PR #474/#475 had already become canonical.

The deployed repair covers:

- R1 — causal Unified Attention Sonar Forward Tracker V2;
- R2 — Sonar UI metric semantics;
- R3 — lane-aware terminal INVALID repair;
- R4 — Major-Mover context consumption repair;
- R5 — outcome-blind causal replay + negative controls;
- R6 — clean forward-only detector/decision cohort.

The superseded R7 duplicate PAPER fastpath was **not** implemented. Existing
FAST_STRENGTH canonical PAPER ownership remains the only production-PAPER path.

## Exact Git identity

```text
IMPLEMENTATION_PR          = 473
MERGE_SHA                  = 76e3a18cee697d8a8a5762a55dcd175d1cbf3692
DEPLOYED_GIT_SHA           = 76e3a18cee697d8a8a5762a55dcd175d1cbf3692
SOURCE_BRANCH              = docs/sonar-forward-audit-repair-handoff-20260928
```

The reviewed source was deployed from an exact detached worktree at the merge
SHA. The mutable `/home/bottrade-spot-sync` working tree was not used as a
runtime source.

## Predeploy / regression evidence

```text
R4-R6 focused acceptance        = PASS
combined targeted regression    = 74/74 PASS
Python compile                  = PASS
R5 negative-control gate        = PASS
automatic promotion             = false
```

R5 positive forensic fixtures:

```text
QI / ONE / RARE / QNT / GLMR
```

R5 negative controls:

```text
RESOLV / BABY / IO / TNSR / 2Z
```

Outcome-blind replay reclassified 41 recovery-lane historical INVALID episodes
as proven non-terminal from evidence frozen at decision time. Outcome fields
were inspected only after classification: 21 later reached +5% and 11 later
reached +10%. Negative-control reclassification count was 0.

## Core runtime deployment

Active runtime:

```text
/home/coin_screener_v4_0_0_rc1_1/app
```

Core cutover result:

```text
CORE_RUNTIME_BLOB_PARITY        = 10/10 PASS
PY_COMPILE                      = PASS
UNIFIED_BS_RESTART              = NO
SIGNAL_DEV_RESTART              = NO
BE_MUTATION                     = NO
LIVE_ORDER_CHANGE               = NO
```

Retained predeploy backup:

```text
/mnt/spot/backup/release/
20260928T151353Z_spot_v4_pr473_core_predeploy
```

Core deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PR473_R1_R6-76e3a18c-20260928T151353Z/core.deploy.receipt.txt
```

Core rollback:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PR473_R1_R6-76e3a18c-20260928T151353Z/rollback-core.sh
```

## Natural scheduler acceptance

Post-cutover natural cycles completed successfully:

```text
spot-v4-unified-bs-v1.timer                   = active / enabled
spot-v4-canonical-signal-dev-paper-v1.timer   = active / enabled
Unified BS service result                     = success / exit 0
Canonical Signal Dev PAPER result             = success / exit 0
BE enabled timers                             = 0
```

No duplicate READY/PAPER owner was introduced.

## R1 Forward Tracker V2 activation

Activation:

```text
MODEL                  = SPOT_V4_UNIFIED_ATTENTION_SONAR_FORWARD_V2
ACTIVATION_AT          = 2026-09-28T15:19:10.465680Z
ACTIVATION_GIT_SHA     = 76e3a18cee697d8a8a5762a55dcd175d1cbf3692
HISTORICAL_BACKFILL    = false
STALE_PROVENANCE       = forbidden
PRE_PULSE_UPDATE       = forbidden
NEW_BINANCE_REQUEST    = false
OUTCOME_CHANGES_SELECTION = false
```

The first natural V2 cycle registered new post-activation opportunities and
initially left them `WAIT_SOURCE_CURRENT` until a timestamp-valid price source
was observed. This is expected causal behavior and explicitly avoids stale
provenance anchors.

The closeout verification later observed continuing forward accumulation. Counts
are lifecycle-driven and are not fixed release constants.

## R6 clean forward cohort activation

```text
MODEL                         = SPOT_V4_SONAR_CLEAN_FORWARD_COHORT_V2
ACTIVATION_AT                 = 2026-09-28T15:15:18.546584Z
ACTIVATION_GIT_SHA            = 76e3a18cee697d8a8a5762a55dcd175d1cbf3692
HISTORICAL_BACKFILL           = false
OUTCOME_FEEDBACK_TO_SELECTION = false
DETECTOR_AND_DECISION_COHORTS = separate
AUTOMATIC_PROMOTION           = false
```

Natural cycles added new decision observations without retroactive imports.
Detector and decision quality remain separate measurements.

## Presentation deployment

Canonical presentation release:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/
76e3a18cee697d8a8a5762a55dcd175d1cbf3692
```

Canonical symlink:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/current
→ /home/coin_screener_v4_0_0_rc1_1/presentation/releases/
  76e3a18cee697d8a8a5762a55dcd175d1cbf3692
```

Presentation cutover:

```text
CUTOVER_AT                    = 2026-09-28T20:43:51Z
STAGE_PARITY                  = 15/15 PASS
RELEASE_PARITY                = 15/15 PASS
fresh-rotation-web.service    = active / running
UNIFIED_BS_RESTART            = NO
SIGNAL_DEV_RESTART            = NO
BE_MUTATION                   = NO
LIVE_ORDER_CHANGE             = NO
```

HTTP acceptance:

```text
GET /health      = 200
GET /api/latest  = 200
GET /sonar       = 200
GET /            = 200
```

R2 UI markers verified live:

```text
Pulse Registrations   = PASS
Unique Opportunities  = PASS
Decision Samples      = PASS
Resolved 180m         = PASS
Current Calibration   = PASS
```

Presentation receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PR473_R1_R6-76e3a18c-20260928T151353Z/ui-cutover.receipt.txt
```

The cutover script performs atomic `presentation/current` switching, restarts
only `fresh-rotation-web.service`, performs HTTP/API/UI acceptance, and restores
the previous presentation release automatically on failure.

## Final ownership / safety

```text
READY_OWNER                       = SPOT_V4_CANONICAL_BS_PLAN_READY_V1
PAPER_OWNER                       = SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1
FAST_STRENGTH_INGRESS_474_475     = PRESERVED
DUPLICATE_PAPER_FASTPATH          = NO
MEDIUM_CHANGE                     = NO
SWING_CHANGE                      = NO
BE_MUTATION                       = NO
BE_ENABLED_TIMERS                 = 0
LIVE_ORDER_CHANGE                 = NO
MAJOR_MOVER_DECISION_AUTHORITY    = NONE
AUTOMATIC_PROMOTION               = false
```

## Final status

```text
R1 = DEPLOYED / ACTIVE
R2 = DEPLOYED / ACTIVE
R3 = DEPLOYED / ACTIVE
R4 = DEPLOYED / ACTIVE
R5 = COMPLETE / FROZEN REPLAY EVIDENCE
R6 = DEPLOYED / FORWARD EVIDENCE ACCUMULATING
R7 = SUPERSEDED / NOT IMPLEMENTED

FINAL_STATUS = PASS_PR473_FULL_RUNTIME_CLOSEOUT
```
