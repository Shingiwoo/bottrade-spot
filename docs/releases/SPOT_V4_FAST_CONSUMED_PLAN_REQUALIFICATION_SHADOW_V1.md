# Spot V4 FAST Consumed-Plan Requalification Shadow V1

Status: **PRODUCTION ACTIVE / NATURAL CYCLE PASS**

Date: 2026-09-30

## Purpose

Measure whether a current FAST-strength episode deserves a **fresh plan**
after the immutable canonical READY plan has already been consumed before
admission.

Primary causal trigger:

```text
FAST_PLAN_TP1_ALREADY_REACHED_BEFORE_ADMISSION
```

This is not a room-threshold relaxation and does not turn WAIT_RETEST,
WAIT_RECLAIM, WAIT_PULLBACK, CHASE, or INVALID into entry.

## R1/R2 evidence basis

The forward false-negative audit showed that after removing historical
`DECISION_MISSING`, a material share of missed +4% episodes had an old plan
whose TP1/geometry was already consumed. The repair target is therefore plan
freshness / generation ownership, not global weakening of RS, flow, anti-chase,
or retest/reclaim gates.

## Contract

```text
current FAST-strength episode
+ latest suppressed FAST generation
+ consumed immutable plan reason
        ↓
register forward-only shadow lineage
        ↓
require CURRENT Sonar qualification
+ exact FAST-strength episode identity
+ CURRENT Entry Decision actionable
+ CURRENT RS strong
+ CURRENT immediate flow active
+ no chase
+ no mature-resistance hard block
+ valid current structural invalidation
        ↓
freeze FRESH SHADOW PLAN
        ↓
forward outcome observation
```

The old canonical plan is preserved only as baseline provenance:

```text
baseline disposition = SUPPRESSED_CONSUMED_PLAN
scored_as_trade       = false
```

The shadow plan freezes:

- current decision-time entry reference;
- current structural invalidation;
- structural risk;
- TP1 = max(4%, 2R) from the **fresh entry**;
- current resistance room;
- 1H setup, 15M structure, 5M execution;
- RS, flow, anti-chase/extension, BTC context;
- exact FAST-strength episode identity;
- immutable shadow-plan SHA256.

## Forward outcome

Outcome begins only **after shadow-plan freeze**. No historical backfill is
allowed.

The first pass observes the same bounded current-price snapshots already
persisted by FAST false-negative evidence and tracks:

```text
TP1_FIRST
STOP_FIRST
OPEN
2h / 6h / 12h snapshots
MFE / MAE from post-freeze observations
```

This is research evidence, not canonical trade PnL.

## Runtime integration

The producer is integrated as a fail-open sidecar inside the existing canonical
Signal Dev PAPER cycle, immediately after the FAST false-negative observer.

No new timer or service is added.

Runtime output:

```text
research/spot_v4_fast_consumed_plan_requalification_shadow_v1/state.json
research/spot_v4_fast_consumed_plan_requalification_shadow_v1/latest.json
research/spot_v4_fast_consumed_plan_requalification_shadow_v1/events.jsonl
```

## Safety boundary

```text
DECISION_AUTHORITY          = NONE
EXECUTION_EFFECT            = NONE
AUTOMATIC_PROMOTION         = false
OUTCOME_FEEDBACK_SELECTION  = false
ADMISSION_CHANGE            = false
QUALITY_THRESHOLD_CHANGE    = false
READY_MUTATION              = false
PAPER_MUTATION              = false
TELEGRAM_MUTATION           = false
BE_MUTATION                 = false
LIVE_ORDER_CHANGE           = false
NEW_SCHEDULER               = false
HISTORICAL_BACKFILL         = false
```

The current WAIT / RS / flow / anti-chase / resistance / structural-risk gates
remain unchanged.

## Validation before deployment

Syntax:

```text
py_compile = PASS
```

Direct zero-argument targeted regression completed with the VPS runtime Python
environment:

```text
new consumed-plan shadow tests                  7/7 PASS
FAST false-negative tests                       6/6 PASS
FAST strength-first admission tests            23/23 PASS
FAST admission lifecycle tests                  7/7 PASS
Sonar FAST qualification tests                 18/18 PASS
Sonar entry-decision forward tests             15/15 PASS
---------------------------------------------------------
completed before pytest-only module boundary   76/76 PASS
```

The host does not currently provide the `pytest` package to either system
Python or the Spot runtime venv; pytest-dependent modules were therefore not
claimed as executed in this predeploy pass.

