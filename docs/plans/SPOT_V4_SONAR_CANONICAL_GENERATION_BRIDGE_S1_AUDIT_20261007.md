# Spot V4 Sonar -> Canonical Generation Bridge — S1 Runtime + Gap Audit

**Date:** 2026-10-07  
**Session:** S1 / maximum 20-minute bounded engineering session  
**Status:** PASS — audit frozen, no runtime/source mutation  
**Repo:** `Shingiwoo/bottrade-spot`  
**Plan PR:** #942  
**Base SHA:** `4a7b6a464d7faba585127bdd030627418f7c795e`  
**Plan SHA at S1 start:** `90fec4fe31ba50619710196cec19b3eff2a79cc5`  
**Scope:** FAST only  
**LIVE:** unchanged / disabled

## 1. Canonical safety rules frozen for this bridge

SOP `SOP-ANALISIS-CRYPTO-v2.1.md` remains authoritative.

The bridge must preserve these semantics:

- current Fresh Registry / Sonar decision is current entry-state authority; historical READY is not automatic entry authority;
- stale READY/plan geometry must not be moved to current price;
- a missed/deep-retest plan may only be refreshed when current structure, flow, RS, room and anti-chase remain valid;
- minimum sufficient confirmation is allowed for FAST, but it does not remove invalidation, anti-chase or current-state revalidation;
- Sonar is not allowed to route directly to PAPER.

## 2. Current runtime ownership and cadence

Read-only SentinelX audit was performed on `control-plane` / `vmi3305168`.

Current timers:

```text
spot-v4-canonical-signal-dev-paper-v1.timer
  every minute at *:*:45
  RandomizedDelaySec=3

spot-v4-strategy-matrix-shadow-v1.timer
  every 5 minutes at *:00/5:00
  RandomizedDelaySec=10
```

The Signal Dev minute runner explicitly keeps a one-cycle causal boundary:

```text
primary Signal Dev PAPER cycle
-> Micro Sonar refresh
-> FAST Strength ingress refresh
-> Major-Mover context / precursor
-> Sonar Fast Qualification
-> Sonar Entry Decision
```

The source comment states that the primary PAPER cycle consumes the prior minute snapshot.

The canonical Unified-BS scheduler runs:

```text
Pure BS + Fresh Rotation refresh
-> FAST Strength ingress
-> Unified Opportunity
-> Unified Market Context
-> Unified Invalidation
-> Unified Generation/Requalification (Phase 4)
-> Final Entry Policy (Phase 5)
-> Final Qualification evidence + Phase 6
-> lane parent/timing gates
-> Final Target/Exit
-> Canonical BS Plan READY (Phase 8)
-> ...
-> Unified Attention Sonar
-> External Intelligence / S2-S4 observers
```

Important consequence:

> current-cycle Unified Attention Sonar is produced **after** Generation/Phase5/6/READY in the 5-minute scheduler.

Therefore the repair must not assume that the current 5-minute Generation owner can synchronously consume a Sonar decision produced later in that same scheduler cycle.

## 3. Existing components already suitable for reuse

### FAST Strength ingress

Current runtime snapshot around 2026-10-07 07:36 UTC:

```text
active          = 8
episodes_opened = 3
episodes_closed = 6
decision_authority = NONE
```

FAST Strength already has stable per-symbol episode identity:

```text
fast_strength_episode_id = FSI-...
episode_started_at
episode_seq
```

### Unified Opportunity

Current runtime snapshot:

```text
opportunities / union = 74
fast_strength_active   = 11
fast_strength_only     = 4
multi_source           = 7
```

Its contract explicitly says:

```text
FAST_ONLY_DISCOVERY_REARM_NO_DIRECT_READY_AUTHORITY
```

FAST-strength provenance in Unified Opportunity already retains the source episode in:

```text
source_provenance[].source = FAST_STRENGTH
source_provenance[].payload.episode_id = FSI-...
```

This is the correct existing Opportunity owner. No second Opportunity registry is required.

### Sonar Entry Decision

Existing action set:

```text
DIRECT_ENTRY
BREAKOUT_CONFIRMATION
WAIT_RETEST
WAIT_PULLBACK
WAIT_RECLAIM
CHASE
INVALID
```

Only:

```text
DIRECT_ENTRY
BREAKOUT_CONFIRMATION
```

are actionable.

Existing safety already downgrades actionability for active-resistance conflict, weak RS, failed BTC context, failed reclaim/post-expansion/vertical chase, reacceleration without retest, and insufficient breakout RS slope.

Each row already exposes:

```text
decision_id
decision_at
evaluated_at
fast_strength_episode_id
action
actionable_entry_shadow
flow
relative_strength
candidate_stage
decision_snapshot.price_at_decision
```

Fresh Registry already preserves freshness by each row's own `evaluated_at`; registry carry-forward does not refresh stale evidence.

### Unified Generation/Requalification

Current Phase-4 constructor accepts only:

```text
invalidation_state
opportunity_state
prior_state
evaluated_at
```

It has **no Sonar Generation Request input**.

Generation identity is already canonical:

```text
UG = hash(Phase4 model + opportunity_id + generation_seq)
```

A fresh generation is currently minted only through existing Phase-4 lifecycle/requalification semantics, including fresh 5M requalification and anti-chase checks.

This owner must be extended/reused; a parallel generation owner is not needed.

## 4. Natural runtime evidence frozen in S1

At approximately 2026-10-07 07:37 UTC the Sonar decision cycle had:

