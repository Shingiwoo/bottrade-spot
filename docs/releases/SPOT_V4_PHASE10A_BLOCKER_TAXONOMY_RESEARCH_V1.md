# SPOT V4 — Phase 10A Blocker Taxonomy Research V1

**Status:** DEPLOYED / ACCEPTED / COMPLETE  
**Date:** 2026-09-23  
**Model:** `SPOT_V4_BLOCKER_TAXONOMY_RESEARCH_V1`

## Purpose

Phase 10A separates **canonical blocking effect** from **research continuation**.

It does **not** relax Canonical READY.

A blocker is classified as one of:

```text
HARD
RESEARCH
INFO
```

The classification is orthogonal to the canonical gate:

```text
RESEARCH
  canonical_block       = true
  research_continuation = CONTINUE

HARD
  canonical_block       = true
  research_continuation = FIX_REQUIRED

INFO
  canonical_block       = false
  research_continuation = NOT_APPLICABLE
```

Every output row explicitly preserves:

```text
canonical_gate_bypassed = false
```

## Why Phase 10A was required

Phase 9E initially displayed the earliest visible P3–P8 research error as a
root blocker.

Live audit showed:

```text
P3 observer:
70/70 PHASE3_UPSTREAM_CONTEXT_INCOMPLETE

P8:
4 CANONICAL_READY
66 WAIT_TARGET_EXIT_PLAN
```

Therefore `PHASE3_UPSTREAM_CONTEXT_INCOMPLETE` is not, by itself, a valid
canonical root-blocker inference for every opportunity.

Phase 10A corrects root selection:

- P3/P4 evidence may explain the **origin** of a blocker;
- the canonical root gate is selected from actual P5→P8 gate propagation;
- downstream propagation codes do not replace the upstream root cause.

## Gate / origin model

Example:

```text
P5 WAIT_GEOMETRY
reason = PHASE3_GEOMETRY_INCOMPLETE

root_gate_phase   = P5
root_origin_phase = P3
root_code         = PHASE3_GEOMETRY_INCOMPLETE
class             = RESEARCH
```

UI notation:

```text
[P5←P3] PHASE3_GEOMETRY_INCOMPLETE
*R RESEARCH
```

Another example:

```text
P5 WAIT_GEOMETRY
reason = GEOMETRY_NOT_ENTRYABLE

root_gate_phase   = P5
root_origin_phase = P4
class             = RESEARCH
```

## Propagation codes

The following are downstream propagation codes and are not selected as root
when an upstream non-propagation reason exists:

```text
PHASE5_NOT_ENTRYABLE
PHASE6_NOT_QUALIFIED
PHASE7_NOT_COMPLETE
```

So a chain such as:

```text
[P5] GEOMETRY_NOT_ENTRYABLE
  ↓
[P6] PHASE5_NOT_ENTRYABLE
  ↓
[P7] PHASE6_NOT_QUALIFIED
  ↓
[P8] PHASE7_NOT_COMPLETE
```

has root blocker `GEOMETRY_NOT_ENTRYABLE`, not
`PHASE7_NOT_COMPLETE`.

## Research class

Current research-continuation reasons include:

- `GEOMETRY_NOT_ENTRYABLE`;
- `STRUCTURAL_RETEST_REQUIRED`;
- `FRESH_5M_REQUALIFICATION_REQUIRED`;
- `FRESH_15M_REBASE_REQUIRED`;
- `THESIS_15M_INVALIDATED`;
- `THESIS_NOT_ALIVE`;
- `PRE_ACTIVATION_GENERATION_NO_RETROACTIVE_ENTRY`;
- `PHASE3_GEOMETRY_INCOMPLETE`;
- `PHASE3_RETEST_REQUIRED`;
- `MICRO_INVALIDATION_NOT_ACCEPTED_AS_FINAL_ENTRY_STOP`;
- `PHASE3_ENTRY_GEOMETRY_NOT_ACCEPTED`;
- `ANTI_CHASE_REBASE_REQUIRED`;
- selected non-retroactive downstream lifecycle states.

These remain blocked from Canonical READY, but may continue to accumulate
forward research evidence.

## Hard class

Hard blockers represent integrity, safety, ownership, structural risk, or
exchange-executability failures.

Examples:

- missing/invalid generation identity;
- missing/noncausal market context;
- invalid generation risk;
- active canonical symbol-owner conflict;
- missing liquidity snapshot;
- symbol not TRADING;
- invalid best bid/ask;
- invalid entry/structural invalidation geometry;
- risk geometry mismatch;
- missing Binance `PRICE_FILTER.tickSize`;
- failed TP1 tick normalization;
- invalid exit allocation;
- missing/mismatched Phase 8 exact joins;
- invalid target ladder or missing stop-widening guard.

Unknown reason codes fail closed as:

```text
blocker_class        = HARD
taxonomy_known       = false
research_continuation= FIX_REQUIRED
canonical_block      = true
```

## Binance executability boundary

Current official Binance documentation was checked before this phase.

Binance symbol/account filters include, among others:

- `PRICE_FILTER`;
- `LOT_SIZE`;
- `MIN_NOTIONAL` / `NOTIONAL`;
- other exchange/account filters.

A plan missing required exchange-normalization metadata must therefore remain
hard-blocked from execution-ready canonicalization.

Phase 10A itself does not place orders and does not modify BE.

## Runtime architecture

Phase 10A is a lightweight research observer that runs after Phase 8:

```text
Phase 8 Canonical READY
        ↓
Phase 10A Blocker Taxonomy Observer
        ↓
research/spot_v4_blocker_taxonomy_research_v1/latest.json
        ↓
Canonical Presentation UI
```

It has:

```text
decision_authority = NONE
execution_effect   = NONE
ready_mutation     = false
paper_mutation     = false
telegram_mutation  = false
be_mutation        = false
live_order_change  = false
```

The orchestrator invokes it as a **FAIL_OPEN sidecar after Canonical READY**.
A taxonomy failure cannot revoke or modify an already-produced canonical plan.

No new timer or competing shadow scheduler is added.

## Live pre-deploy evidence

Dry-run against the current 70-opportunity cohort:

```text
opportunity_count          = 70
canonical_ready_count      = 4
canonical_blocked_count    = 66

blocker_class_counts:
  INFO                     = 4
  RESEARCH                 = 66
  HARD                     = 0

root_gate_phase_counts:
  P5                       = 66
  P8                       = 4

root_reason_counts:
  GEOMETRY_NOT_ENTRYABLE                         = 28
  THESIS_15M_INVALIDATED                         = 18
  PHASE3_GEOMETRY_INCOMPLETE                     = 16
  PRE_ACTIVATION_GENERATION_NO_RETROACTIVE_ENTRY = 4
  CANONICAL_READY                                = 4

research_continuation:
  CONTINUE                 = 66
  NOT_APPLICABLE           = 4

unknown_taxonomy_count     = 0
canonical_gate_bypassed    = false
BE mutation                = false
live-order change          = false
```

This confirms that `PHASE7_NOT_COMPLETE` is downstream propagation for the
current blocked cohort, not the current root cause.

## UI semantics

The UI consumes the Phase 10A taxonomy state.

Markers:

```text
*R = RESEARCH
!H = HARD
!? = taxonomy unavailable / unknown fail-closed
```

When origin differs from gate:

```text
[P5←P3]
[P5←P4]
```

The arrow is explanatory only.

If taxonomy state is missing/stale, the presentation falls back only to P5–P8
gate evidence. It does not infer a canonical root blocker from the P3 research
observer.

## Validation

```text
Phase 10A taxonomy tests        = 7/7 PASS
Phase 10A sidecar tests         = 3/3 PASS
Presentation regression         = 24/24 PASS
Python compile                  = PASS
JavaScript syntax               = PASS
Live 70-row dry-run             = PASS
Static contract                 = PASS

Unknown taxonomy               = fail-closed HARD
Canonical gate bypass          = false
Decision authority             = NONE
BE mutation                    = NO
Live-order change              = NO
```

The first presentation regression attempt used the application venv and
therefore lacked FastAPI. Re-running with the production UI venv passed 24/24;
this was an environment mismatch, not a product failure.

## Next phase

Phase 10B may use `research_continuation=CONTINUE` to build a dedicated
forward research lane.

Phase 10B must still preserve:

```text
research continuation ≠ Canonical READY
research continuation ≠ Signal Dev admission
research continuation ≠ BE execution
```


## Production closeout — 2026-09-23

Controlled cutover completed successfully:

```text
FINAL_STATUS                    = PASS_PHASE10A_BLOCKER_TAXONOMY_CUTOVER
DEPLOY_SHA                      = 01ab5a0d9ebc25314529c5b3b2e4d58c26fcf6fa
STARTED_AT                      = 20260923T022422Z

APP_RUNTIME_BLOB_PARITY         = 3/3 PASS
TAXONOMY_STATE                  = PASS
PRESENTATION_STAGING_PARITY     = 9/9 PASS
READ_ONLY_PRESENTATION_PREFLIGHT= PASS
PHASE10A_UI_CONTRACT            = PASS
HTTP_PHASE10A_ACCEPTANCE        = PASS
UI_STATUS                       = FRESH

OPPORTUNITIES_AT_CUTOVER        = 68
READY_AT_CUTOVER                = 4
BLOCKER_CLASSES                 = INFO:4 / RESEARCH:64
UNKNOWN_TAXONOMY                = 0

CANONICAL_GATE_BYPASSED         = FALSE
DECISION_AUTHORITY              = NONE
BE_TIMERS_ENABLED               = 0
LIVE_ORDER_CHANGE               = NO
```

Post-cutover verification:

```text
Unified BS timer                = active
Canonical Signal Dev timer      = active
Fresh Rotation Web              = active
BE enabled timers               = 0

UI model                        = SPOT_V4_CANONICAL_PRESENTATION_V1
UI status                       = FRESH
UI candidates                   = 8
UI canonical ready count        = 11
legacy_fallback                 = false
be_connected                    = false

Top-8 blocker class             = RESEARCH
Top-8 root gate                 = P5
Top-8 root origin               = P4
Top-8 root reason               = GEOMETRY_NOT_ENTRYABLE
P3 observer error as root       = NO
```

Current production presentation:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/current
→ /home/coin_screener_v4_0_0_rc1_1/presentation/releases/
  01ab5a0d9ebc25314529c5b3b2e4d58c26fcf6fa
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PHASE10A_BLOCKER_TAXONOMY-20260923T022422Z/deploy.receipt.txt
```

Rollback:

```text
bash /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_PHASE10A_BLOCKER_TAXONOMY-20260923T022422Z/rollback.sh
```

Phase 10A is complete.