Read-only current-state dry-run from exact main inputs:

```text
registered                     = 4
shadow_plan_frozen             = 0
waiting_current_qualification  = 4
decisive                       = 0

current consumed-plan symbols:
STGUSDT
ARKUSDT
0GUSDT
GLMRUSDT
```

All four remained WAIT under current gates. This is the intended safety result:
the new shadow does not reinterpret a consumed plan as automatic re-entry.

## Deployment acceptance

After exact-SHA deployment, require:

1. runtime blob parity for module + runner;
2. existing Signal Dev PAPER cycle remains successful;
3. sidecar status = PASS;
4. no historical registration backfill;
5. current WAIT candidates may remain WAIT;
6. a future shadow plan may freeze only after existing qualification and entry
   decision become actionable;
7. lifecycle errors remain zero;
8. no READY/PAPER/Telegram/BE/LIVE mutation;
9. no new scheduler/service;
10. deployment receipt and Git closeout documentation.

## Production activation closeout — 2026-09-30

Exact merged/deployed Git SHA:

```text
2c230cd489cb42b03ea734058263a9a38929250c
```

Controlled runtime cutover used the existing Signal Dev runner lock and changed
only the new research module plus the existing runner integration point.

```text
RUNTIME_HASH_PARITY = PASS
NEW_SCHEDULER       = NO
SERVICE_RESTART     = NO
TIMER_RESTART       = NO
DECISION_AUTHORITY  = NONE
AUTOMATIC_PROMOTION = NO
ADMISSION_CHANGE    = NO
READY_MUTATION      = NO
PAPER_MUTATION      = NO
TELEGRAM_MUTATION   = NO
BE_MUTATION         = NO
LIVE_ORDER_CHANGE   = NO
```

First natural post-cutover Signal Dev cycle:

```text
evaluated_at                  = 2026-09-30T06:33:47.092952Z
Signal Dev status             = PASS_WITH_BLOCKED_ROWS
lifecycle_error_count         = 0
signal_count                  = 579

shadow status                 = PASS
registered                    = 5
shadow_plan_frozen            = 0
waiting_current_qualification = 5
decisive                      = 0
TP1_FIRST                     = 0
STOP_FIRST                    = 0
```

The zero frozen plans are an intended safety result, not a failure: all five
current consumed-plan candidates still failed one or more unchanged current
qualification gates, so no fresh research plan was manufactured merely because
the old plan was consumed.

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FAST_CONSUMED_PLAN_REQUAL_SHADOW-2c230cd4-20260930T063237Z/deploy.receipt.txt
```

Rollback:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FAST_CONSUMED_PLAN_REQUAL_SHADOW-2c230cd4-20260930T063237Z/rollback.sh
```

GitHub-hosted Canonical Governance and Documentation Sync runs continued to fail
before executing any job steps, matching the existing repository Actions
infrastructure condition seen on recent merged PRs. The exact same governance
and documentation-sync scripts were executed from the fresh exact-main VPS
worktree and both passed before merge/deploy.

This closeout authorizes forward evidence collection only. It does not authorize
promotion into canonical FAST admission.

## R1 — superseded WAIT lifecycle accounting

Forward runtime exposed an observability defect after deployment: a registration
that had not frozen a shadow plan remained labelled
`WAIT_CURRENT_QUALIFICATION` even after the same symbol moved to a different
latest canonical generation / FAST-strength episode.

This did not change trading behavior, but it polluted the research denominator
because obsolete registrations looked like active waits.

R1 closes an unfrozen waiting registration only when the lifecycle source
positively proves a different current latest identity for the same symbol:

```text
old registration = generation_A | episode_A
current lifecycle = generation_B | episode_B
        ↓
SUPERSEDED_BEFORE_REQUALIFICATION
```

A temporary source gap does **not** supersede a row. Frozen shadow plans remain
immutable and continue forward outcome observation after later identity rolls.

New reporting:

```text
waiting_current_qualification
superseded_before_requalification
CONSUMED_PLAN_REQUALIFICATION_SUPERSEDED event
```

Safety remains unchanged:

```text
DECISION_AUTHORITY = NONE
ADMISSION_CHANGE = false
READY_MUTATION = false
PAPER_MUTATION = false
TELEGRAM_MUTATION = false
BE_MUTATION = false
LIVE_ORDER_CHANGE = false
NEW_SCHEDULER = false
```

