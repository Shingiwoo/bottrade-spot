# SPOT V4 — Canonical BS Plan / READY V1 — Phase 8A/8B

Status: **CANONICAL_PENDING / NO READY AUTHORITY**

## Purpose

Phase 8 assembles the complete BS trade-plan candidate from the exact-generation
Phase 1–7 spine. Phase 8 is the boundary where a later reviewed promotion may
replace the legacy V4 canonical READY owner.

Implementation is deliberately staged:

```text
8A — contract / authority audit
8B — canonical-plan assembler, CANONICAL_PENDING
8C — natural complete-plan acceptance
8D — cross-sector canonical authority cutover
```

8B does **not** create canonical READY.

## Inputs

Exact current state only:

```text
Phase 1 — SPOT_V4_UNIFIED_OPPORTUNITY_V1
Phase 2 — SPOT_V4_UNIFIED_MARKET_CONTEXT_V1
Phase 6 — SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1
Phase 7 — SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1
```

Phase-6 and Phase-7 identity is exact:

```text
opportunity_id + generation_id
```

Market context must match Phase-6 `market_context_id`. Symbol-only joins are
forbidden.

## Pending output

A complete candidate carries:

```text
signal_id
plan_candidate_id
opportunity_id
generation_id
generation_seq
symbol / side
lane / strategy / profile
source provenance
entry plan
generation invalidation
targets
exit profile / exit plan
qualification evidence
causal market context
contract-version tuple
decision_at
plan_hash
```

The candidate is frozen on first post-activation assembly while the same exact
generation remains Phase-7 complete.

## Outcome-leakage boundary

Phase-1 raw source payloads are intentionally not copied into the decision plan
because they may contain post-discovery movement telemetry such as
`peak_move_pct`.

Only source identity / first-seen provenance is carried.

```text
future_source_read = false
outcome_source_read = false
retrospective_join = false
```

## No retroactive canonicalization

Any Phase-7 complete candidate already present at Phase-8 first activation is
frozen as:

```text
OBSERVE_PRE_ACTIVATION_COMPLETE_PLAN
```

It cannot be retroactively converted into a Phase-8 plan candidate.

## States

```text
WAIT_TARGET_EXIT_PLAN
OBSERVE_PRE_ACTIVATION_COMPLETE_PLAN
WAIT_PLAN_INTEGRITY
CANONICAL_PLAN_CANDIDATE
```

`CANONICAL_PLAN_CANDIDATE` means only that the complete immutable-shaped
payload can be assembled causally. It is not READY.

## Authority boundary

```text
AUTHORITY_MODE=CANONICAL_PENDING
ACTIVE_READY_OWNER=LEGACY_V4_CANONICAL_READY_UNCHANGED

READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

No presentation changes are part of Phase 8. Existing Indonesian Telegram
format and Signal Dev presentation work remain deferred to Phase 9.

## Promotion gate

8D may be considered only after:

1. Phase 1–8 regression passes.
2. Runtime/Git blob parity passes.
3. Existing scheduler remains healthy.
4. At least one genuinely post-activation Phase-7 complete generation reaches
   Phase 8 naturally and produces one stable `CANONICAL_PLAN_CANDIDATE`.
5. A repeat cycle produces no spurious candidate mutation/event.
6. Frozen acceptance evidence confirms no outcome/future-data read.
7. A cross-sector promotion PR explicitly supersedes the legacy READY owner for
   new post-cutover generations; duplicate authority is forbidden.
8. Paper/Telegram/BE remain unchanged during 8B/8C.

Tests cannot skip this promotion gate.

## Presentation boundary

Phase 8 does not redesign Telegram or UI.

The later Phase 9 cutover keeps the existing user-facing Signal Dev style:

- Bahasa Indonesia;
- existing Signal Dev / Paper Trade wording;
- WIB timestamps;
- copyable price values;
- existing lifecycle update style.

Only the data owner changes later, from legacy/Fresh-Rotation-specific signal
production to the new Canonical BS Plan.


## Pre-deploy validation

Branch validation against the exact Phase 1–8 pipeline tests:

```text
Python compile = PASS
Phase 1–8 targeted regression = 102/102 PASS
```

A read-only live-state smoke against the current Phase 1/2/6/7 runtime
snapshots produced:

```text
opportunities = 70
CANONICAL_PLAN_CANDIDATE = 0
WAIT_TARGET_EXIT_PLAN = 70

