# Spot V4 MEDIUM / SWING Foundation Repair Plan V1

**Date:** 2026-10-06
**Status:** PLAN / IMPLEMENTATION HANDOFF
**Priority:** P0/P1 foundation correctness
**Runtime mutation in this PR:** NO
**Target runtime after implementation:** canonical PAPER
**LIVE order:** MUST remain disabled

## 1. Why this is a new PR

This work must not be appended to PR #865.

PR #865 is already complete, merged, deployed, and active in canonical PAPER for the Entry Quality P0 repair. Reopening or extending that PR would mix two different correctness scopes:

- PR #865: entry-quality gates and lane-aware invalidation selection at qualification time;
- this plan: MEDIUM/SWING lane-native thesis ownership, native HTF structural evidence, execution-vs-thesis lifecycle, lane-aware timing, regime/room semantics, and lane-native target/exit behavior.

This work also must not be implemented inside PR #717 or PR #864:

- PR #717 is forensic/design evidence for SWING lane-native invalidation and explicitly authorizes no runtime change.
- PR #864 is a broader Confluence Thesis Layer planning PR and must not silently become the canonical MEDIUM/SWING lane owner.

A dedicated implementation lineage is therefore required.

## 2. Existing contracts that must be preserved

This plan is additive to existing canonical contracts. It must not contradict them.

### PR #865 — Entry Quality P0

Preserve all active gates introduced by PR #865:

- lane-aware structural invalidation selection;
- support-safe invalidation;
- active-resistance gate;
- adaptive 15M/5M execution readiness;
- fresh-entry momentum/flow guard;
- current-state revalidation;
- no stale historical READY reuse.

MEDIUM/SWING work may enrich the evidence and ownership behind these gates, but must not weaken them.

### PR #493 — Lane Capture Objectives V2

Use as the current semantic target for future design:

- FAST: ~2–12h, ~+4% to +10% primary capture objective;
- MEDIUM: ~1–2d, ~+20% to +40%;
- SWING: <=~7d, ~+50% to +100%+.

These are calibration objectives, not guaranteed returns, fixed TP values, or hard future-outcome labels.

### PR #266 — Canonical Lane ownership

Preserve the current exact-generation canonical Lane owner:

    Phase-6 exact generation evidence
    -> frozen lane arbitration
    -> FAST | MEDIUM | SWING

Do not introduce a second Lane owner.

### PR #24 / #98 — FAST/MEDIUM timing evidence

Preserve the useful timing separation:

    15M structure owner
    -> 5M execution refinement
    -> 1H context

For MEDIUM this becomes the lower-timeframe entry layer beneath a stronger 4H/1H thesis layer; it is not the complete MEDIUM thesis by itself.

### PR #26 / #27 — SWING Timing Adapter

Reuse the causal SWING timing concepts:

    HTF context
    -> closed 15M CHoCH/BOS
    -> causal 5M/15M trigger
    -> entry window

Do not silently route SWING through FAST timing semantics.

### PR #717 — SWING lane-native invalidation forensic

Treat as required forensic evidence:

- SWING 22/22 historical PAPER signals used 5M invalidation anchors;
- MEDIUM 67/67 used 5M invalidation anchors;
- execution invalidation and thesis invalidation are distinct;
- blindly widening a stop to 4H/D1 is not authorized.

### PR #72 — dual invalidation precedent

Reuse the architectural lesson:

    local execution stop
    !=
    structural thesis invalidation

Risk must not be made artificially attractive by a micro stop that does not represent thesis failure.

### PR #864 — Confluence Thesis Layer

Reuse evidence reconciliation where useful, but keep ownership boundaries clear. This MEDIUM/SWING repair must not depend on #864 becoming canonical unless a later explicit promotion says so.

## 3. Confirmed current gap after PR #865

The active post-#865 qualification layer now expects lane-aware structural invalidation:

    FAST   -> 5M / 15M
    MEDIUM -> 15M / 1H
    SWING  -> 1H / 4H

However the upstream Phase-5 entry-policy payload currently supplies structural candidates centered on:

    generation candidate -> 5M
    thesis candidate     -> 15M

Therefore:

- MEDIUM can often fall back to 15M without proving a lane-native 1H/4H thesis;
- SWING can fail closed because the expected 1H/4H candidate is not natively supplied;
- native D1/4H SWING thesis state is not yet a canonical lifecycle owner;
- execution failure and campaign/thesis failure are not yet represented as separate canonical states.

