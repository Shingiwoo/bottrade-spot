# Spot V4 — Canonical Lane / Unpromoted Profile Decoupling V1

**Date:** 2026-10-07  
**Status:** IMPLEMENTATION CANDIDATE / NOT DEPLOYED  
**Base main:** `15bd66f4d062e22f4a40eb935a4441a68feb6698`  
**Parent forensic:** PR #951  
**Scope:** Phase-6 Final Qualification Evidence only  
**LIVE order:** unchanged / disabled

## Problem

PR #266 promoted exact-generation Unified BS Lane to canonical authority while
Strategy and Profile remain unpromoted research annotations.

The current evidence producer still had one stale dependency:

```text
Arbitrator V2 resolves canonical Lane
-> Profile classifier returns NO_EDGE_UNCLASSIFIED
-> PROFILE_NOT_REVIEWABLE
-> WAIT_STRATEGY_PROFILE
-> causal_identity_verified=false
-> Final Qualification WAIT_LANE_EVIDENCE
```

This allows an unpromoted Profile result to erase an otherwise resolved
canonical Lane.

The repair does **not** redefine Lane selection. A missing/unresolved Lane owner
continues to fail closed.

## Repair

`SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1` advances from schema 1.5.0 to 1.6.0.

New boundary:

```text
Arbitrator V2 cannot resolve Lane
-> WAIT_STRATEGY_PROFILE / downstream WAIT_LANE_EVIDENCE
-> unchanged fail-closed behavior

Arbitrator V2 resolves FAST|MEDIUM|SWING
+ lane-native structure compatibility passes
+ exact identity is valid
+ Profile is unresolved / NO_EDGE_UNCLASSIFIED
-> preserve canonical Lane evidence
-> evidence_status = IDENTITY_EVIDENCE_VERIFIED
-> strategy_profile_status = UNRESOLVED_RESEARCH
-> Profile remains non-authoritative
```

Resolved research profiles are labeled:

```text
strategy_profile_status = RESOLVED_RESEARCH
```

The annotation status is frozen together with the existing exact-generation
identity snapshot.

## Explicitly unchanged

- Strategy Matrix cell definitions;
- Arbitrator V2 static Lane priority;
- FAST Strength ingress isolation;
- exact opportunity/generation/market-context identity;
- future/stale evidence rejection;
- MEDIUM/SWING native HTF compatibility;
- support-safe invalidation;
- active-resistance gate;
- 15M/5M execution readiness;
- momentum/flow gate;
- anti-chase;
- room/TP semantics;
- Parent Thesis and Lane Timing;
- Target/Exit policy;
- READY owner;
- PAPER / Telegram / BE;
- LIVE exchange execution.

Strategy and Profile are **not promoted**.

## Regression controls added

Positive controls:

```text
natural MEDIUM_BREAKOUT
+ resolved MEDIUM Lane
+ NO_EDGE_UNCLASSIFIED Profile
-> IDENTITY_EVIDENCE_VERIFIED

resolved FAST / MEDIUM / SWING Lane
+ forced unresolved Profile
-> Lane retained

Final Qualification
+ valid FAST Lane
+ strategy_id = null
+ profile_id = null
-> core qualification remains eligible
```

Negative controls retained:

```text
NO_REVIEWABLE_MATCH
-> no Lane guessed

missing Lane evidence
-> WAIT_LANE_EVIDENCE

stale Lane evidence
-> WAIT_LANE_EVIDENCE

future Lane evidence
-> WAIT_LANE_EVIDENCE

generation mismatch
-> no symbol-only fallback
```

## Validation

Python compile:

```text
PASS
```

Focused evidence + qualification regression:

```text
69 passed
0 failed
```

Broader Phase-5 through Phase-8 / MEDIUM-SWING regression on candidate:

```text
191 passed
3 failed
```

Exact baseline `main@15bd66f4` with the same suite:

```text
186 passed
3 failed
```

The three failures are identical baseline failures in
`tests/test_spot_v4_final_target_exit_plan_v1.py`:

- `test_research_structural_targets_are_annotation_only`
- `test_research_structural_target_spacing_does_not_change_plan`
- `test_stale_or_mismatched_evidence_is_ignored_not_symbol_joined`

They are the same pre-existing target-count failures already recorded by PR
#916 S6. Differential novel failures:

```text
0
```

The candidate has five additional passing tests relative to baseline.

## Binance documentation verification

Rechecked 2026-10-07:

- https://developers.binance.com/en/docs/products/spot/filters
- https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market

