# URGENT / P0 — Spot V4 Signal Entry Quality Forensic

**Date:** 2026-10-06
**Severity:** P0 / URGENT
**Scope:** Canonical Spot V4 READY / Signal Dev entry-quality path
**Evidence cohort:** BS#900000793 through BS#900000815 (23 signals)
**Primary fixture:** BS#900000806 — RLCUSDT
**Mode:** causal closed-candle forensic replay; no live-order mutation

## Executive summary

A causal replay of 23 consecutive Signal Dev admissions identified an entry-quality architecture defect that is independent from stale READY/admission synchronization.

The strongest failure is BS#900000806 RLCUSDT:

- Canonical plan created SWING LONG with entry=0.5629 and SL=0.5570.
- At the decision cut, 15M retained higher-timeframe bullish context, but 5M had already printed LL -> LH; there was no fresh 5M HL/reclaim/reacceleration.
- 15M and 5M momentum were cooling/deteriorating.
- Spot participation was weak: rVol ~= 0.44x and taker buy ~= 49.7%.
- The production S/R engine identified a mature 15M support zone around 0.55489-0.56438 and computed a structural invalidation near 0.54956.
- Canonical SL 0.5570 was therefore **inside the support zone**, not below structural invalidation.
- By the later admission cut, 0.557 had broken, price traded to 0.5318, and the same area had role-reversed into active 5M resistance. The Signal Dev admission still occurred around 0.5573.

This is not a single-symbol anomaly. Across BS#900000793-815, every signal used a 5M invalidation timeframe, including SWING signals, and several signals were admitted while inside active resistance or with canonical stops placed inside the support geometry.

## Evidence artifacts

Tracked with this report:

- research/spot_v4_signal_entry_quality_forensic_v1/BS900000793_to_BS900000815_forensic_summary_v1.json
- research/spot_v4_signal_entry_quality_forensic_v1/BS900000806_RLCUSDT_causal_technical_replay_v1.json
- research/spot_v4_signal_entry_quality_forensic_v1/BS900000806_RLCUSDT_forensic_replay_v1.json

The cohort replay completed **23/23 without replay errors**.

## Cohort result

| Metric | Result |
|---|---:|
| Signals replayed | 23 |
| Replay errors | 0 |
| Current state INVALID | 20 |
| Current state OPEN | 2 |
| EXECUTION_REJECTED | 1 |
| Canonical invalidation timeframe = 5M | **23 / 23** |
| Decision inside active resistance | **15 / 23** |
| Admission inside active resistance | **10 / 23** |
| Canonical stop inside decision support zone | **9 / 23** |
| 5M latest structure = LH + LL | **5 / 23** |
| 15M latest structure = LH + LL | **4 / 23** |
| Decision rVol < 1.0x | **12 / 23** |
| Decision taker buy < 50% | **8 / 23** |
| 15M MACD histogram negative | **6 / 23** |
| 1H RS vs BTC negative at decision | 2 / 23 |
| 1H RS vs BTC negative at admission | 6 / 23 |

These counts are diagnostic evidence, not independent proof that every counted signal must be rejected. The defect is that these conditions can coexist with an authoritative READY/admission path without the expected lane-aware structure, momentum, S/R, and invalidation constraints.

## Primary fixture — BS#900000806 RLCUSDT

### Canonical signal

    symbol       = RLCUSDT
    lane         = SWING
    entry        = 0.5629
    SL           = 0.5570
    decision_at  = 2026-10-05T15:50:46.241114Z
    admitted_at  = 2026-10-05T16:10:46.915640Z

### Decision-cut structure

15M retained bullish parent context:

    HH 0.673
    -> pullback
    -> HL 0.557

5M execution structure was not reaccelerating:

    HH 0.6126
    -> LL 0.557
    -> LH 0.602

Therefore the causal state was:

    HTF / 15M bullish context
    -> 5M LL
    -> rebound only to LH
    -> no new HL
    -> no reclaim
    -> no reacceleration confirmation
    -> fresh LONG should remain WAIT

### Decision-cut momentum / flow

Replay values:

    1H RSI14              = 89.33
    15M RSI14             = 59.33
    5M RSI14              = 50.59
    15M MACD histogram    = -0.00522
    15M MACD hist slope   = -0.00178
    5M MACD histogram     = -0.00275
    spot rVol 1H          = 0.44x
    spot taker buy ratio  = 49.7%

Interpretation:

    1H hot
    -> 15M cooling
    -> 5M reset / deterioration
    -> weak spot participation
    -> no buyer dominance
    -> WAIT momentum reload / reclaim

### Decision-cut S/R and invalidation geometry

Production S/R replay:

    15M SUPPORT
    base   = 0.5570
    bottom = 0.5548916
    top    = 0.5643794

    S/R structural_invalid = 0.5495556
    Canonical SL           = 0.5570

Therefore:

    support zone = 0.55489-0.56438
    canonical SL = 0.5570

The canonical stop was **inside** the mature support zone.

A normal support retest could therefore trigger the stop before structural invalidation occurred.

### Admission-cut state

Closed 5M path immediately before admission:

    22:55-22:59 WIB
    low   0.5488
    close 0.5528

    23:00-23:04 WIB
    low   0.5318
    close 0.5443

    23:05-23:09 WIB
    rebound
    close 0.5579

At that point the S/R engine classified the former 0.557 support area as active 5M role-reversal resistance:

    bottom = 0.5483882
    top    = 0.5603177
    admission price ~= 0.5573
    inside_active_resistance = true

Required decision flow should have been:

    0.557 support breaks
    -> do not LONG
    -> wait reclaim above role-reversal resistance
    -> hold above
    -> form fresh HL
    -> then evaluate LONG

Instead the Signal Dev episode admitted the LONG during the rebound into that resistance.

## Root-cause candidates

### P0-A — Entryability is accepted before execution structure is ready

Observed path permits a generation anchor / risk geometry state to become entryable while the LTF execution structure is still bearish or resetting.

For RLC:

    15M setup context valid
    + generation anchor acceptable
    != 5M execution ready

Expected fresh-entry minimum:

    15M setup remains valid
    + 5M fresh HL / reclaim / reacceleration
    + no material resistance conflict
    + momentum reload / non-deterioration
    + sufficient remaining room

The policy must preserve minimum-sufficient-confirmation semantics; this is not a request to stack redundant gates.