```text
decisions = 6
actionable = 0

WAIT_PULLBACK = 1
WAIT_RECLAIM  = 2
WAIT_RETEST   = 3
```

This is a useful negative control: S1 must not fabricate a Generation Request when no actionable decision exists.

At approximately the same time:

```text
Unified Opportunity:
  74 opportunities

Unified Generation:
  34 GENERATION_ACTIVE_RESEARCH
  40 generation inactive

Final Entry Policy:
  10 ENTRYABLE_RESEARCH_CANDIDATE

Final Qualification:
  2 QUALIFIED_RESEARCH_CANDIDATE
  canonical_ready = DEFER_PHASE8
```

Signal Dev also had four historical FAST READY rows blocked/pending current Sonar revalidation:

```text
RADUSDT  -> SONAR_DECISION_MISSING
HEMIUSDT -> SONAR_DECISION_EVALUATION_STALE
MIRAUSDT -> SONAR_DECISION_MISSING
MOVRUSDT -> SONAR_DECISION_MISSING
```

This proves the downstream FAST admission protection works as intended, but it does not solve the upstream missing-generation problem.

## 5. Exact gap

Current effective causal path:

```text
current Sonar decision
-> can suppress/admit an already-existing READY in Signal Dev
-> cannot request a fresh canonical Generation
```

The missing edge is:

```text
fresh actionable Sonar decision
+ exact FAST Strength episode
+ exact existing Unified Opportunity
-> canonical Sonar Generation Request
-> existing Phase-4 Generation owner
```

Without this edge, a new current FAST episode can be valid now while the only available READY belongs to old geometry. The downstream gate correctly refuses to rebind that old READY, but nothing asks the canonical pipeline to build a new Generation.

## 6. Scheduler constraint found in S1

A Generation Request producer should **not** be inserted after Phase-4 in the 5-minute strategy-matrix chain and then expected to affect the same cycle.

The clean existing cadence is:

```text
minute Signal Dev sidecar
  Micro -> Strength -> Qualification -> Entry Decision
  -> Generation Request producer

next canonical 5-minute Unified-BS cycle
  consume fresh Generation Request
  -> Phase-4 mint/rearm
  -> Phase5/6/#865/READY
```

This preserves the existing causal boundary and avoids a scheduler loop/reorder.

No new high-frequency deep scan is required.

## 7. Exact-identity requirement for S2

A request may become `READY_FOR_CANONICAL_GENERATION` only if all of the following bind exactly:

```text
symbol
fast_strength_episode_id
sonar_decision_id
sonar_decision_at
sonar_evaluated_at
sonar_action
opportunity_id
opportunity source provenance contains the same FAST Strength episode
```

A current minute Sonar episode can be newer than the latest 5-minute Unified Opportunity snapshot.

Observed example during S1:

```text
MANAUSDT:
  current Sonar/FAST episode can advance on minute cadence
  latest Unified Opportunity still contains the prior FSI episode
```

Therefore symbol-only joining is forbidden.

Required behavior:

```text
decision fresh + actionable
but UO does not yet expose same FSI episode
-> WAIT_OPPORTUNITY_EPISODE_BINDING
-> do not mint Generation
```

The next canonical Unified Opportunity refresh can establish the exact binding.

## 8. S2 implementation boundary frozen

S2 should add a canonical request contract, not Generation mutation yet.

Proposed source touchpoints:

```text
screener_v33/spot_v4/sonar_generation_request_v1.py
scripts/spot_v4_sonar_generation_request_v1.py
scripts/spot_v4_canonical_signal_dev_paper_v1.py
tests/test_spot_v4_sonar_generation_request_v1.py
```

Producer insertion point:

```text
SONAR_FAST_QUALIFICATION_SIDECAR PASS
-> SONAR_ENTRY_DECISION_SIDECAR PASS
-> SONAR_GENERATION_REQUEST_V1
```

S2 request states should at minimum distinguish:

```text
READY_FOR_CANONICAL_GENERATION
WAIT_NO_ACTIONABLE_DECISION
WAIT_DECISION_STALE
WAIT_FAST_STRENGTH_EPISODE
WAIT_OPPORTUNITY_EPISODE_BINDING
WAIT_IDENTITY_MISMATCH
REJECT_WAIT_ACTION
REJECT_CHASE_OR_INVALID
```

Only `DIRECT_ENTRY` and `BREAKOUT_CONFIRMATION` can produce a ready request.

S2 itself must still have:

```text
generation_mutation = false
ready_mutation      = false
paper_mutation      = false
live_order_change   = false
```

S3 will make the existing Phase-4 owner consume the request and mint/rearm a fresh Generation while retaining existing geometry, invalidation and anti-chase authority.

## 9. S1 verdict

```text
S1_STATUS=PASS_AUDIT_GAP_FROZEN

SECOND_OPPORTUNITY_OWNER_NEEDED=NO
SECOND_GENERATION_OWNER_NEEDED=NO
DIRECT_SONAR_TO_PAPER=FORBIDDEN

REQUEST_PRODUCER_CADENCE=MINUTE_SIDECAR_AFTER_SONAR_DECISION
REQUEST_CONSUMER_CADENCE=NEXT_CANONICAL_5M_PIPELINE
EXACT_EPISODE_BINDING=REQUIRED
SYMBOL_ONLY_FALLBACK=FORBIDDEN

LIVE_CHANGE=NO
RUNTIME_MUTATION=NO
SOURCE_IMPLEMENTATION_MUTATION=NO
```

Next bounded session: **S2 — Canonical Sonar Generation Request**.