AUTHORITY_MODE = CANONICAL_PENDING
ACTIVE_READY_OWNER = LEGACY_V4_CANONICAL_READY_UNCHANGED
READY_MUTATION = false
PAPER_MUTATION = false
TELEGRAM_MUTATION = false
BE_MUTATION = false
LIVE_ORDER_CHANGE = false
```

The zero candidate count is expected because the current Phase-7 natural state
still has zero `TARGET_EXIT_PLAN_RESEARCH_CANDIDATE`.

An isolated exact-generation synthetic smoke verified complete candidate
assembly, plan-hash stability across a repeated cycle, exclusion of
post-discovery `peak_move_pct` from decision provenance, and zero repeated
event for an unchanged frozen candidate.

## Phase 8C prerequisite persistence repair — 2026-09-22

Phase-6 evidence schema 1.1.0 retains first verified generation identity across
WAIT and temporary feature failures. See the retention section in
SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1.md. Phase-8 authority, natural acceptance
gate, activation watermark and legacy READY owner remain unchanged.

## Research-sector exclusion contract — 2026-09-22

Phase 8 canonical-plan candidates must not imply that Strategy Matrix or
profile research has canonical authority.

Current contract tuple records:

```text
lane_strategy_contract = RESEARCH_ANNOTATION_NOT_DECISION_DEPENDENCY_V1
profile_contract       = RESEARCH_ANNOTATION_NOT_DECISION_DEPENDENCY_V1
```

A plan may therefore have no canonical lane / strategy / profile while those
sectors remain unpromoted. Phase 8 does not synthesize or symbol-join them.

The complete plan remains valid for Phase-8C wiring acceptance when the
authoritative/core fields are complete: exact opportunity/generation, causal
market context, entry, structural invalidation, legal TP1/exit plan, and plan
hash.


## Phase 8D design — atomic canonical READY authority cutover

Phase 8C has passed. Phase 8D therefore promotes the final Unified BS compiler
to READY authority through one shared cutover state.

### Single switch

```text
SPOT_V4_READY_AUTHORITY_CUTOVER_V1
```

Both the legacy V4 RC1 READY owner and Unified BS READY owner read the same
authority state.

Before activation / before `cutover_at`:

```text
legacy READY owner = active
Unified BS         = CANONICAL_PENDING
```

At/after cutover:

```text
legacy new READY   = suppressed
Unified BS READY   = active
duplicate owner    = impossible by contract
```

### Non-retroactive promotion

A `CANONICAL_PLAN_CANDIDATE` already assembled before cutover remains pending.
Only the first complete plan assembly at/after cutover may become:

```text
CANONICAL_READY
canonical_ready = true
immutable = true
```

### Immutable READY registry

Canonical READY rows are copied into an append-only exact-generation registry.
Later upstream WAIT or generation disappearance cannot delete or rewrite the
emitted READY artifact.

### Unpromoted sectors

Lane, Strategy and Profile remain explicit `null` in the canonical plan while
their sectors are unpromoted. Exact research annotations may be preserved
separately but cannot fill canonical fields.

### Initial consumer isolation

Phase 8D writes an isolated READY feed only:

```text
paper_consumer_connected = false
telegram_consumer_connected = false
be_consumer_connected = false
live_order_change = false
```

Signal Dev / Paper / Telegram / UI consumer cutover is not part of Phase 8D.


## Session 6 READY continuity hardening — schema 2.6.0 — 2026-10-07

A Phase-7 -> Phase-8 false-WAIT was found in READY integrity parity. Schema 2.5.0 treated `strategy_id` and `profile_id` parity as hard identity requirements even though both remain unpromoted research annotations.

Before repair, a research-only annotation refresh could keep the same opportunity/generation, qualification ID, symbol, side, canonical Lane, entry/invalidation and target/exit geometry but still return `WAIT_PLAN_INTEGRITY` solely because Strategy/Profile changed or became null.

Schema 2.6.0 restricts hard READY parity to promoted/core fields: exact qualification ID, symbol, side, canonical Lane, market context, entry/invalidation geometry, MEDIUM/SWING parent/timing admission identity where required, and valid target/exit geometry.

Strategy/Profile are annotation-only and no longer READY identity. Negative controls remain fail-closed for symbol, side and Lane mismatch.

Pre-fix reproduction: 4/4 Strategy/Profile mismatch controls returned `WAIT_PLAN_INTEGRITY`. Post-fix: 4/4 proceed to plan assembly, while 3/3 symbol/side/Lane mismatch controls still wait.

Active runtime remains schema 2.5.0 and was not deployed in Session 6.