### P0-B — Canonical invalidation owner is not lane-aware

The cohort shows:

    invalid_tf = 5m
    for 23 / 23 signals

including SWING signals.

This creates a design mismatch:

    lane/thesis = MEDIUM or SWING
    -> entry execution may use 5M
    -> canonical stop is also forced to 5M

Execution timeframe and thesis invalidation timeframe are not equivalent.

Required architecture:

    5M = execution precision where appropriate
    15M/1H/4H = structural invalidation owner according to lane + strategy + setup

A SWING setup must not automatically inherit a 5M stop merely because 5M is used for execution.

### P0-C — S/R evidence is available but not effective as a Canonical entry gate

The replay confirms the production S/R engine can already produce:

    nearest_support
    nearest_resistance
    inside_active_resistance
    structural_invalid
    support maturity
    role reversal

Yet 15 of 23 decisions were inside active resistance and 10 of 23 admissions were still inside active resistance.

This evidence should be consumed by Canonical qualification / entry policy in a way that prevents:

    LONG entry
    while price is inside active resistance
    without accepted breakout / reclaim semantics

Nearest-resistance distance can remain diagnostic; being **inside** an active resistance is the critical condition.

### P0-D — Momentum deterioration is not stopping fresh-entry promotion

RLC was promoted while:

    15M MACD histogram < 0 and deteriorating
    5M MACD histogram < 0
    spot rVol ~= 0.44x
    taker buy ~= 49.7%

Momentum does not need every timeframe aligned, but fresh entry should not be promoted through an active LTF reset without a reload / reclaim event.

### P0-E — Revalidation at admission is insufficient

Some signals had a much healthier creation-time state than admission-time state.

The admission path must revalidate current evidence and must not treat historical READY as sufficient authority.

Required sequence:

    historical plan / READY
    -> refresh closed candles
    -> re-evaluate 15M/5M structure
    -> re-evaluate active S/R / role reversal
    -> re-evaluate momentum / flow / RS
    -> validate current invalidation geometry
    -> only then admit

A material state transition such as support -> broken -> role-reversal resistance must invalidate a historical LONG eligibility state until a fresh reclaim occurs.

## Signal-level first-pass classifications

| BS | Symbol | First-pass forensic finding |
|---:|---|---|
| 900000793 | SEI | 15M LH+LL; admission inside resistance |
| 900000794 | AXS | momentum acceptable, but decision inside active resistance |
| 900000795 | PARTI | resistance + SL inside support + 15M LH/LL |
| 900000796 | NEIRO | resistance + SL inside support + 15M LH/LL |
| 900000797 | PENGU | resistance + SL inside support + weak rVol |
| 900000798 | PORTAL | 5M LH/LL + resistance + rVol ~0.13x + SL inside support |
| 900000799 | WIN | comparatively healthier entry; failure not primarily entry-generator defect |
| 900000800 | ACE | 15M LH/LL + entry inside resistance |
| 900000801 | IOTA | 15M context healthier but 5M LH/LL + weak rVol |
| 900000802 | JTO | bullish structure but decision/admission inside resistance |
| 900000803 | PHA | SWING + resistance + 15M LL + negative 5M MACD + negative RS + 5M SL |
| 900000804 | SKY | 5M LH/LL + SL inside support |
| 900000805 | ALICE | resistance + SL inside support |
| 900000806 | RLC | SWING + 5M LH/LL + cooling + weak volume + SL inside support |
| 900000807 | ATOM | structure comparatively healthy; still decision/admission inside resistance |
| 900000808 | MAGIC | mixed structure + taker weakness |
| 900000809 | WIN | execution guard rejected; useful negative-control behavior |
| 900000810 | C98 | resistance + mixed/bearish 5M + weak rVol + negative MACD |
| 900000811 | ATOM | decision initially stronger; conditions deteriorated materially before delayed admission |
| 900000812 | NOM | strongest positive control: 5M+15M HH/HL, not inside resistance, rVol >1, buyer >50%, RS positive |
| 900000813 | ZRO | 5M LH/LL + resistance + weak volume/taker |
| 900000814 | STG | bullish structure but resistance + seller-heavy flow |
| 900000815 | IMX | initial setup healthier; SL inside support and momentum later deteriorated |

The classifications above are diagnostic summaries. The JSON evidence remains authoritative for exact timestamps and numeric values.

## Required remediation

### 1. Split setup authority, execution authority, and invalidation authority

Required contract:

    SETUP AUTHORITY
    -> lane / strategy dependent HTF

    ENTRY STRUCTURE
    -> normally 15M

    EXECUTION PRECISION
    -> 5M when appropriate

    INVALIDATION AUTHORITY
    -> structural timeframe owned by lane + strategy + setup
    -> never implicitly equal to execution timeframe

### 2. Add a current execution-readiness gate

For LONG fresh entry, require one valid causal path, for example:

    15M setup intact
    -> 5M pullback holds
    -> 5M HL / reclaim / micro-high break
    -> momentum reload not deteriorating
    -> entry

or a valid FAST/shallow-acceptance path.

Do not require every confirmation simultaneously.

### 3. Make active resistance actionable

For LONG:

    inside active resistance
    -> WAIT
    unless breakout/reclaim acceptance is explicitly proven

Nearest-resistance distance can remain diagnostic; being inside an active resistance is the critical condition.

### 4. Prevent stops inside support geometry

Canonical invalidation must satisfy:

    LONG:
    SL < structural support bottom - required buffer

or use an explicitly selected deeper structural anchor.

It must not be placed inside the support zone that is supposed to absorb a normal retest.

### 5. Admission-time revalidation must be current

Any delayed admission must re-run current structure + S/R + momentum/flow and reject stale eligibility.

A material state transition such as:

    support -> broken -> role-reversal resistance

must invalidate a historical LONG eligibility state until a fresh reclaim occurs.

## Acceptance criteria

A repair is not complete until all of the following pass.

1. **RLC fixture**
   - At the original decision cut, result is WAIT / not fresh-entry-ready.
   - Canonical LONG SL is not inside the 15M mature support.
   - At the later admission cut, LONG is blocked because price is inside role-reversal resistance unless a fresh reclaim+hold sequence exists.

2. **Lane-aware invalidation**
   - SWING and MEDIUM signals do not automatically default to 5M invalidation.
   - Execution TF and invalidation TF are independently represented.