This repair must close that producer/consumer gap rather than loosen Phase-6 fail-closed behavior.

## 4. Target MEDIUM architecture

Preferred analytical ownership:

    4H  = setup / trend authority
    1H  = structural confirmation + parent thesis
    15M = primary entry timing
    5M  = optional execution refinement

Fresh LONG example:

    4H bullish setup
    -> 1H HH/HL or accepted reclaim/BOS
    -> 15M reset/retest
    -> 15M HL/reclaim/continuation acceptance
    -> optional 5M precision
    -> ENTRY

Invalidation separation:

    EXECUTION_INVALID
    = the current 15M/5M entry attempt failed

    THESIS_INVALID
    = the 1H/4H MEDIUM thesis failed

Execution failure must not automatically destroy the parent MEDIUM thesis.

## 5. Target SWING architecture

Preferred analytical ownership:

    W1 / D1 = regime / reference context
    D1 / 4H = structural thesis
    1H      = confirmation / timing
    15M     = entry precision
    5M      = optional fill precision only

Fresh LONG example:

    W1/D1 regime supportive
    -> D1/4H thesis confirmed
    -> 1H active leg/reclaim confirms
    -> 15M entry structure accepts
    -> optional 5M precision
    -> ENTRY

Invalidation separation:

    EXECUTION_INVALID
    = current 1H/15M/5M execution attempt failed

    THESIS_INVALID
    = 4H/D1 SWING thesis failed

A 5M or 15M execution failure must not by itself prove SWING thesis failure.

## 6. Non-negotiable safety rule: do not blindly widen stops

This plan does not authorize:

    SWING -> move SL to nearest D1 support
    MEDIUM -> move SL to nearest 4H support

If structural invalidation is too far from the proposed entry:

    structural risk too large
    -> WAIT BETTER ENTRY

not:

    force entry
    -> widen SL
    -> manufacture a poor risk profile

Execution geometry and thesis geometry must be stored separately.

## 7. Implementation plan — 10 sessions x 20 minutes

Total engineering timebox: approximately 200 minutes, excluding any additional debugging required by failed acceptance gates.

### Session 1 — Active-runtime ownership and gap audit

**Goal:** map the exact post-#865 authority chain before changing behavior.

Trace:

    Lane
    -> market context
    -> HTF structure producer
    -> invalidation producer
    -> generation
    -> entry policy
    -> qualification
    -> target/exit
    -> READY
    -> Signal Dev PAPER

Required checks:

- prove which 1H/4H/D1 closed-candle structural fields already exist;
- prove which fields are native vs reconstructed;
- identify exact producer missing the 1H/4H candidates expected by Phase 6;
- determine whether current MEDIUM/SWING lane selection uses true HTF structure or mostly 5M/15M/4H strength proxies;
- inspect current PAPER natural evidence, including ADXUSDT FAST and MEMEUSDT MEDIUM as post-#865 controls;
- freeze representative MEDIUM/SWING fixtures before code changes.

**Exit criteria:** exact file/function owner map and gap matrix; no duplicate producer design.

### Session 2 — Native HTF structural evidence

**Goal:** provide causal closed-candle structure at the timeframes MEDIUM/SWING actually require.

Required outputs should include, where causally available:

MEDIUM:
- 4H setup/trend state;
- 1H HH/HL/LH/LL;
- 1H BOS/CHoCH;
- 1H structural support/demand;
- active 1H/4H leg.

SWING:
- D1 structure/reference;
- 4H HH/HL/LH/LL;
- 4H BOS/CHoCH;
- 4H structural support/demand;
- 1H confirmation state;
- W1/D1 regime context where already available.

Rules:

- closed candles only;
- no future candle leakage;
- no hindsight swing confirmation before its causal confirmation timestamp;
- reuse existing SMC/S/R producers before adding new logic.

**Exit criteria:** deterministic native HTF evidence with timestamps/provenance and causal-cut tests.

### Session 3 — Lane ownership hardening

**Goal:** prevent a strong short-horizon move from becoming MEDIUM/SWING solely because lower-timeframe momentum/RS is strong.

MEDIUM must require causal evidence compatible with:

    4H setup
    + 1H structural support/confirmation
    + MEDIUM-duration remaining thesis

SWING must require causal evidence compatible with:

    D1/4H structural thesis
    + 1H confirmation
    + SWING-duration regime/room compatibility

Do not use future realized return to classify Lane.

Do not create a second canonical Lane owner; enrich the evidence consumed by the existing owner.