R1 also preserves `SHADOW_PLAN_FROZEN` as a terminal plan-identity state.
A later non-actionable qualification or episode roll cannot demote an already
frozen immutable plan back to WAIT; only its separate `forward_outcome.state`
continues to evolve.

Live predeploy proof on 2026-09-30 showed this was not hypothetical:
`PHAUSDT` had a naturally frozen `DIRECT_ENTRY` shadow plan at
`2026-09-30T06:45:46.817807Z`, but the V1 registration field had later been
overwritten to `WAIT_CURRENT_QUALIFICATION`. R1 projects the same row as
`SHADOW_PLAN_FROZEN / OPEN`.

R1 is lifecycle-accounting correctness only; no RS, flow, anti-chase,
resistance, structural-risk, WAIT or entry threshold is changed.

Predeploy R1 validation:

```text
py_compile                         = PASS
targeted zero-argument regression = 78/78 PASS
live read-only dry-run:
  registered                      = 10
  shadow_plan_frozen              = 1
  waiting_current_qualification   = 5
  superseded_before_requalification = 4
```

### R1.1 — detached frozen-state normalization

The first natural cycle after R1 cutover proved one remaining edge case. A frozen
PHAUSDT plan was no longer present in the current eligible lifecycle loop, so
its persisted V1 `state=WAIT_CURRENT_QUALIFICATION` was not normalized by the
in-loop frozen guard.

R1.1 normalizes **every persisted registration with a frozen shadow plan** to:

```text
state = SHADOW_PLAN_FROZEN
wait_reason_codes = []
```

before continuing forward outcome observation, even when the source lifecycle
row has disappeared or rolled. No plan geometry, gate, selection, admission,
or execution behavior changes.

## Production closeout — R1 / R1.1 lifecycle accounting

Status: **PRODUCTION ACTIVE / EXACT-SHA CUTOVER PASS**

R1 and the detached frozen-state R1.1 repair are production-active.

```text
PR R1                       = #517
R1 merge / deploy SHA       = c72054b6d2f9568f209fac7ec1062f9426b3450f

PR R1.1                     = #518
R1.1 merge / final SHA      = a25d1ca66c4e3b0225ff112de50220d4b71722ad
runtime source SHA256       = 8c01ed13c185169b027e0050f8f154bdf07e417acbacea6d7eed803ebc06d8c6
runtime hash parity         = PASS
runtime py_compile          = PASS

targeted regression         = 79/79 PASS
focused consumed-plan tests = 10/10 PASS
Canonical Governance local  = PASS
Documentation Sync local    = PASS
git diff --check            = PASS
```

GitHub-hosted Canonical Governance and Documentation Sync again failed before
job steps were exposed (`steps=null`). The same repository checks were
executed directly against the exact tree on VPS and passed.

Natural scheduler acceptance:

```text
evaluated_at                    = 2026-09-30T06:57:45.921915Z
Signal Dev status               = PASS_WITH_BLOCKED_ROWS
lifecycle_error_count           = 0

registered                      = 13
shadow_plan_frozen              = 1
waiting_current_qualification   = 5
superseded_before_requalification = 7
TP1_FIRST                       = 0
STOP_FIRST                      = 0
OPEN                            = 1
decisive                        = 0

PHAUSDT:
  state                         = SHADOW_PLAN_FROZEN
  forward_outcome               = OPEN
  frozen_at                     = 2026-09-30T06:45:46.817807Z
  decision_action               = DIRECT_ENTRY
```

This confirms obsolete pre-freeze registrations are no longer counted as
active WAIT once a different current identity is proven, while an immutable
frozen plan cannot be demoted by later qualification/lifecycle drift.

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_FAST_CONSUMED_PLAN_REQUAL_SHADOW_R1_1-a25d1ca6-20260930T0657Z/
deploy.receipt.txt
```

Rollback:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_FAST_CONSUMED_PLAN_REQUAL_SHADOW_R1_1-a25d1ca6-20260930T0657Z/
rollback.sh
```

No service or timer restart was performed.

Safety boundary remains:

```text
DECISION_AUTHORITY = NONE
EXECUTION_EFFECT   = NONE
ADMISSION_CHANGE   = false
READY_MUTATION     = false
PAPER_MUTATION     = false
TELEGRAM_MUTATION  = false
BE_MUTATION        = false
LIVE_ORDER_CHANGE  = false
NEW_SCHEDULER      = false
GATE_CHANGE        = false
```

The next state is **FORWARD COLLECTION — WAIT SAMPLE**. No promotion decision is
authorized from the current 1 frozen / 0 decisive sample.