3. **Resistance gate**
   - LONG inside active resistance cannot become READY without explicit accepted-breakout/reclaim evidence.

4. **Momentum revalidation**
   - Fresh entry during 15M/5M deterioration remains WAIT until a valid reload/reacceleration event.
   - Existing runner logic remains separate.

5. **Positive control**
   - NOM BS#900000812 should remain eligible if the new rules still observe its healthy causal conditions.

6. **Negative control**
   - WIN BS#900000809 execution rejection behavior must not regress.

7. **Causal replay**
   - Re-run BS#900000793-815 under repaired policy.
   - Report READY/WAIT/INVALID delta by signal.
   - No future candles may influence a decision cut.

8. **Non-regression**
   - Paper/live safety flags unchanged.
   - No live-order side effect.
   - Telegram delivery must consume only current-qualified state.

## Priority

This should be treated as a **P0 correctness issue** because the affected path can produce a formally READY LONG while:

    execution structure is not ready
    and/or
    price is inside active resistance
    and/or
    the stop is inside the support zone

The requested fix should be developed and validated in shadow/replay first, then promoted only after the RLC/NOM/WIN fixtures and the 23-signal cohort pass the acceptance criteria.

## Reproducibility

Replay artifacts were generated from closed Binance candles cut at each recorded decision/admission timestamp and the current production structure/S/R algorithms. The tracked JSON files contain exact evidence used in this report.

No production service, live order, paper position, or Telegram state was mutated by this forensic replay.

## Implementation plan — 8 sessions x 20 minutes

**Total timebox:** 160 minutes (~2h40m)
**Execution policy:** one bounded change per session; replay/regression evidence required before moving to the next session.
**Excluded for this repair:** strategy_id/profile_id authority changes. They remain explicitly out of scope until the entry-quality defects below are closed.

### Session 1 — Authority-path trace and repair map

**Goal:** locate the exact production owner for every observed defect before changing behavior.

Trace:

    Unified Generation
    -> Final Entry Policy
    -> Final Qualification
    -> Canonical READY
    -> Signal Dev admission
    -> Telegram lifecycle

Required work:

- identify the exact file/function that owns entryability;
- identify the exact file/function that selects canonical invalidation;
- identify where production S/R evidence is consumed or discarded;
- identify where RSI/MACD/rVol/taker/RS are advisory vs authoritative;
- identify the current admission-time revalidation path;
- verify the already-merged stale READY/state-sync repair so this work does not duplicate or regress it;
- freeze RLC #806, NOM #812, and WIN #809 as mandatory regression fixtures.

**Exit criteria:**

- documented owner map with exact files/functions;
- no unresolved ambiguity about which layer should implement each P0 repair;
- baseline outputs for RLC/NOM/WIN captured before code changes.

### Session 2 — Lane-aware invalidation ownership

**Goal:** stop conflating execution timeframe with structural invalidation timeframe.

Current defect:

    FAST/MEDIUM/SWING
    -> canonical invalidation = 5M

Required architecture:

    setup authority
    != entry-structure authority
    != execution authority
    != invalidation authority

Expected direction:

    FAST
    -> 5M/15M structural invalidation as appropriate

    MEDIUM
    -> 15M/1H structural invalidation as appropriate

    SWING
    -> 1H/4H thesis invalidation as appropriate

5M can still refine execution without automatically becoming the thesis kill-switch.

Required work:

- make invalidation selection lane/setup aware;
- persist invalidation owner timeframe and provenance separately from execution timeframe;
- preserve deeper structural anchor fallback;
- reject any plan where the selected anchor is not causally confirmed.

**Exit criteria:**

- RLC/PHA SWING plans no longer inherit 5M invalidation automatically;
- FAST behavior does not regress;
- invalidation provenance is explicit in replay output.

### Session 3 — Support-safe stop geometry

**Goal:** prevent a LONG stop from being placed inside the support zone that is supposed to absorb the retest.

Required rule:

    LONG:
    canonical SL must be below structural support bottom
    with the system's existing structural/volatility buffer policy

    SHORT:
    canonical SL must be above structural resistance top
    with equivalent policy

Do not introduce an arbitrary fixed percentage if an existing ATR/structure buffer already exists.

Required work:

- compare proposed invalidation against active S/R geometry;
- if stop is inside support/resistance, select a valid deeper anchor or remain WAIT;
- prevent mathematical RR inflation caused by an unrealistically tiny stop;
- retain the causal support/resistance provenance used for the decision.

RLC fixture:

    support = 0.55489-0.56438
    old SL  = 0.5570
    -> old plan must fail geometry validation

**Exit criteria:**

- RLC canonical SL cannot remain at 0.5570 under the same decision cut;
- all cohort cases with stop-inside-support are either recomputed or withheld;
- NOM positive-control geometry remains valid if structurally sound.

### Session 4 — Active-resistance entry gate

**Goal:** stop LONG promotion while price is inside active resistance unless breakout/reclaim acceptance is causally proven.

Required LONG flow:

    resistance touched only
    -> WAIT

    wick through but close back below
    -> fake breakout / WAIT

    close above
    -> retest/reclaim required according to entry mode

    reclaim holds
    -> entry may become eligible

For FAST/shallow acceptance, preserve minimum-sufficient-confirmation semantics; do not force a deep retest.

Required work:

- promote inside_active_resistance from diagnostic evidence to actionable gate;
- allow explicit exceptions only when breakout/reclaim acceptance is proven;
- support role-reversal resistance after a broken support;
- preserve room calculation after the accepted breakout.

**Exit criteria:**

- RLC at the later admission cut is blocked while rebounding into role-reversal resistance;
- 15/23 decision-time resistance conflicts are reclassified deterministically;
- legitimate breakout-acceptance signals are not over-filtered.

### Session 5 — 15M/5M execution-readiness gate

**Goal:** distinguish "setup bullish" from "entry ready now."

Default authority:

    1H = setup authority
    15M = primary entry structure
    5M = execution precision

Required fresh-LONG logic must support adaptive modes:

    normal retest:
    15M setup intact
    -> pullback holds
    -> 15M/5M HL or reclaim
    -> entry

    fast shallow acceptance:
    breakout accepted
    -> shallow pullback holds
    -> 5M HL / EMA13 hold / micro-high reclaim
    -> entry

    reacceleration:
    reset completes
    -> micro structure turns
    -> reclaim / BOS
    -> entry

