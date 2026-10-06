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