`PRICE_FILTER.tickSize` and Spot kline/market-data contracts are unchanged for
this repair. No exchange filter, order normalization, candle-boundary or
execution behavior is modified.

## Deployment state

```text
RUNTIME_DEPLOYED=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

Next step after review is Session 4 exact identity / stale-handoff audit before
any canonical PAPER cutover.


## Session 4 — exact identity / stale phase-handoff hardening

The implementation branch was first reconciled with current main:

```text
PREVIOUS_BASE=15bd66f4d062e22f4a40eb935a4441a68feb6698
CURRENT_MAIN=3571123242cd896b8aa80fe8af2c6b65f9168745
RECONCILED_HEAD=8ba58d05d4244544259c7dcaddbfe6cd64a0a9b7
SOURCE_CONFLICTS=0
DOCUMENTATION_CONFLICTS=CHANGELOG_ONLY_RESOLVED
```

Current Market Context deliberately creates a new `market_context_id` on each
cycle from `opportunity_id + observed_at`. Therefore the generation identity
freeze must **not** use current `market_context_id` as its archive key.

The intended split is:

```text
FROZEN GENERATION IDENTITY
opportunity_id
+ generation_id
+ entry_policy_id
+ symbol
+ side

CURRENT PHASE HANDOFF ENVELOPE
opportunity_id
+ generation_id
+ market_context_id
+ entry_policy_id
+ symbol
+ side
```

The frozen Lane may therefore originate from an earlier market-context snapshot
of the same generation. That provenance remains visible through
`identity_source_market_context_id`.

### Defect found

Final Qualification indexed Lane evidence only by:

```text
opportunity_id + generation_id
```

and then relied on the evidence freshness TTL.

The normal Unified BS scheduler is protected because Phase 6 Final
Qualification only runs when the same-cycle Qualification Evidence sidecar
returns PASS. However a direct/manual Final Qualification invocation could
consume a prior-cycle evidence file that was still younger than the 15-minute
TTL.

That created a stale phase-handoff acceptance path.

### Repair

`SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1` advances:

```text
1.9.0 -> 1.10.0
```

Before canonical Lane evidence can be used, the evidence envelope must now match
the current Phase-5 row on all of:

```text
opportunity_id
generation_id
market_context_id
entry_policy_id
symbol
side
```

Any mismatch produces:

```text
qualification_status = WAIT_LANE_EVIDENCE
reason = CANONICAL_LANE_EVIDENCE_EXACT_BINDING_MISMATCH
```

and records the mismatched fields in
`lane_evidence_binding_mismatches`.

This check intentionally compares the **current evidence envelope**
`market_context_id`, not `identity_source_market_context_id`. The latter may
remain older for a valid same-generation frozen Lane.

### Regression controls

Added:

```text
old market_context_id + same opportunity/generation -> WAIT_LANE_EVIDENCE
old entry_policy_id   + same opportunity/generation -> WAIT_LANE_EVIDENCE
wrong symbol          + same opportunity/generation -> WAIT_LANE_EVIDENCE
wrong side            + same opportunity/generation -> WAIT_LANE_EVIDENCE

current evidence envelope exact
+ identity_source_market_context_id older
-> QUALIFIED path remains eligible
```

Validation:

```text
Python compile = PASS
focused Evidence + Final Qualification = 74/74 PASS

candidate broader Phase5->8 / MEDIUM-SWING:
196 PASS / 3 FAIL

current main@35711232 same suite:
186 PASS / the same 3 FAIL

DIFFERENTIAL_NOVEL_FAILURES=0
```

The three common failures remain the existing Phase-7 target-count fixture
failures. No Target/Exit code was modified.

### Natural runtime read-only audit

The active runtime remains on Evidence schema 1.5.0 because this PR has not been
deployed.

Latest natural snapshot inspected during Session 4:

```text
ENTRY_CONTEXTS=71
EVIDENCE_CONTEXTS=1
JOINED_EXACT_OPP_GEN=1
HANDOFF_BINDING_MISMATCHES=0
EVIDENCE_SCHEMA=1.5.0
```

No active handoff corruption was observed. The repair closes the deterministic
stale/manual-invocation path before deployment.

### Session 4 deployment state

```text
MERGED=NO
RUNTIME_DEPLOYED=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

Next planned session is Session 5: core Qualification false-WAIT audit.


### Post-validation main drift

After Session-4 validation completed, `main` advanced again to
`2fd9d18708c1d033f748ed860d08d54570fdf867` via Global Taxonomy V2 T9 work.