RLC decision fixture:

    15M bullish context
    -> 5M LL
    -> 5M LH
    -> no fresh HL/reclaim
    -> must remain WAIT

**Exit criteria:**

- RLC #806 becomes WAIT at its original decision cut;
- PHA and other SWING/MEDIUM cases with bearish LTF structure are re-evaluated correctly;
- NOM #812 remains a positive control if its 5M+15M HH/HL evidence is still valid.

### Session 6 — Momentum / flow fresh-entry timing guard

**Goal:** make deterioration actionable without requiring every indicator to be green.

Inputs:

- RSI14 per required timeframe;
- MACD line/signal/histogram/slope;
- EMA13/21/50 relationship;
- spot rVol;
- taker buy/sell flow;
- RS vs BTC;
- OI/futures positioning where causally available.

Required semantics:

    HTF bullish
    + 15M/5M cooling
    != bearish trend

but:

    fresh entry
    + 15M/5M deterioration
    + weak flow
    -> WAIT momentum reload

Reacceleration becomes valid when the minimum combination recovers:

    RSI recovery
    + MACD turn
    + price reclaim
    + buyer-flow persistence

RLC fixture:

    15M MACD negative/deteriorating
    + 5M MACD negative
    + rVol ~0.44x
    + taker ~49.7%
    -> no fresh LONG until reload

**Exit criteria:**

- RLC remains WAIT without turning the model into a universal "all indicators green" gate;
- healthy FAST acceptance remains possible;
- decision reasons expose which timing evidence blocked or enabled entry.

### Session 7 — Full causal cohort replay

**Goal:** measure the behavioral delta after the repairs.

Mandatory replay:

    BS#900000793
    ...
    BS#900000815

Report per signal:

- old decision;
- new decision;
- old/new invalidation owner;
- old/new S/R state;
- old/new execution-readiness state;
- old/new momentum/flow state;
- READY / WAIT / INVALID / EXECUTION_REJECTED delta;
- expected false-positive reduction;
- any newly introduced false-negative risk.

Mandatory controls:

    RLC #806
    -> must no longer become fresh-entry READY at the bad cut

    NOM #812
    -> should remain eligible if evidence remains healthy

    WIN #809
    -> execution rejection must remain intact

**Exit criteria:**

- 23/23 replay completes without future leakage;
- every changed decision has an attributable reason;
- no unexplained regression in positive/negative controls.

### Session 8 — Regression, safety closeout, and final fix PR

**Goal:** prove the repair is production-safe before promotion.

Regression scope:

- Canonical READY lifecycle;
- Telegram signal lifecycle;
- PAPER execution;
- execution geometry gate;
- current-state revalidation;
- historical READY handling;
- no future leakage;
- no live-order effect;
- no duplicate/replayed Telegram episode;
- no regression in existing FAST acceptance behavior.

Required artifacts:

- before/after cohort report;
- RLC/NOM/WIN fixture results;
- exact tests added;
- exact changed files/functions;
- production-risk assessment;
- rollback plan;
- deployment/cutover checklist.

**Exit criteria:**

- all targeted tests pass;
- causal replay passes;
- no production safety regression;
- final implementation PR is ready for review/deploy.

## Session order and dependency

    S1 trace exact authority
    -> S2 lane-aware invalidation
    -> S3 support-safe stop geometry
    -> S4 active-resistance gate
    -> S5 execution readiness
    -> S6 momentum/flow timing
    -> S7 full causal replay
    -> S8 regression + fix PR

Do not reorder S2-S6 ahead of S1. The repair must follow the actual production authority path, not duplicate logic in a non-authoritative research layer.

## Definition of done

The P0 is considered closed only when:

- RLC #806 is no longer READY at the bad decision/admission cuts;
- SWING/MEDIUM invalidation is no longer implicitly forced to 5M;
- canonical LONG stops cannot sit inside active support geometry;
- active resistance / role reversal can block LONG until accepted reclaim;
- fresh entry cannot promote through an unrecovered 15M/5M deterioration state;
- NOM #812 remains a healthy positive control where appropriate;
- WIN #809 execution rejection remains unchanged;
- BS#900000793-815 replay is reproducible and future-leak free;
- production Telegram/PAPER safety contracts remain intact.

**Estimated implementation timebox:** 8 sessions x 20 minutes = ~160 minutes, excluding any additional production soak/forward-validation period required after the code repair.


---

## Session S1 closeout — exact authority-path trace + fixture freeze

**Session status:** COMPLETE
**Scope:** S1 only — no production behavior mutation.

### Source-of-truth refresh

The repair branch was refreshed against current `main` before tracing authority.

    PR forensic head before refresh:
    e11cd8107b07f58cc7de90b3e7224e475fc41f6a

    current main observed:
    2e6124ca895cfecdd05fd8029d28528562cfd299

Runtime parity was checked against the frozen production snapshot under:

    /home/coin_screener_v4_0_0_rc1_1/app

The five authority-path files below are byte-identical between the refreshed
branch and the active runtime snapshot:

- `final_entry_policy_research_v1.py`
- `final_qualification_research_v1.py`
- `final_target_exit_plan_research_v1.py`
- `canonical_bs_plan_ready_v1.py`
- `canonical_signal_dev_paper_v1.py`

This establishes that the traced invalidation defect is present in the actual
runtime source and is not an artifact of a stale Git checkout.

### Exact invalidation authority path

The production path is now frozen as:

    Unified Generation / Phase 4
      ├─ generation_anchor_5m
      └─ thesis_anchor_15m
            ↓
    Phase 5 — final_entry_policy_research_v1.py
      candidate_invalidation
        scope     = GENERATION
        timeframe = 5m
        anchor    = generation_anchor_5m

      thesis_invalidation_reference
        scope     = THESIS
        timeframe = 15m
        anchor    = thesis_anchor_15m
            ↓
    Phase 6 — final_qualification_research_v1.py
      exact-generation Lane becomes available
      BUT candidate_invalidation is copied unchanged
            ↓
    Phase 7 — final_target_exit_plan_research_v1.py
      structural_invalidation =
        candidate_invalidation.anchor.price
            ↓
    Phase 8 — canonical_bs_plan_ready_v1.py
      target structural invalidation must equal
      qualification candidate invalidation
            ↓
    Signal Dev PAPER — canonical_signal_dev_paper_v1.py
      validates positive stop geometry / plan hash
      but does not reselect structural invalidation by Lane