**Exit criteria:** known short-horizon movers do not get promoted to SWING only from 5M/15M strength; valid existing lane controls remain classifiable.

### Session 4 — Dual invalidation model

**Goal:** implement two independent state concepts.

Per exact thesis/generation:

    execution_invalidation
    thesis_invalidation

MEDIUM target authority:

    execution = 15M / optional 5M
    thesis    = 1H / 4H

SWING target authority:

    execution = 1H / 15M / optional 5M precision
    thesis    = 4H / D1

Required behavior:

- preserve support-safe geometry from #865;
- do not reuse a micro execution anchor as thesis failure;
- do not automatically widen economic SL to HTF support;
- if structural risk is unacceptable, WAIT for better location;
- persist exact timeframe, anchor, confirmation time, scope, and provenance.

**Exit criteria:** producer now supplies the lane-native candidates Phase 6 expects; missing native evidence fails closed.

### Session 5 — Parent thesis + child execution lifecycle

**Goal:** represent a persistent MEDIUM/SWING thesis separately from individual entry attempts.

Proposed parent states:

    BUILDING
    CONFIRMED
    WAIT_ENTRY
    ACTIVE
    EXECUTION_FAILED_WAIT_REENTRY
    DEGRADED
    INVALID

Required identity:

    thesis_id
    opportunity_id
    generation_id
    market_context_id
    lane

Behavior:

    child execution invalid
    -> economic attempt may close
    -> parent thesis may remain alive
    -> require fresh causal generation for re-entry

    thesis invalid
    -> parent campaign terminates
    -> no further supported re-entry from that thesis

Do not reuse a stale generation after execution failure.

**Exit criteria:** ALICE-style requalification can be represented without turning stale geometry into a new entry; LSK-style later thesis failure can terminate the campaign.

### Session 6 — Lane-aware entry timing

**Goal:** make the entry trigger consistent with the lane's thesis.

MEDIUM:

    4H setup intact
    -> 1H thesis intact
    -> 15M reset/retest
    -> 15M reclaim/HL/BOS/acceptance
    -> optional 5M precision
    -> entry

SWING:

    D1/4H thesis intact
    -> 1H confirmation/reacceleration
    -> 15M entry acceptance
    -> optional 5M precision
    -> entry

Preserve #865 resistance, support-safe, and momentum/flow gates.

A 5M LL during SWING may invalidate the current micro execution attempt, but must not automatically invalidate the parent SWING thesis.

**Exit criteria:** timing decisions expose setup authority, entry-structure authority, execution precision, and thesis authority separately.

### Session 7 — Regime and remaining-move compatibility

**Goal:** make longer-horizon lanes respect their business meaning.

MEDIUM:

    BTC bullish/supportive strongly preferred
    bearish/risk-off -> exceptional only with explicit independent strength/recovery evidence

SWING:

    BTC bullish/supportive normally required for standard LONG continuation
    risk-off continuation -> fail closed by default
    reversal-transition candidate -> wait for confirmation

Remaining-move assessment should use causal structural room, active supply/resistance, current location, and lane horizon.

Do not create crude hard gates:

    MEDIUM room >= 20%
    SWING room >= 50%

The objective bands are calibration semantics, not guaranteed available room at every entry.

**Exit criteria:** lane-regime compatibility and structural remaining-room state are decision inputs with explicit reason codes.

### Session 8 — Lane-native target / exit semantics

**Goal:** stop treating MEDIUM/SWING as FAST plus more TP levels.

MEDIUM target intent should prefer:

    4H / D1 liquidity and supply milestones
    + 1H structural runner management

SWING target intent should prefer:

    D1 / W1 structural/liquidity milestones
    + 4H/1H runner management

TP1 remains a first edge/milestone. TP-count capacity remains presentation-compatible but is not the definition of Lane.

Do not change exit behavior solely because there are TP5/TP10 slots.

**Exit criteria:** target source/provenance is lane-native when available; fallback behavior remains explicit and tested.

### Session 9 — Causal replay and regression

**Goal:** validate the entire foundation before runtime cutover.

Required cohorts:

- MEDIUM healthy controls;
- MEDIUM fast-SL / later-recovery cases;
- SWING TP-first cases;
- SWING SL-first / later-recovery cases from #717;
- RLC/PHA entry-quality fixtures;
- ALICE requalification fixture;
- LSK true later-thesis-failure fixture;
- current post-#865 PAPER controls where mature enough.