The two new main-only commits modify Global Taxonomy T9, RELEASE_MANIFEST and
CHANGELOG only; they do not touch Final Qualification, Qualification Evidence,
Entry Policy, Target/Exit, Canonical READY, Parent Thesis, or Lane Timing.

Therefore Session-4 technical evidence remains valid, but PR #955 is
intentionally left behind current main by two commits. Session 5 must reconcile
the implementation branch with then-current main before any additional code
work or merge.


## Session 5 — Core Qualification false-WAIT audit

Session 5 is an **audit / validation session only**. No new production-source
behavior change was authorized because no additional core false-WAIT was proven.

The implementation branch was reconciled through
`main@2fd9d18708c1d033f748ed860d08d54570fdf867` before the audit.

### SOP v2.1 alignment

The current core qualification gates remain aligned with the mandatory analysis
rules:

```text
1H = setup authority
15M = primary entry structure
5M = execution refinement

fresh entry + 15M/5M deterioration -> WAIT
bearish divergence + weakening flow + resistance rejection -> block fresh chase
vertical/chase -> WAIT
invalid / unsafe structural stop -> WAIT
```

The momentum guard does **not** require every indicator family to be green:

```text
single/mixed warning
-> MIXED_CONFIRMATION_CAUTION
-> gate_pass=true

two-timeframe severe cooling
or momentum warning + weak flow + deteriorating RS
-> WAIT
```

This preserves minimum-sufficient confirmation and avoids confirmation stacking.

### Phase-6 blocker classification

Every current Phase-6 blocker path was traced.

| Phase-6 result | Classification | Authority / rationale |
|---|---|---|
| `WAIT_ENTRY_POLICY` | VALID_UPSTREAM_WAIT | Phase 5 is not ENTRYABLE |
| `WAIT_INTEGRITY` | VALID_DATA_WAIT | generation start / exact identity integrity missing |
| `OBSERVE_PRE_ACTIVATION_ENTRY_CANDIDATE` | VALID_NO_RETROACTIVE_GUARD | pre-activation generation cannot be retro-qualified |
| `WAIT_MARKET_CONTEXT` | VALID_CANONICAL_WAIT | current causal Market Context missing / mismatched / incomplete |
| `WAIT_LANE_EVIDENCE` | VALID_AFTER_S3_S4_HARDENING | canonical Lane missing/unresolved/stale/future/unverified/exact-handoff mismatch |
| `WAIT_ANTI_CHASE` | VALID_ENTRY_QUALITY_WAIT | chase premium without rebase |
| `WAIT_INVALIDATION_AUTHORITY` | VALID_ENTRY_QUALITY_WAIT | lane-aware structural invalidation missing/invalid |
| `WAIT_SUPPORT_SAFE_INVALIDATION` | VALID_ENTRY_QUALITY_WAIT | proposed stop is not structurally support-safe |
| `WAIT_THESIS_INVALIDATION` | VALID_MEDIUM_SWING_WAIT | lane-native thesis invalidation unavailable |
| `WAIT_BETTER_ENTRY` | VALID_MEDIUM_SWING_WAIT | thesis structural risk exceeds existing lane cap; no stop widening |
| `WAIT_ACTIVE_RESISTANCE` | VALID_ENTRY_QUALITY_WAIT | active/role-reversal resistance not causally accepted |
| `WAIT_EXECUTION_READINESS` | VALID_ENTRY_TIMING_WAIT | 15M reset / 5M opposition / reclaim not ready |
| `WAIT_MOMENTUM_FLOW` | VALID_FRESH_ENTRY_WAIT | severe LTF cooling or cross-family deterioration |
| `WAIT_RISK_POLICY` | VALID_RISK_WAIT | generation / structural risk invalid |
| `WAIT_OWNER_CONFLICT` | VALID_SINGLE_OWNER_WAIT | active canonical symbol owner already exists |
| `WAIT_LIQUIDITY` | VALID_EXECUTABILITY_WAIT | public Spot liquidity snapshot or bid/ask invalid |
| `REJECT_RESEARCH_CANDIDATE` | VALID_EXECUTABILITY_REJECT | Spot symbol is not currently TRADING / allowed |

No blocker was found to depend on an unpromoted Strategy/Profile field after the
Session-3 repair.

No blocker was found to reuse a stale phase handoff after the Session-4 repair.

### Room authority clarification

The Session-5 plan lists narrow room as a valid safety condition, but current
canonical architecture intentionally does **not** enforce the old 4H-high room
proxy as a Phase-6 hard gate.