Therefore the 23/23 `invalid_tf=5m` forensic result has a deterministic code
cause:

> **Lane is learned after Phase 5 freezes the 5M generation invalidation, but no
> downstream canonical stage reselects invalidation authority using that Lane.**

This is the primary implementation target for S2.

### Canonical/SOP consistency

The repair must preserve the separation:

    setup / thesis authority
    !=
    entry structure
    !=
    execution precision
    !=
    structural invalidation authority

The current P0 is specifically the final equality introduced by the existing
Phase-5-to-Phase-8 path: execution/generation precision is effectively promoted
into the canonical structural stop for every Lane.

### Regression fixtures frozen

Added:

`tests/test_spot_v4_entry_quality_forensic_fixtures_v1.py`

The test freezes:

- the exact contiguous 23-signal cohort BS#900000793–BS#900000815;
- the current 23/23 5M invalidation baseline;
- RLC BS#900000806 as the primary bad-entry fixture;
- WIN BS#900000809 as the execution-rejection negative control;
- NOM BS#900000812 as the positive entry-quality control.

These are evidence fixtures. They do not assert the future repaired decision yet;
S2–S7 will add repaired-decision expectations without rewriting this baseline.

### S1 exit criteria

- exact READY/admission/invalidation authority path traced: **PASS**
- latest main incorporated into repair worktree: **PASS**
- active runtime source parity for authority path: **PASS**
- RLC/NOM/WIN baseline fixtures frozen: **PASS**
- production mutation: **NONE**
- READY/PAPER/Telegram/BE/LIVE mutation: **NONE**

### Next session

**S2 — lane-aware invalidation.**

S2 must not merely map every non-FAST Lane to 15M. It must make the selected
canonical invalidation explicit, causal, and Lane/setup aware. Where the
required structural timeframe evidence is absent, the safe behavior is
fail-closed WAIT rather than inventing an anchor or silently falling back to 5M.

### S1 CI/governance bookkeeping

The PR body now carries the required non-canonical change manifest for this
research/test-only tranche. CHANGELOG synchronization is also included so
repository governance can validate the S1 fixture freeze without implying a
canonical behavior change.


## Session S2 closeout — lane-aware structural invalidation

**Session status:** IMPLEMENTED_IN_PR / NOT_DEPLOYED

S2 moves final structural invalidation selection to Phase 6, the first stage where exact-generation Canonical Lane and causal invalidation candidates coexist.

Implemented policy:

    FAST   -> 5M / 15M
    MEDIUM -> 15M / 1H
    SWING  -> 1H / 4H

Phase 5 now exports the existing 5M generation and 15M thesis anchors as explicit causal candidates rather than implying the 5M anchor is universally structural. Phase 6 selects only Lane-legal candidates with explicit causal verification. A SWING generation that only has current 5M/15M evidence now returns `WAIT_INVALIDATION_AUTHORITY`; it cannot inherit the 5M stop and cannot silently downgrade to 15M.

Phase 7 now derives RR/target risk geometry from `selected_structural_risk_pct`. Phase 8 preserves selected invalidation provenance separately from generation/execution candidates in the immutable plan.

Validation completed in this session:

- changed Phase5→Phase8 targeted set: 86 PASS / 3 deselected known unrelated stale expectations;
- Phase7 runner + default-ladder fixtures after contract update: 10/10 PASS;
- total S2-focused PASS count: 96;
- Python compile: PASS;
- git diff --check: PASS before documentation update;
- no runtime mutation or deploy.

Known unrelated baseline issues observed but not modified:

- three `test_spot_v4_final_target_exit_plan_v1.py` expectations still assume a single-target legacy plan while current main builds the default lane ladder;
- `test_spot_v4_canonical_bs_plan_ready_runner_v1.py::test_runner_writes_pending_state_without_ready_effect` lacks `consumer_state` in its SimpleNamespace fixture and fails before S2 semantics are exercised.

S2 exit criteria result:

- SWING no longer automatically inherits 5M invalidation: PASS in unit contract;
- FAST behavior remains 5M when valid: PASS;
- MEDIUM selects 15M thesis anchor when available: PASS;
- SWING selects causal 1H when supplied, otherwise WAIT: PASS;
- invalidation owner timeframe/provenance propagated to READY plan: PASS;
- full RLC/PHA historical causal replay: DEFERRED TO S7 by plan;
- runtime deployment: NOT PERFORMED.

Next bounded session: **S3 — support-safe stop geometry**.


## Session S3 closeout — support-safe stop geometry

**Session status:** IMPLEMENTED_IN_PR / NOT_DEPLOYED

S3 reuses the existing causal support_resistance.py engine and its ATR-derived invalidation buffer. No new fixed percentage was introduced.

Authority path added:

    Phase 3 closed 5M/15M candles
      -> causal S/R zones
      -> nearest support/resistance
      -> existing buffered structural invalidation
            ↓
    Phase 4 generation birth
      -> freeze support_resistance_at_birth
            ↓
    Phase 5
      -> propagate frozen geometry
            ↓
    Phase 6
      -> Lane-aware stop selection
      -> support-safe validation/reselection
      -> WAIT when no Lane-legal buffered replacement exists

RLC fixture semantics:

    support zone       = 0.55489–0.56438
    old stop           = 0.5570
    buffered 15M stop  = 0.54956

The old 0.5570 stop is now structurally unsafe. In a MEDIUM context the existing buffered 15M stop may be selected because 15M is Lane-legal. In SWING, a 15M replacement is not Lane-legal, so the generation remains WAIT rather than inheriting the shallow stop.

NOM-like geometry that is already beyond the buffered support boundary remains unchanged.

Validation completed:

- Phase3→Phase6 S3/core path: 64/64 PASS;
- Phase5→Phase8 downstream regression: 89 PASS / 3 known unrelated stale Target/Exit expectations deselected;
- Phase7 runner/default-ladder: 10/10 PASS;
- Python compile: PASS;
- runtime deployment: NOT PERFORMED.

Known scope boundary: the existing Unified Phase-3 swing-anchor producer is LONG-oriented. The S3 validator contains symmetric resistance-buffer handling when side-correct SHORT structural candidates are available, but this tranche does not invent a new SHORT swing-high producer.