For every fixture report:

    old lane
    new lane
    old entry decision
    new entry decision
    execution invalidation
    thesis invalidation
    parent thesis state
    re-entry eligibility
    target/exit source
    future leakage
    reason-code delta

Required outcomes:

- bad thesis -> BLOCK/WAIT;
- good thesis + bad timing -> WAIT / fresh execution later;
- good thesis + good timing -> READY;
- execution failure != automatic thesis failure;
- no future leakage.

**Exit criteria:** deterministic replay/regression PASS with no unexplained healthy-control collapse.

### Session 10 — Merge and direct canonical PAPER cutover

**Default policy: NO mandatory shadow phase.**

After Sessions 1-9 pass:

    reviewed exact SHA
    -> merge
    -> clean exact-SHA regression
    -> backup current runtime
    -> deploy exact source
    -> source/hash parity
    -> canonical PAPER activation
    -> first natural scheduler acceptance

Forward validation then happens directly on canonical PAPER.

This is allowed because:

- LIVE order remains disabled;
- PAPER exercises the real READY/Signal Dev/Telegram/lifecycle path;
- correctness regressions are easier to trace in the actual consumer chain than in a detached shadow.

A shadow phase is required only if Sessions 1-9 leave an unresolved experimental policy question rather than a deterministic correctness repair.

**Mandatory post-cutover checks:**

- source parity;
- scheduler success;
- lifecycle error count;
- duplicate Signal Dev episode count;
- retroactive READY count;
- MEDIUM/SWING WAIT/READY distribution;
- invalidation timeframe/source;
- entry quality;
- TP/SL/MFE/MAE;
- re-entry after execution failure;
- thesis invalidation behavior;
- Telegram consistency;
- LIVE order still disabled.

## 8. Direct-PAPER acceptance policy

The deployment path for this repair is:

    offline causal fixtures
    -> deterministic source tests
    -> full regression
    -> merge
    -> canonical PAPER

There is no mandatory multi-day shadow soak before PAPER.

PAPER itself is the forward-validation environment.

Do not bypass replay/regression merely because PAPER is non-live.

## 9. Abort / rollback criteria

Immediately stop or rollback if any of these occur after PAPER cutover:

- source/hash parity mismatch;
- future candle leakage;
- widespread unexplained all-WAIT collapse;
- healthy MEDIUM/SWING controls disappear without attributable reason;
- SWING silently falls back to 5M thesis invalidation;
- MEDIUM/SWING micro execution failure kills a healthy parent thesis;
- stale generation is reused after execution failure;
- duplicate Signal Dev/Telegram episodes;
- lifecycle errors increase materially;
- existing #865 resistance/support/momentum gates are bypassed;
- LIVE-order hard block changes.

## 10. Explicit non-goals

This repair does not:

- enable LIVE exchange execution;
- promote Strategy/Profile solely to solve MEDIUM/SWING;
- infer Lane from future MFE;
- widen every SWING stop to D1;
- widen every MEDIUM stop to 4H;
- remove #865 entry-quality gates;
- replace the canonical Lane owner with the research Strategy Matrix;
- make PR #864 Confluence Thesis Layer automatically authoritative;
- rewrite historical PAPER outcomes.

## 11. Implementation order

    S1 active authority audit
    -> S2 native HTF structure
    -> S3 lane ownership hardening
    -> S4 dual invalidation
    -> S5 parent thesis lifecycle
    -> S6 lane-aware timing
    -> S7 regime + remaining move
    -> S8 lane-native target/exit
    -> S9 causal replay/regression
    -> S10 direct canonical PAPER

Do not start with targets or indicator tuning before S2-S5 establish the lane-native thesis foundation.

## 12. Definition of done

The foundation repair is complete only when the system can answer, for one exact MEDIUM/SWING opportunity:

    WHY is this MEDIUM or SWING?
    WHICH timeframe owns the thesis?
    WHICH timeframe owns entry structure?
    WHICH timeframe is only execution precision?
    WHAT invalidates this execution attempt?
    WHAT invalidates the parent thesis?
    IF execution fails but thesis survives, can a fresh generation re-enter?
    IS BTC/regime compatible with this lane?
    IS current location/remaining structural room compatible?
    WHERE are lane-native target milestones?
    DOES the current PAPER lifecycle preserve those distinctions?

And the canonical PAPER runtime must prove:

    SOURCE_PARITY = PASS
    SCHEDULER = PASS
    SIGNAL_DEV = PASS
    DUPLICATE = 0
    RETROACTIVE_READY = 0
    LIVE_ORDER = DISABLED