Current Phase 6 behavior:

```text
room proxy
-> research annotation only
-> used_for_decision=false
```

This is intentional and already regression-tested:

```text
missing room proxy -> can still qualify
sub-4% room proxy -> can still qualify
```

Minimum target feasibility is owned downstream by Phase 7 Target/Exit. Session 5
therefore does not reintroduce a duplicate Phase-6 room gate.

### Natural candidate dry-run

A read-only candidate dry-run was executed against the current runtime
Entry Policy and Market Context, with all output isolated under
`/mnt/spot/ext/tmp`.

Candidate schemas:

```text
Final Qualification Evidence = 1.6.0
Final Qualification          = 1.10.0
```

Current natural entryable set at the captured cut:

```text
ENTRYABLE = 3
ACMUSDT
BARUSDT
INJUSDT
```

All three produced:

```text
candidate_lane = null
reviewable_matches = []
reason = NO_REVIEWABLE_MATCH
-> CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE
-> WAIT_LANE_EVIDENCE
```

This is a valid canonical Lane wait under PR #266. Session 3 must not invent a
Lane for these rows.

Using the real runtime activation watermark, the candidate dry-run produced:

```text
WAIT_ENTRY_POLICY = 67
WAIT_LANE_EVIDENCE = 3
QUALIFIED = 0
```

No row reached a downstream core gate naturally at that snapshot, so no natural
core false-WAIT can be claimed from this cut.

### Deterministic regression

Focused core authority suite:

```text
candidate PR #955 = 152/152 PASS
current-main baseline = 142/142 PASS
```

The 10 additional candidate tests are Session-3/4 positive and negative
identity controls.

The suite includes:

- #865 entry-quality forensic fixtures;
- RLC active-resistance / bad timing negatives;
- NOM healthy support-safe positive control;
- WIN execution-rejection preservation;
- lane-aware structural invalidation;
- active / role-reversal resistance;
- 15M/5M adaptive execution readiness;
- momentum/flow reload and mixed-caution behavior;
- MEDIUM/SWING dual invalidation;
- Parent Thesis;
- Lane Timing;
- canonical MEDIUM/SWING admission controls.

```text
SESSION5_NEW_PRODUCTION_CODE_CHANGE=NO
SESSION5_FALSE_WAIT_FOUND=NO
SESSION5_THRESHOLD_CHANGE=NO
SESSION5_AUTHORITY_CHANGE=NO
```

### Post-validation main drift

After Session-5 candidate validation, `main` advanced to
`4882778a...` through Global Taxonomy V2 T10.

The main-only diff is Global Taxonomy T10 plus its manifest/changelog and
canonical DATA_CONTRACTS update. It does not modify Final Qualification,
Qualification Evidence, Entry Policy, invalidation, Parent Thesis, Lane Timing,
Target/Exit, or Canonical READY implementation paths.

PR #955 is therefore left behind current main at the end of Session 5 rather
than chasing a moving unrelated taxonomy branch. Reconcile again at the start
of Session 6.

### Session 5 deployment state

```text
RUNTIME_DEPLOYED=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

Next planned session: Session 6 — Phase 7 Target/Exit -> READY continuity audit.


## Session 6 — Phase 7 Target/Exit -> READY continuity audit

Branch was reconciled with `main@4882778a4550ed554698460e36bf1cec30319206` before audit.

Phase 7 already excludes research Target/Exit evidence from decision authority. Canonical fallback remains TP1=`max(4%,2R)` with Binance tick normalization, deterministic Lane-capacity ladder, and FULL_TP1_V1 fail-closed exit.

Phase 8 false-WAIT found: Strategy/Profile research annotation parity was still a hard READY identity check. This was removed; canonical/core identity checks remain unchanged. Canonical READY schema advances `2.5.0 -> 2.6.0`.

Validation:

```text
focused Phase7+Phase8 = 54/54 PASS
focused source controls = 52/52 PASS
broad Phase5->Phase8 candidate = 207/207 PASS
current-main baseline = 186 PASS / 3 FAIL
```

The three baseline failures are stale pre-ladder Phase-7 fixtures; candidate corrects them to test the actual invariant that research evidence cannot change the canonical fallback plan.

Natural runtime read-only audit: Phase7 70/70 WAIT_FINAL_QUALIFICATION; Phase8 68 WAIT_TARGET_EXIT_PLAN + 2 immutable CANONICAL_READY (QUICKUSDT, VTHOUSDT), both with Strategy/Profile null.

No merge or runtime deployment in Session 6.