Next bounded session: **S4 — active-resistance entry gate**.


## Session S4 closeout — active-resistance entry gate

**Session status:** IMPLEMENTED_IN_PR / NOT_DEPLOYED

S4 separates two S/R authorities that must not be conflated:

    generation-birth S/R
    -> frozen structural-stop safety (S3)

    current admission S/R
    -> active-resistance entry gate (S4)

Current admission S/R is recomputed from the same causal closed-candle Phase-3 cut and propagated separately through Phase 4/5. It cannot retroactively widen the frozen generation stop.

Gate semantics:

    inside active resistance
    -> WAIT_ACTIVE_RESISTANCE

    latest-bar touch / wick rejection and close back below
    -> WAIT_RESISTANCE_REJECTION_RECLAIM

    broken resistance -> role-reversal support
    + accepted retest/maturity
    -> BREAKOUT_RETEST_ACCEPTED

    broken resistance -> role-reversal support
    + at least one completed bar shallow-holds above the reversed level
    -> SHALLOW_BREAKOUT_HOLD_ACCEPTED

    noncausal current S/R
    -> WAIT

This preserves the SOP rule that wick-through is not BOS and that breakout acceptance must be close/hold based, while avoiding an arbitrary deep-retest requirement for FAST continuation.

RLC #806 raw causal replay was executed directly through the S4 classifier:

    decision cut  = 0.5629
    resistance    = 5M PIVOT
    room          = 5.3626%
    gate          = PASS

    later admission = 0.5573
    resistance      = 5M ROLE_REVERSAL from broken support
    room            = 0.0%
    gate            = WAIT_INSIDE_ACTIVE_RESISTANCE

Therefore the later RLC rebound can no longer promote while trapped in the role-reversal resistance.

The frozen BS#900000793–815 cohort contains exactly 15 decision-time `inside_active_resistance=true` conflicts. Under S4 these are deterministic WAIT candidates unless replay supplies causal accepted-breakout/reclaim evidence for the same cut. Full 23-signal policy replay remains part of the later aggregate replay session; S4 does not fabricate missing acceptance evidence from the summary dataset.

Validation completed:

- S4 core + frozen forensic + raw RLC causal replay tests: 77/77 PASS;
- downstream Phase7/8 regression: 41 PASS / 3 known unrelated stale Target/Exit expectations deselected;
- Python compile: PASS;
- Git diff check: PASS before final documentation sync;
- runtime deployment: NOT PERFORMED.

Next bounded session: **S5 — 15M/5M execution-readiness gate**.


## Session S5 closeout — adaptive 15M/5M execution readiness

**Session status:** IMPLEMENTED_IN_PR / NOT_DEPLOYED

S5 addresses the difference between a setup that remains structurally alive and an entry that is actually ready now.

Authority remains:

    1H = setup authority
    15M = primary entry structure
    5M = execution precision

S5 does not take over 1H setup ownership. It only prevents lower-timeframe deterioration from being ignored after an upstream setup has survived.

Structure-only policy:

    15M LL
    -> WAIT_15M_STRUCTURE_RESET

    15M intact + 5M LH/LL
    -> WAIT_5M_BEARISH_STRUCTURE

    15M HL + 5M HH/HL
    -> EXECUTION_READY_NORMAL_RETEST

    causal breakout/reclaim accepted
    + 15M EMA13 hold >=4 closed candles
    + 5M above EMA13
    + 5M HL or micro-high reclaim
    -> EXECUTION_READY_SHALLOW_ACCEPTANCE

    15M not LL
    + bullish 5M structure event
    + 5M HL
    + 5M EMA13 reclaim
    -> EXECUTION_READY_REACCELERATION

    otherwise
    -> WAIT_5M_RECLAIM_OR_HL / WAIT_15M_RECLAIM

No rVol, taker flow, relative strength, OI, funding, RSI, or MACD is consumed by this S5 gate. Those inputs remain explicitly deferred to S6.

RLC #806 raw causal replay at the original decision cut:

    15M = HH / HL
    5M  = LH / LL
    5M close < EMA13
    result = WAIT_5M_BEARISH_STRUCTURE

This is the intended P0 behavior: bullish 15M setup context no longer implies that 5M execution is ready.

PHA #803 frozen decision structure contains 15M latest low = LL, therefore structure-only S5 result is `WAIT_15M_STRUCTURE_RESET`.

NOM #812 remains the positive control:

    15M = HH / HL
    5M  = HH / HL
    result = EXECUTION_READY_NORMAL_RETEST

Frozen 23-signal structure-only reclassification is deterministic:

    WAIT_15M_STRUCTURE_RESET       = 7
    WAIT_5M_BEARISH_STRUCTURE      = 5
    WAIT_5M_RECLAIM_OR_HL          = 4
    EXECUTION_READY_NORMAL_RETEST  = 7

The four WAIT_5M_RECLAIM_OR_HL cases may later be upgraded only if full causal replay proves shallow-acceptance or re-acceleration evidence at the same decision cut; the summary dataset alone is not allowed to fabricate that evidence.

Canonical READY now stores accepted execution mode plus resistance/readiness gates in the immutable plan for auditability.

Validation completed:

- S5 core + forensic + raw RLC replay: 85/85 PASS;
- Phase7/8 downstream regression: 41 PASS / 3 known unrelated stale Target/Exit expectations deselected;
- Phase7 runner/default-ladder: 10/10 PASS;
- Python compile: PASS;
- runtime deployment: NOT PERFORMED.

Next bounded session: **S6 — momentum / flow fresh-entry timing guard**.


## Session S6 closeout — momentum / flow fresh-entry timing guard

**Session status:** IMPLEMENTED_IN_PR / NOT_DEPLOYED

S6 adds the missing timing distinction between structurally ready and momentum/flow ready. The guard consumes only same-cut closed-candle evidence.

Evidence families:

    MOMENTUM
    - RSI14 5M / 15M + slope
    - MACD(12,26,9) 5M / 15M
    - histogram + histogram slope
    - price vs EMA13

    IMMEDIATE SPOT FLOW
    - 1H quote-volume rVol versus prior 3H
    - 1H taker-buy ratio from Binance Spot kline taker-buy quote
    - last-3 closed-bar taker persistence

    RELATIVE STRENGTH
    - current coin-minus-BTC 1H
    - RS slope 15M
    - RS slope 1H

RS slope is computed in Phase 2 from already-fetched current/previous coin/BTC returns; S6 adds no per-symbol Binance request.

Hard-WAIT behavior is deliberately bounded:

    15M MACD hist < 0
    + 15M hist slope < 0
    + 5M MACD hist < 0
    -> WAIT_COOLING

or:

    momentum warning
    + rVol < 1.0 and taker-buy ratio < 0.5
    + RS slope deterioration
    -> WAIT_FLOW_RS_DETERIORATION

One MACD cross, one low rVol reading, one weak taker bar, one negative RS field, OI reservoir, or funding alone cannot block entry.

Reload behavior avoids confirmation stacking:

    5M MACD hist > 0
    + 5M RSI slope > 0
    + 15M histogram slope > 0
    + immediate flow not weak
    -> RELOAD_READY

Healthy 15M+5M MACD remains `MOMENTUM_FLOW_HEALTHY`. Mixed evidence that does not satisfy a hard-WAIT combination remains `MIXED_CONFIRMATION_CAUTION`, so earlier S4/S5 structure/location authority is not overridden by excessive confirmation.

OI/funding are intentionally not hard gates in S6. The SOP distinguishes OI reservoir from fresh decision impulse; the current canonical path does not yet carry same-cut OI impulse with sufficient provenance, so S6 does not promote historical futures reservoir into immediate entry authority.

Frozen BS#900000793–815 summary-only reclassification:

    MOMENTUM_FLOW_HEALTHY        = 14
    MIXED_CONFIRMATION_CAUTION   = 7
    WAIT_COOLING                 = 2

The two summary-level hard blocks are:

    BS#900000806 RLCUSDT
    BS#900000810 C98USDT

RLC #806 has negative/deteriorating 15M histogram, negative 5M histogram, below-baseline rVol, and sub-0.5 spot taker-buy ratio at the decision cut. It therefore becomes `WAIT_COOLING` even before the later S4 role-reversal-resistance block.

ATOM #807 is an anti-overfilter control: despite mixed LTF momentum, rVol is strong and taker ratio is slightly buyer-dominant; it remains `MIXED_CONFIRMATION_CAUTION` rather than being hard-blocked. NOM #812 remains `MOMENTUM_FLOW_HEALTHY`.

Validation completed:

- Phase2→Phase8 S6/core/forensic: 132/132 PASS;
- non-overlapping downstream Target/Exit runner/default-ladder regression: 25/25 PASS / 3 known unrelated stale Target/Exit expectations deselected;
- Python compile: PASS;
- runtime deployment: NOT PERFORMED.

Next bounded session: **S7 — full 23-signal old-vs-new causal replay**.


## Session S7 closeout — full 23-signal old-vs-new causal replay

**Session status:** COMPLETE / RESEARCH ONLY / NOT DEPLOYED

S7 replays BS#900000793–815 against the exact S2–S6 policy head. The replay uses public Binance historical closed klines at each original decision/admission timestamp plus the frozen signal identity/provenance from the original forensic cohort.

Decision construction is outcome-blind:

    frozen signal identity + lane + entry reference
    + Binance closed candles at original cut
    -> current Phase-2 RS / RS slope
    -> current Phase-3 S/R + invalidation anchors + S5/S6 evidence
    -> exact S2/S3/S4/S5/S6 helpers
    -> new policy state

Only after the new policy state is complete are historical terminal state, MFE/MAE, and TP-hit data attached for assessment. They are never decision inputs.

Replay integrity:

    signals                       = 23 / 23
    future leakage                = 0
    FUTURE_LEAK_FREE              = true
    source market/feature parity  = PASS

Source parity requires exact historical 5M close and 1H RS parity, plus matching MACD direction. Absolute MACD values are allowed tiny numeric drift because the new S6 implementation intentionally uses a bounded 120-bar EMA warm-up while the original forensic extractor used longer history.

### Old vs new admission state

    OLD READY                     = 23

    NEW READY                     = 5
    NEW WAIT                      = 18

    WAIT_ACTIVE_RESISTANCE        = 5
    WAIT_EXECUTION_READINESS      = 9
    WAIT_INVALIDATION_AUTHORITY   = 2
    WAIT_SUPPORT_SAFE_INVALIDATION= 2

Signals still READY at the admission cut:

    BS#900000793 SEIUSDT   FAST
    BS#900000794 AXSUSDT   MEDIUM
    BS#900000807 ATOMUSDT  MEDIUM
    BS#900000813 ZROUSDT   MEDIUM
    BS#900000814 STGUSDT   MEDIUM

The detailed 23-row before/after table is tracked in:

- `research/spot_v4_signal_entry_quality_forensic_v1/S7_old_vs_new_causal_replay_v1.md`
- `research/spot_v4_signal_entry_quality_forensic_v1/S7_old_vs_new_causal_replay_v1.csv`
- `research/spot_v4_signal_entry_quality_forensic_v1/S7_old_vs_new_causal_replay_v1.json`

### Invalidation ownership delta

Old cohort:

    23 / 23 canonical invalidation owner = 5M

New replay:

- FAST may retain 5M where legal or select 15M fallback;
- MEDIUM selects 15M where causal/structurally legal;
- SWING RLC #806 and PHA #803 fail closed because the current generation evidence path does not supply a causal 1H/4H invalidation candidate;
- PORTAL #798 and ALICE #805 fail closed because their selected structural stop is not support-safe under the Lane-legal frozen geometry.

This proves the original universal 5M invalidation defect is removed in the S2–S3 policy head.

### Expected false-positive reduction

Of 20 historical `INVALID` cohort members, 16 are blocked before admission and had no TP hit. S7 records these as `likely_false_positive_prevented=true`.

This is a retrospective forensic estimate only. It is **not** a forward win-rate claim and must not be used as production promotion evidence without S8 regression plus forward validation.

### Mandatory controls

**RLC #806 — PASS**

    old = READY / SWING / 5M invalidation
    new decision = WAIT_INVALIDATION_AUTHORITY
    new admission = WAIT_INVALIDATION_AUTHORITY

SWING has no causal 1H/4H invalidation candidate on the existing generation evidence path, therefore the bad 5M stop cannot inherit structural ownership. S4/S5/S6 no longer need to rescue this specific case, although their replay evidence remains available.

**NOM #812 — PASS WITH BOUNDED REVALIDATION REVIEW**

At original decision cut:

    S2/S3 invalidation = PASS
    S4 resistance      = PASS
    S5 execution       = EXECUTION_READY_NORMAL_RETEST
    S6 momentum/flow   = MOMENTUM_FLOW_HEALTHY
    result             = READY

At the later admission cut (~41 minutes later), 15M had touched resistance and closed back below it. Current S4 correctly produces:

    WAIT_RESISTANCE_REJECTION_RECLAIM

Historical post-admission MFE was only ~1.89% with no TP1. Therefore this is retained as a bounded false-negative review item, not a proven positive-control regression. The initial healthy decision remains eligible as required.

**WIN #809 — PASS / EXECUTION VALIDATOR UNCHANGED**

Historical terminal state remains `EXECUTION_REJECTED`. The new policy preempts the candidate earlier on active resistance. No execution-validator source was modified by S7; S8 must retain the execution-rejection regression test.

**ATOM #807 — PASS ANTI-OVERFILTER CONTROL**

    decision = READY
    admission = READY
    historical state = OPEN

ATOM #807 survives all S2–S6 gates, proving the repaired policy is not a universal all-indicators-green filter.

### Reproducibility artifacts

S7 adds:

- 23 compact per-signal forensic replay source files;
- reproducible `run_s7_causal_policy_replay_v1.py`;
- JSON / CSV / Markdown old-vs-new result artifacts;
- SHA256 manifest for the research evidence;
- focused frozen regression test `test_spot_v4_entry_quality_s7_replay_v1.py`.

### S7 exit criteria

- 23/23 replay: PASS;
- future leakage: PASS / zero detected;
- every changed admission decision has an attributable S2–S6 blocker: PASS;
- RLC #806 bad admission prevented: PASS;
- NOM #812 healthy original decision preserved: PASS;
- WIN #809 execution validator semantics preserved: PASS;
- anti-overfilter control ATOM #807 remains READY: PASS;
- unexplained positive-control regression: NONE;
- runtime deployment: NOT PERFORMED.

Next bounded session: **S8 — full regression, production-risk assessment, rollback/cutover checklist, and final PR readiness decision**.


## Session S8 closeout — differential regression and production readiness

**Session status:** COMPLETE / PR REVIEW READY / RUNTIME CUTOVER BLOCKED

S8 does not add another trading rule. It validates the complete S2–S7 repair against current main and the downstream canonical consumers.

Assessment identity:

    PR head       = d6078f5b973de6ad2938e0a74d40d7ba9d9272bb
    current main  = 2e6124ca895cfecdd05fd8029d28528562cfd299
    runtime SHA   = 851e6ed825f59e2dd470e81956a220a84fe9269d

### Differential regression

A broad first pass produced 290 pytest passes plus 13 failures and 28 fixture errors. Investigation showed:

- the 28 fixture errors came from invoking two repository self-runner test files through pytest instead of their supported direct runner;
- the 13 concrete pytest failures reproduce identically on exact current main and therefore are pre-existing baseline debt rather than PR #865 regressions.

Corrected final S8 gate:

    clean pytest                         = 324 PASS
    exact-main baseline failures         = 13 explicit deselect
    PR-unique regression failures        = 0
    Signal Dev supported self-runner     = 24 / 24 PASS
    Phase9C consumer self-runner         = 4 / 4 PASS
    effective clean assertions           = 352 PASS

The baseline failures cover pre-existing Target/Exit expectation drift, a READY-runner fixture missing newer arguments, Phase9D fixture/dependency/cache-version debt, and two PAPER lifecycle fixtures missing currently-required close geometry. S8 intentionally does not mix unrelated baseline repair into this P0.

### Safety review

Only eight production source modules differ from current main. No systemd unit or deployment script changes in this P0.

All eight changed source modules import successfully under the current runtime Python environment.

Static source-diff scan found no added order/network/Telegram action code path. Existing module safety flags remain non-live; BE/live-order execution code is unchanged.

S7 evidence remains:

    causal replay       = 23 / 23 PASS
    future leakage      = 0
    feature parity      = PASS
    new admission READY = 5
    new admission WAIT  = 18

### Production-risk decision

The implementation is ready for human review and merge, but S8 does **not** authorize runtime activation.

Canonical contract requires runtime-affecting promotion to proceed from a reviewed exact SHA and, after merge, to produce runtime parity and a deployment receipt. Existing Spot V4 cutover policy additionally requires backup, staging/runtime probe, integrity verification, Telegram/READY regression and a fail-safe rollback path.

Therefore:

    PR_REVIEW_MERGE = READY
    RUNTIME_CUTOVER = BLOCKED

Current blockers are procedural/evidence gates, not unresolved S2–S7 code defects:

1. PR is not yet merged to a reviewed exact SHA;
2. natural forward validation has not completed;
3. exact-SHA runtime staging/parity has not been performed;
4. deployment receipt does not exist because no cutover has occurred.

Software PASS and retrospective causal replay are not evidence of forward profitability.

### Rollback / cutover plan

Current runtime provenance remains the rollback baseline:

    851e6ed825f59e2dd470e81956a220a84fe9269d

After review/merge and successful forward validation, controlled PAPER cutover must:

- freeze the merged exact SHA;
- create a clean Git worktree from that SHA;
- rerun the S8 gate;
- verify S7 evidence/checksums;
- retain runtime backup;
- stage exact Git source only;
- run runtime-Python imports and integrity verifier;
- prove `BLOCK_LIVE_ORDER=true` / live execution hard-blocked;
- verify exact source hash parity and runtime `SOURCE_GIT_SHA`;
- allow the first natural scheduler cycle;
- confirm no retroactive READY, duplicate Telegram episode, or duplicate PAPER owner;
- record deployment receipt and rollback target.

Any parity, causal-boundary, READY-history, Telegram-duplication, owner, verifier, or live-order-block failure requires abort and rollback before further diagnosis.

Detailed S8 evidence is stored in:

- `research/spot_v4_signal_entry_quality_forensic_v1/S8_regression_and_production_readiness_v1.json`
- `docs/SPOT_V4_ENTRY_QUALITY_P0_S8_PRODUCTION_READINESS_20261006.md`

**S8 final:** implementation work is complete; next activity is review/merge, controlled forward validation, then exact-SHA PAPER cutover only if all remaining gates pass.
