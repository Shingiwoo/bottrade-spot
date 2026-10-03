# Spot V4 — MTF Parent-Structure + Trendline + SnR + HH/HL Research Plan V1

Status: **DESIGN FROZEN / RESEARCH-ONLY / NOT CANONICAL**
Date: **2026-10-01**
Repository baseline reviewed: **main @ addd2f58c3bbfe2e184eb88ab71a0ab19b94b85c**

## 1. Purpose

This document freezes the complete context for the next Spot V4 structure/entry research so a later implementation session does not lose the decisions, corrections, screenshots, indicator behavior, current BS behavior, or authority boundaries discussed with the user.

The research question is:

> Can Spot V4 recognize a developing higher-timeframe HH/HL/LH/LL earlier by inspecting the structure inside that swing on lower timeframes, then improve entry timing by combining that parent-child structure with dynamic trendline geometry and support/resistance location, without weakening the existing causal/safety gates?

This is **not** a request to replace current BS structure immediately.

The required sequence is:

```text
freeze reference behavior
-> implement read-only causal comparator
-> replay A/B on the same opportunities/cutoffs
-> measure entry timing + outcome quality
-> decide whether any component deserves promotion
-> only then change canonical authority in a separate PR
```

No result is assumed in advance.

---

## 2. Decisions frozen from the discussion

### 2.1 Correction: the user's TradingView HH/HL reference is 5/5, not 3/3

The user-provided TradingView indicator is **HH & LL Scalper (Pine v6)**.

Its default inputs are:

```text
Left Bars  = 5
Right Bars = 5
```

The user explicitly confirmed that **5/5 is the default actually used in TradingView**.

A temporary 3/3 setting shown during discussion was only an experiment and must **not** be treated as the canonical user reference.

Reference name in this research:

```text
TV_HHLL_REFERENCE_5X5
```

### 2.2 MTF does NOT mean timeframe voting

The user explicitly rejected the interpretation:

```text
1H bullish
15M bullish
5M bullish
=> majority bullish
```

The required interpretation is **nested parent-child structure inference**.

Example:

```text
Question:
"Is the low currently visible on 1H really developing into a 1H HL?"

Do not wait for the 1H 5/5 label.

Instead:
1H candidate swing
  -> inspect 15M structure inside that 1H swing
  -> inspect 5M structure inside the 15M transition
  -> infer whether the 1H HL is DEVELOPING / EARLY_VALIDATED / INVALIDATED
  -> later 1H 5/5 becomes FINAL CONFIRMATION
```

This is the central design requirement.

### 2.3 1H 5/5 confirmation is final confirmation, not the first usable information

With Right Bars = 5, a 1H pivot requires five later 1H candles before the pivot is formally confirmed.

That implies roughly five hours of confirmation latency.

The objective is **not** to predict the future pivot with hindsight.

The objective is to produce a causal earlier state from lower-timeframe evidence:

```text
1H_HL_CANDIDATE
-> 1H_HL_LTF_REVERSAL
-> 1H_HL_LTF_STRUCTURE
-> 1H_HL_EARLY_VALIDATED
-> 1H_HL_CONFIRMED_5X5
```

Every state must remain invalidatable until final confirmation.

### 2.4 Existing causal SMC must not be removed to force parity with TradingView

Current BS causal SMC is valuable because it is faster and already records pivot confirmation provenance.

The intended comparison is not:

```text
old SMC OUT
TradingView indicator IN
```

It is:

```text
existing causal SMC
+
new structural 5/5 reference
+
parent-child MTF inference
+
trendline geometry
+
SnR comparison/confluence
```

Promotion, if any, must follow evidence.

---

## 3. Source/reference material

### 3.1 User-provided HH/HL indicator

Reference: **HH & LL Scalper (v6) + Toggles**, user-provided Pine source.

Behavior relevant to parity:

1. Pivot high/low uses:
   - `ta.pivothigh(high, lb, rb)`
   - `ta.pivotlow(low, lb, rb)`
2. Default:
   - `lb = 5`
   - `rb = 5`
3. It filters inconsistent same-direction pivot candidates before classification.
4. It builds a ZigZag-like alternating sequence.
5. It looks backward for four previous structural points and evaluates current point `a` against `b/c/d/e`.
6. HH/HL/LH/LL classification is therefore more than a simple "current high > previous high" comparison.
7. Labels are plotted with `offset=-rb`.

Important causal interpretation:

```text
pivot_time != pivot_confirmed_at
```

The historical chart visually places the HH/HL label back on the pivot candle, but BS/replay may only use it after the required right-side candles have closed.

The indicator also maintains a structural support/resistance line from classified HL/LH and trend transitions. This logic is a reference feature only; it must not silently replace the current BS S/R engine.

### 3.2 User-provided Smarter SnR reference

Reference: user-provided **Smarter SnR (v6 fix)** source and TradingView screenshots.

The settings used in the screenshots/discussion are:

```text
SnR Type       = Swing HiLo
Swing Period   = 20

Trendline Period = 20
Trendline Source = Close Body
Trendline Style  = Dashed
Trendline Length = 1
```

Reference behavior captured from the supplied source:

- horizontal Swing HiLo uses confirmed pivot highs/lows;
- S1/S2/S3 and R1/R2/R3 are derived from recent fixed structural swing points;
- upper trendline is created from descending pivot-high geometry;
- lower trendline is created from ascending pivot-low geometry;
- trendline value is projected forward by slope;
- upper break is a cross from below to above the projected upper line;
- lower break is a cross from above to below the projected lower line;
- break labels are emitted only on a confirmed bar;
- after upper/lower lines cross, the label family must remain tied to its anchors; do not assume "Upper" is permanently above "Lower" or that the historical role can be inferred from the label name alone.

Reference names in this research:

```text
TV_SNR_SWING_HILO20_REFERENCE
TV_TRENDLINE20_CLOSE_BODY_REFERENCE
```

### 3.3 User screenshots / qualitative fixtures

The discussion supplied visual examples for:

- **OPNUSDT**: 1H, 30M, 15M, 5M, 1M;
- **DIAUSDT**: 15M;
- **NOMUSDT**: 5M and 15M;
- **SCRUSDT**: 1H with annotated trendline hold/breakdown interpretation;
- **ENSOUSDT**: 15M with annotated upper/lower trendline cross/compression and resistance interaction.

These screenshots are **qualitative fixtures**, not outcome labels.

They must be used to define expected geometry and to choose replay windows. Raw closed Binance Spot candles remain the replay evidence.

### 3.4 SOP analysis reference

External Library reference: **SOP-ANALISIS-CRYPTO-v2.1.md** (canonical/latest, 2026-09-30).

Relevant technical contract:

```text
D1 -> 12H -> 8H -> 6H -> 4H -> 1H -> 15M -> 5M
```

The SOP requires technical/SMC packet evidence including OHLCV, EMA13/21/50, RSI14, ATR, recent swing highs/lows, HH/HL/LH/LL inputs, and BOS/CHoCH inputs, with raw/recent bars available when structure needs re-verification.

This research narrows the entry-structure chain to the existing practical Spot execution hierarchy while preserving the wider SOP context.

### 3.5 Binance Spot documentation check

Before freezing this plan, the current official Binance Spot API documentation was checked.

Current official Spot REST contract still provides:

```text
GET /api/v3/klines
```

with intervals including:

```text
1m, 3m, 5m, 15m, 30m, 1h, 2h, 4h, 6h, 8h, 12h, 1d, ...
```

Klines are identified by open time, response order is chronological, timestamps are millisecond-based by default, and public market-data-only endpoints are available.

For this research, **closed-candle causality is an internal BS/replay invariant**. A still-open candle must never be treated as final structural evidence.

Official reference repository checked:

```text
binance/binance-spot-api-docs
```

The official API changelog was last updated 2026-09-18 at the time of this design review.

---

## 4. Current BS baseline that must be preserved during comparison

Repository `main` currently exposes the following relevant configuration.

### 4.1 Legacy/general HHLL

```text
HHLL_LOOKBACK    = 5
HHLL_SWING_COUNT = 3
```

### 4.2 Causal SMC pivots

```text
SMC_INTERNAL_PIVOT_LEFT  = 2
SMC_INTERNAL_PIVOT_RIGHT = 2

SMC_SETUP_PIVOT_LEFT     = 3
SMC_SETUP_PIVOT_RIGHT    = 2
```

The SMC module is explicitly point-in-time and records both the pivot index and the later confirmation index/time.

### 4.3 Current S/R

```text
SNR_TIMEFRAMES = 5m, 15m, 1h, 4h

pivot settings:
5m  = 2/2
15m = 3/2
1h  = 3/3
4h  = 3/3

Donchian:
5m  = 10
15m = 10
1h  = 12
4h  = 12

ATR period               = 50
zone depth               = 0.35 ATR
break buffer             = 0.10 ATR
invalidation buffer      = 0.25 ATR
minimum actionable score = 5
role reversal            = enabled
mature support           = required
```

Timeframe weights:

```text
5m  = 8
15m = 14
1h  = 22
4h  = 30
```

Canonical room semantics must remain:

```text
finite resistance distance = observational context
inside active resistance   = hard structural block
TP1 minimum                = separate target policy
```

Do not reintroduce the retired mistake "nearest resistance must be >= 4%".

### 4.4 Current S/R engine behavior

The current BS S/R engine is an independent deterministic point-in-time implementation using:

- confirmed pivots;
- bounded Donchian seeds;
- ATR-normalized zones;
- touch/sweep evidence;
- quote-volume/duration strength;
- breakout buffer;
- role reversal;
- overlap merging;
- age/retest decay;
- multi-timeframe weighting;
- nearest mature support/resistance;
- structural invalidation.

This engine is **not** equivalent to the TradingView Smarter SnR line output.

That difference is expected and must be measured, not hidden.

### 4.5 Current missing capability

Current BS has no explicit dynamic diagonal trendline engine equivalent to the user's Smarter SnR trendline behavior.

BS can currently infer trend quality indirectly through pivots, HH/HL, BOS/CHoCH, EMA acceptance and S/R, but cannot explicitly emit:

```text
upper_trendline_price
lower_trendline_price
upper/lower slope
price-to-line distance
trendline break
trendline reclaim/retest
line crossing/compression
```

This is a real capability gap to research.

---

## 5. Existing MTF work vs the new requested MTF meaning

The repository already contains MTF research such as:

```text
SPOT_V4_MTF_LIFECYCLE_V2
SPOT_V4_MTF_ENTRY_REQUALIFICATION_BRIDGE_V1
```

Existing MTF Lifecycle V2 uses:

```text
15M primary
30M derived secondary
W1/W2/W3-style research progression
```

and remains non-READY authority.

The new requested design is **not the same thing**.

New concept:

```text
PARENT STRUCTURE INFERENCE

1H candidate swing
  -> inspect 15M child structure
      -> inspect 5M micro structure
```

30M is useful supporting/bridge evidence, but it is not a majority-vote owner.

The new model may reuse existing MTF provenance/infrastructure later, but must not silently change or reinterpret historical MTF Lifecycle V2 evidence.

---

## 6. Required timeframe roles

Default research hierarchy:

```text
4H  = macro structural context
1H  = primary parent structure
30M = optional bridge/supporting evidence
15M = child/setup structure
5M  = micro/execution structure
1M  = optional precision only; never parent-direction authority
```

The essential chain for first implementation is:

```text
1H -> 15M -> 5M
```

A later extension may evaluate:

```text
4H -> 1H -> 15M
15M -> 5M -> 1M
```

but 1M must remain optional because the supplied OPN example demonstrates how quickly 1M becomes micro-noise.

---

### 6.1 Higher-timeframe decomposition is recursive, including D1

The parent-child concept is **not limited to 1H -> 15M -> 5M**.

For higher-timeframe structure, the user explicitly wants the parent swing decomposed through progressively smaller structural layers. In particular, a D1 candidate should not jump directly from D1 to very small execution timeframes.

Preferred hierarchy:

```text
D1
-> 12H
-> 4H
-> 1H
-> 15M
-> 5M
```

The key interpretation is nested, not voting.

Example for a developing D1 HL:

```text
D1:
current low remains above prior structural D1 low
=> D1_HL_CANDIDATE

inspect 12H:
is the D1 pullback still making bearish continuation,
or is 12H beginning to stop/reverse?

inspect 4H:
does 4H show the internal transition
LL/LH -> bullish CHoCH -> HH -> HL -> BOS/reclaim?

inspect 1H:
does the 4H transition contain healthy HH/HL continuation,
accepted reclaim, and no immediate structural failure?

only then use 15M/5M for execution refinement when relevant.
```

Therefore a D1 swing can progress through states such as:

```text
D1_HL_CANDIDATE
-> D1_HL_12H_REVERSAL
-> D1_HL_4H_STRUCTURE
-> D1_HL_1H_CONFIRMATION
-> D1_HL_EARLY_VALIDATED
-> D1_HL_CONFIRMED_5X5
```

The exact state names may be normalized in code, but the hierarchy and causality must be preserved.

For a 4H parent, the corresponding decomposition is:

```text
4H
-> 1H
-> 15M
-> 5M optional execution refinement
```

For a 1H parent:

```text
1H
-> 15M
-> 5M
```

For a 15M parent:

```text
15M
-> 5M
-> 1M optional precision only
```

This establishes a **recursive structural model**:

```text
smaller-TF structure
builds
larger-TF swing structure
```

but the implementation must avoid requiring every lower timeframe for every decision. The nearest structural child layers carry the main inference; deeper timeframes are execution/refinement evidence.

The D1 path should use **12H as the first bridge**, then 4H, before moving to 1H and smaller timeframes. This is consistent with the wider SOP technical hierarchy and avoids treating a very small-timeframe fluctuation as direct evidence for a daily swing.

8H and 6H remain available from the wider SOP technical packet as optional intermediate evidence when needed, but they are not mandatory owners in the first parent-structure implementation unless replay evidence shows that one materially improves D1/4H inference.

---

### 6.2 Structural timeframe floor: 5M

The user explicitly decided that the parent-child structural hierarchy should **stop at 5M** for decision-bearing structure.

Rationale:

- 5M already provides meaningful execution structure;
- 5M HH/HL/LH/LL plus causal CHoCH/BOS is sufficient for micro-structure;
- dynamic trendline geometry provides continuous trajectory information between discrete 5M pivots;
- horizontal SnR provides location/obstacle context;
- EMA/volume/acceptance remain available for execution confirmation;
- forcing an additional 1M structural layer is expected to add noise, state-flipping, false reversal/invalidation and unnecessary complexity.

Therefore:

```text
MIN_STRUCTURAL_TF = 5M
```

and the preferred recursive hierarchy becomes:

```text
D1
-> 12H
-> 4H
-> 1H
-> 15M
-> 5M
```

with **no mandatory structural child below 5M**.

Examples:

```text
D1 parent:
D1 -> 12H -> 4H -> 1H -> 15M -> 5M execution refinement

4H parent:
4H -> 1H -> 15M -> 5M execution refinement

1H parent:
1H -> 15M -> 5M

15M parent:
15M -> 5M
```

The previous optional concept:

```text
15M -> 5M -> 1M
```

is superseded for structural decision authority.

1M may still exist only as non-authoritative telemetry/debug if operationally useful, for example:

```text
fill timing
spread/micro-liquidity observation
very-short-term slippage
post-entry execution diagnostics
```

but:

```text
1M_STRUCTURE_AUTHORITY      = NO
1M_PARENT_VALIDATION        = NO
1M_READY_GATE               = NO
1M_TREND_REVERSAL_AUTHORITY = NO
```

The reason trendline matters here is that a 5M structural state does not need a new 1M pivot every time price moves between two confirmed 5M pivots.

For example:

```text
last confirmed 5M HL
        /
       /  projected lower trendline
      /
 current price
```

The engine can still observe:

```text
price above/below projected lower trendline
trendline slope
distance to trendline
trendline hold
trendline break
failed reclaim
compression
```

without manufacturing a lower structural timeframe.

This is the intended balance:

```text
5M HH/HL/LH/LL
+ 5M CHoCH/BOS
+ dynamic trendline
+ horizontal SnR
+ EMA/volume/acceptance
= lowest decision-bearing execution structure
```

The research replay must therefore compare the new method **without requiring 1M structure**. If 1M is collected, it must be tagged `TELEMETRY_ONLY` and excluded from READY/parent-state inference.

---

### 6.3 1M role refinement: micro-confirmation telemetry for 5M structure

The previous decision that **5M remains the minimum decision-bearing structural timeframe** is preserved.

However, the OPN 1M follow-up fixture demonstrates that 1M can still add useful evidence when it is used as a **microscope for a 5M structural event**, especially around a 5M dynamic trendline test.

The observed qualitative sequence was:

```text
5M lower trendline test / defense
        ↓
1M HL #1
        ↓
bounce
        ↓
1M HL #2 above HL #1
        ↓
upside expansion
        ↓
break of nearby micro resistance
        ↓
extension through the prior parent candidate-high area
```

This does **not** change the authority boundary.

Canonical research semantics:

```text
5M = STRUCTURAL FLOOR / DECISION-BEARING EXECUTION STRUCTURE

1M = MICRO-CONFIRMATION TELEMETRY
```

Explicit 1M authority remains:

```text
1M_STRUCTURE_AUTHORITY       = NO
1M_PARENT_VALIDATION         = NO
1M_READY_GATE                = NO
1M_TREND_REVERSAL_AUTHORITY  = NO
```

But 1M may contribute non-authoritative evidence:

```text
1M_MICRO_CONFIRMATION              = YES
1M_TRENDLINE_REACTION_EVIDENCE     = YES
1M_EXECUTION_TELEMETRY             = YES
1M_MICRO_HL_SEQUENCE_OBSERVATION   = YES
```

The intended interpretation is:

> **The 5M trendline defines the dynamic structural level; 1M may show how market participants are defending or rejecting that 5M level.**

For example, a stronger 5M trendline-hold pattern can be described as:

```text
5M_TRENDLINE_TEST
+
1M_HL_SEQUENCE
+
1M_LOCAL_HH / BREAKOUT
+
no immediate loss of the defended 5M line
=
5M_TRENDLINE_HOLD_SUPPORTED_BY_MICRO
```

A weaker/failing pattern can be described as:

```text
5M_TRENDLINE_TEST
+
1M bounce
+
1M LH
+
1M LL
+
failed recovery above the 5M trendline
=
5M_TRENDLINE_HOLD_WEAK / FAILURE_WARNING
```

No 1M pattern may by itself create READY, validate a parent HH/HL/LH/LL, or overturn a hard 5M/15M/HTF invalidation.

#### Optional 1M telemetry fields

If collected during research/replay, preserve fields such as:

```text
micro_hl_count
micro_hl_sequence_valid
micro_hh_count
micro_structure_direction
micro_reaction_start_at
micro_reaction_end_at
micro_distance_to_5m_trendline_pct
micro_trendline_defense_observed
micro_breakout_after_defense
micro_failed_reclaim_after_break
micro_evidence_status
```

Suggested `micro_evidence_status` values:

```text
NONE
SUPPORTING
WEAK
CONFLICTING
FAILURE_WARNING
```

These fields are telemetry only and must be excluded from canonical READY authority in the initial implementation.

#### OPN fixture interpretation

The OPN 1M screenshot is now part of the qualitative fixture set for this rule.

Observed qualitative behavior:

```text
5M dynamic lower trendline was defended
+
1M printed two valid higher lows
+
price expanded upward
+
the earlier candidate-high area was exceeded
```

This is an example of why 1M can be useful without becoming a structural owner:

```text
5M trendline = structural level
1M HL sequence = quality-of-defense evidence
5M = final structural resolution layer
```

The fixture must not be used as retrospective outcome truth. Replay must reconstruct the same evidence using closed candles available at each decision cutoff.

---

## 7. Parent-child structure inference

### 7.1 Developing 1H HL

Assume 1H has an established bullish structure and is pulling back from a prior high.

A new 1H low is initially only a candidate.

Basic geometric precondition:

```text
current candidate low > prior structural 1H low
```

That does **not** prove HL.

Inspect the 15M candles inside the current 1H pullback.

Preferred child transition:

```text
15M bearish sequence
-> last LL / downside exhaustion
-> bullish CHoCH
-> meaningful child high broken
-> HH
-> retrace holds as HL
-> BOS / continuation
```

Then inspect 5M inside that 15M reversal:

```text
5M micro CHoCH
-> HH
-> HL
-> break HH / reclaim
-> accepted continuation
```

State progression:

```text
1H_HL_CANDIDATE
-> 1H_HL_LTF_REVERSAL
-> 1H_HL_LTF_STRUCTURE
-> 1H_HL_EARLY_VALIDATED
-> 1H_HL_CONFIRMED_5X5
```

### 7.2 Invalidation of developing 1H HL

Examples:

```text
candidate low broken
OR
15M bullish reversal fails and returns to decisive LL
OR
5M/15M reclaim repeatedly fails and structural invalidation is hit
```

State:

```text
1H_HL_INVALIDATED
```

Trendline evidence may downgrade confidence earlier, but must not invent an HTF invalidation if the actual parent structural invalidation has not occurred.

### 7.3 Developing 1H LH

Symmetric bearish form:

```text
1H rally remains below relevant prior 1H high
-> 15M bullish sequence stalls
-> bearish CHoCH
-> LL
-> LH
-> BOS down
-> 5M failed reclaim / LH -> LL
=> 1H_LH_EARLY_VALIDATED
```

### 7.4 Developing 1H HH / LL

HH/LL are tracked as developing expansion states rather than requiring a future-confirmed 5/5 pivot before the system can recognize continuation.

Example developing HH:

```text
parent prior high challenged/broken
+
15M HH/HL continuation
+
5M breakout/retest acceptance
=> 1H_HH_DEVELOPING
```

Final 1H 5/5 confirmation remains separate.

---

### 7.5 Resolving a parent HH candidate from 5M behavior

The OPN 1H / 15M / 5M fixture adds an important rule that must be explicit in the implementation.

When 1H has rallied into a new local extreme, the current high is initially a **candidate terminal high**, not yet a confirmed 1H HH.

Example concept:

```text
1H upswing
-> current extreme
-> 1H_HH_CANDIDATE
```

The system must then inspect the 5M structure around that candidate area.

#### Case A — 5M breaks out and accepts above the candidate high

If 5M produces a causal breakout through the candidate-high area and then demonstrates acceptance/hold above it, the hypothesis that the old level was the **terminal** 1H HH is invalidated.

This does **not** mean the bullish 1H structure failed.

It means the 1H upswing is still extending and the terminal-high candidate must move forward.

State concept:

```text
1H_HH_CANDIDATE @ old_high
-> 5M breakout above old_high
-> accepted close / hold / valid retest above old_high
-> old terminal-high hypothesis invalidated
-> 1H_UPSWING_EXTENDING
-> NEW_1H_HH_CANDIDATE at the later extreme
```

Suggested explicit reason:

```text
INVALIDATED_BY_EXTENSION
```

This distinction is mandatory:

```text
old HH candidate invalidated
!=
bullish parent structure invalidated
```

#### Case B — 5M fails to break/accept above the candidate high

A single wick or one failed candle is **not enough** to early-confirm a parent HH.

The evidence becomes meaningful when the failure to accept above the candidate high is followed by a lower-timeframe structural reversal, for example:

```text
5M repeated rejection / failed acceptance
+
5M lower high
+
break of a meaningful 5M HL and/or dynamic lower trendline
+
failed reclaim
+
bearish CHoCH/BOS or LL continuation
```

Then the parent state may progress:

```text
1H_HH_CANDIDATE
-> 1H_HH_LTF_REVERSAL
-> 1H_HH_EARLY_VALIDATED
```

The later 1H 5/5 pivot remains final confirmation:

```text
1H_HH_CONFIRMED_5X5
```

#### Candidate turning zone / early resistance localization

This behavior also lets BS identify **where the parent swing is beginning to stall** before the final 1H 5/5 label exists.

The engine should preserve an observational zone such as:

```text
parent_turning_zone
candidate_high_zone
failed_acceptance_zone
```

derived only from causal lower-timeframe evidence available at the cutoff.

The zone may use confluence from:

```text
candidate parent extreme
5M rejection cluster
5M/15M horizontal SnR
dynamic trendline interaction
accepted/failed breakout evidence
```

but it must remain a **candidate turning zone**, not a retroactively confirmed 1H resistance level.

For the OPN visual fixture discussed with the user, the area around the annotated **0.0641** high is the qualitative example:

```text
5M accepted breakout above the area
=> old 1H terminal-HH candidate fails by extension

5M cannot accept above the area
+ structural reversal develops
=> the area gains evidence as the developing 1H terminal-HH / resistance zone
```

The numeric OPN level is a screenshot fixture only and must not become a hard-coded threshold.

#### Trendline role at the structural floor

This rule is also one reason 5M is sufficient as the minimum structural timeframe.

After a failed breakout attempt, the engine can observe:

```text
5M lower-trendline hold
5M lower-trendline break
failed reclaim of the line
distance from the projected line
5M HH/HL/LH/LL sequence
```

without dropping to 1M.

A trendline break alone is warning evidence, not sufficient parent-HH confirmation. It becomes stronger when aligned with failed acceptance and the 5M structural reversal described above.

#### Symmetric rule for a parent LL candidate

The same logic must be implemented symmetrically for lows:

```text
parent LL candidate
+ accepted 5M breakdown below candidate low
=> old terminal-LL candidate invalidated by downside extension
=> new lower LL candidate

parent LL candidate
+ failed downside acceptance
+ 5M HL / break of meaningful LH
+ upper-trendline reclaim
+ bullish CHoCH/BOS
=> parent LL EARLY_VALIDATED
```

This makes terminal-swing inference bidirectional and prevents a LONG-only implementation.

#### Replay fields required for this rule

At minimum record:

```text
parent_candidate_type
parent_candidate_price
parent_candidate_time
candidate_zone_low
candidate_zone_high
ltf_break_attempted
ltf_break_accepted
ltf_retest_hold
ltf_failed_acceptance
ltf_structure_reversal
trendline_break_state
trendline_reclaim_state
candidate_resolution
candidate_resolution_at
replacement_candidate_price
replacement_candidate_time
```

Expected `candidate_resolution` values include:

```text
OPEN
INVALIDATED_BY_EXTENSION
EARLY_VALIDATED_BY_LTF_FAILURE
FINAL_CONFIRMED_5X5
PARENT_STRUCTURE_INVALIDATED
```

All resolution logic must use closed candles available at the decision cutoff.

---

## 8. Required state model

Minimum generic state vocabulary:

```text
CANDIDATE
LTF_REVERSAL
LTF_STRUCTURE
EARLY_VALIDATED
CONFIRMED_5X5
INVALIDATED
```

Typed examples:

```text
1H_HL_CANDIDATE
1H_HL_LTF_REVERSAL
1H_HL_LTF_STRUCTURE
1H_HL_EARLY_VALIDATED
1H_HL_CONFIRMED_5X5
1H_HL_INVALIDATED

1H_LH_CANDIDATE
...
```

Required provenance:

```text
parent_tf
child_tf
micro_tf
candidate_price
candidate_time
candidate_confirmed_at (nullable before final)
parent_previous_swing_price/time
child_structure_event_ids
micro_structure_event_ids
decision_cutoff
source_bar_close_times
state_changed_at
invalidation_price/reason
```

No state may depend on a bar that closes after `decision_cutoff`.

---

## 9. Trendline research design

### 9.1 Why trendline is additive

Horizontal S/R answers:

> Where is price relative to structural horizontal supply/demand?

HH/HL answers:

> What sequence of structural swings is forming?

Trendline answers:

> What is the dynamic trajectory and is price holding/breaking that trajectory?

These are separate dimensions.

### 9.2 Reference comparator

First implement a read-only semantic comparator for the user reference:

```text
TV_TRENDLINE20_CLOSE_BODY_REFERENCE
```

Required output:

```text
upper_tl_anchor_1
upper_tl_anchor_2
upper_tl_price_now
upper_tl_slope
lower_tl_anchor_1
lower_tl_anchor_2
lower_tl_price_now
lower_tl_slope

price_vs_upper_pct
price_vs_lower_pct

upper_break_confirmed
upper_retest_hold
lower_break_confirmed
lower_reclaim_confirmed

between_trendlines
trendline_width_pct
line_order
crossed_geometry
```

Suggested state vocabulary:

```text
ABOVE_LOWER_TRENDLINE
BELOW_UPPER_TRENDLINE
BETWEEN_TRENDLINES
UPPER_BREAK_PENDING
UPPER_BREAK_CONFIRMED
UPPER_RETEST_HOLD
LOWER_SUPPORT_HOLD
LOWER_BREAK_CONFIRMED
LOWER_RECLAIMED
TRENDLINE_COMPRESSION
TRENDLINE_CROSSED
TRENDLINE_INVALIDATED
```

### 9.3 Do not hard-code permanent semantic roles after lines cross

The SCR and ENSO screenshots show why a projected "Upper" and "Lower" line can cross.

Therefore the engine must preserve:

```text
anchor_family
projected_price
current_line_order
price_side
```

instead of assuming:

```text
Upper == always resistance
Lower == always support
```

### 9.4 Relationship with structural 5/5 pivots

The TradingView reference uses its own period-20 pivot family.

The new BS production candidate, if ever promoted, does not have to copy Pine implementation byte-for-byte.

Research must compare at least:

```text
A. TV-like period-20 reference geometry
B. geometry anchored from causal BS structural pivots / 5x5 structural reference
```

The better choice must be decided by parity + replay evidence, not aesthetics.

---

## 10. SnR research design

### 10.1 Do not replace current BS S/R during research

Current BS S/R remains the authoritative canonical geometry.

Add a reference/comparison layer:

```text
TV_SNR_SWING_HILO20_REFERENCE
```

For each decision cutoff report:

```text
reference S1/S2/S3
reference R1/R2/R3

BS nearest support zone
BS nearest resistance zone
BS active-zone bounds
BS support maturity
BS role reversal state

distance/reference delta
inside-active-resistance
room telemetry
```

### 10.2 Intended use

SnR comparison answers whether the new early structure is forming at a useful location.

Example:

```text
1H HL candidate
+ 15M bullish reversal
+ 5M HH/HL
+ mature support / reclaim location
= stronger early structure evidence
```

Counterexample:

```text
1H HL candidate
+ 15M bullish reversal
+ 5M HH/HL
+ entry inside active 1H/4H resistance
= remain blocked
```

No "early HL" state may bypass `INSIDE_ACTIVE_RESISTANCE`.

---

## 11. Expected entry impact to measure

The new research is expected to affect entry in four possible ways, but none is assumed until measured.

### 11.1 Earlier entry

Old pattern can effectively wait for already-mature HTF structure.

New pattern can act on:

```text
parent candidate
+ child reversal
+ micro confirmation
```

before the parent 5/5 label is final.

### 11.2 Better entry price / less chase

If valid lower-timeframe reversal evidence appears earlier, entry may be closer to the developing parent HL and farther from the next expansion high.

Potential benefits to measure:

```text
lower entry extension
larger structural room
smaller required stop distance
higher realized RR
lower chase rate
```

### 11.3 Earlier deterioration detection

Dynamic lower trendline break + failed reclaim may expose trajectory damage before a deeper horizontal invalidation is reached.

This is only a research signal initially.

It must **not** immediately mutate PRE_TP1 failure exit or canonical SL.

### 11.4 False-early-validation risk

Earlier information can create more false reversals.

Example:

```text
5M CHoCH -> HH -> HL
but
15M later returns to LL
and
parent candidate low fails
```

Therefore the new method is not automatically "better because it is earlier".

The replay must measure both latency improvement and false validation cost.

---

## 12. Old vs new conceptual entry path

### Current baseline

```text
discovery
-> market context
-> current causal structure
-> strategy/profile
-> trigger/retest
-> S/R + risk + anti-chase + qualification
-> READY
```

### Research candidate

```text
1H parent candidate
        |
        v
15M child reversal/structure
        |
        v
5M micro continuation/reclaim
        |
        +---- horizontal SnR location
        |
        +---- dynamic trendline geometry
        |
        v
EARLY STRUCTURE EVIDENCE
        |
        v
existing risk / SMC / support / anti-chase / qualification
```

The new evidence is additive.

It does not bypass downstream safety.

---

## 13. Required A/B/C/D comparison

Use the **same opportunity set and same causal cutoff**.

### A — Current BS baseline

```text
CURRENT_BS
```

### B — Parent-child HH/HL inference only

```text
CURRENT_BS
+ TV_HHLL_REFERENCE_5X5
+ MTF_PARENT_CHILD_EARLY_INFERENCE
```

### C — B + dynamic trendline

```text
B
+ TV_TRENDLINE20_CLOSE_BODY_REFERENCE
```

### D — C + SnR reference/confluence

```text
C
+ TV_SNR_SWING_HILO20_REFERENCE
+ comparison with existing BS S/R
```

No variant may use realized outcome to decide whether it becomes part of the sample.

---

## 14. Replay protocol

### 14.1 Causal requirements

For every evaluation timestamp:

```text
only fully closed bars <= cutoff
no future bars
no future pivot labels
no visual offset interpreted as historical availability
no post-outcome candidate selection
```

For a pivot at index `i` with right=5:

```text
pivot_time       = candle i
available_at     = close of candle i+5
```

Both timestamps must be retained.

### 14.2 Data source

Preferred evidence order:

1. stored Spot replay artifacts when exact historical bars/provenance are already frozen;
2. Binance Spot public klines for missing raw candle windows;
3. no reconstruction from screenshots alone.

### 14.3 30M handling

Where possible, preserve compatibility with existing MTF methodology:

```text
derive 30M from closed 15M bars
```

to avoid inconsistent source cutoffs.

### 14.4 Active candle

The current still-open candle is not allowed to finalize:

- pivot;
- HH/HL/LH/LL;
- BOS/CHoCH;
- trendline break;
- retest acceptance.

---

## 15. Required metrics

For the same opportunity/generation/cutoff, record at least:

```text
entry_timestamp
entry_lead_minutes_vs_baseline
entry_price
entry_price_improvement_pct
distance_from_eventual_parent_swing_low_pct

structural_risk_pct
RR_at_entry
nearest_resistance_room_pct
inside_active_resistance
anti_chase_state

MFE_1h
MFE_4h
MFE_8h
MFE_24h
MAE_1h
MAE_4h
MAE_8h
MAE_24h

TP1_first
SL_first
time_to_TP1
time_to_SL
hit_plus_4
hit_plus_8
hit_plus_10
hit_plus_20

false_early_validation
early_validation_invalidated_before_parent_confirmation
chase_rate
direct_SL_rate
READY_conversion
missed_mover_recall
```

Segment by at least:

```text
Lane
Strategy family
parent state
regime
symbol
parent timeframe
child timeframe
micro timeframe
```

---

## 16. Evaluation principle

A new method is not considered better merely because it fires earlier.

A useful result could look like:

```text
similar TP1-first rate
+ materially earlier entry
+ better entry price
+ lower chase
+ better RR
+ equal/lower MAE
+ equal/lower direct-SL rate
```

A bad result could look like:

```text
earlier entry
but
large rise in false parent-HL validation
+ worse MAE
+ higher direct-SL
+ more entries into deteriorating structure
```

Promotion thresholds must be **frozen before final outcome review** to avoid tuning the acceptance rule after seeing results.

Software correctness is not trading-performance proof.

---

## 17. Screenshot fixture interpretation to preserve

### OPNUSDT

Use the multi-timeframe OPN set to validate the parent-child concept:

```text
1H  = parent swing/context
30M = bridge/supporting structure
15M = child structure showing transition earlier
5M  = micro continuation/execution evidence
1M  = micro-noise/refinement example; no parent authority
```

Primary question:

> Could 15M/5M have causally validated a developing 1H HL/continuation earlier than the final 1H 5/5 label?

### INITUSDT — TradingView vs current BS comparison fixture

INITUSDT is added as a dedicated comparison fixture for the exact question:

> For HH/HL/LH/LL and SnR, which representation is more useful for earlier entry: the user's TradingView reference or the current BS presentation/engine?

The user corrected the TradingView values manually. These values are the fixture reference for this screenshot set.

#### TradingView 5M reference values

```text
R1    = 0.10567
Lower = 0.10447
R3    = 0.10405
Upper = 0.10223
S1    = 0.10181
R2    = 0.10145
S2    = 0.10003
S3    = 0.10001
```

#### TradingView 15M reference values

```text
Lower = 0.10801
R2    = 0.10710
R1    = 0.10670
R3    = 0.10548
Upper = 0.10503
S2    = 0.10256
S1    = 0.10001
S3    = 0.09891
```

#### TradingView 1H reference values

```text
R3    = 0.11659
R2    = 0.10720
R1    = 0.10710
Upper = 0.10560
Lower = 0.10132
S1    = 0.09891
S2    = 0.09568
```

These values are screenshot-fixture values only. They must not be hard-coded as reusable thresholds.

#### Important semantic correction: R/S labels are provenance families, not guaranteed price ordering

The fixture demonstrates that TradingView labels such as R1/R2/R3 and S1/S2/S3 must **not** be sorted or reinterpreted merely by their current numeric position.

Example from 5M:

```text
S1 = 0.10181
R2 = 0.10145
```

Therefore:

```text
R1/R2/R3
!=
"all resistance levels must currently sit above all support levels"

S1/S2/S3
!=
"all support levels must currently sit below all resistance levels"
```

The implementation must preserve the **source swing / level family provenance** first, then determine the current practical role from price position, break, retest, acceptance and role reversal.

Required fields for the reference comparator should include:

```text
reference_level_family
reference_level_index
reference_level_price
reference_level_origin
reference_level_available_at
current_price_side
broken
retest_state
current_practical_role
```

Suggested practical-role states:

```text
ACTIVE_RESISTANCE
BROKEN_RESISTANCE
ROLE_REVERSED_SUPPORT
ACTIVE_SUPPORT
BROKEN_SUPPORT
ROLE_REVERSED_RESISTANCE
HISTORICAL_REFERENCE_ONLY
```

#### Important semantic correction: Upper/Lower trendline names are anchor families, not permanent spatial roles

INIT reinforces the SCR/ENSO conclusion.

For 15M:

```text
Lower = 0.10801
R2    = 0.10710
R1    = 0.10670
R3    = 0.10548
Upper = 0.10503
```

At the displayed cutoff, the projected Lower line can sit above several horizontal resistance-family levels.

Therefore:

```text
Lower
!=
"must always be below price / below Upper"

Upper
!=
"must always be above price / above Lower"
```

The implementation must preserve:

```text
trendline_family
anchor_1
anchor_2
slope
projected_price
current_line_order
price_side
break_state
retest/reclaim_state
```

and derive the current role dynamically.

#### Why TradingView is useful for earlier entry on INIT

The TradingView map preserves intermediate structural/breakout levels that are highly useful before expansion.

15M sequence:

```text
Upper 0.10503
-> R3 0.10548
-> R1 0.10670
-> R2 0.10710
-> projected Lower 0.10801
-> expansion above
```

1H sequence:

```text
Upper 0.10560
-> R1 0.10710
-> R2 0.10720
-> current expansion area
-> next major structural level R3 0.11659
```

This is the desired **structural roadmap** behavior:

```text
break level A
-> acceptance
-> break level B
-> retest / role reversal
-> next structural objective
```

The research hypothesis is that this map can help BS identify entry and breakout progression earlier than a presentation that only emphasizes the nearest current support and next current resistance after expansion has already happened.

#### Why current BS S/R must still be preserved

The current BS S/R engine provides information the TradingView line map does not provide directly:

```text
ATR-normalized zone width
touch episodes
sweep episodes
traded quote volume
duration / age
strength score
role reversal
accepted retest / maturity
multi-timeframe weighting
structural invalidation
available_at causal provenance
```

Therefore the intended design is not a replacement.

```text
TradingView Swing HiLo20 reference
= STRUCTURAL LEVEL MAP / BREAKOUT ROADMAP

Current BS S/R zone engine
= ZONE QUALITY / MATURITY / RISK / INVALIDATION
```

#### HH/HL comparison on INIT

For major structural readability, the user's 5/5 HH/HL reference is treated as the comparator for a cleaner structural map.

Current BS causal SMC remains the faster execution layer:

```text
TV-like HHHL 5/5
= major structural reference

BS setup/internal SMC 3/2 + 2/2
= early causal transition / trigger
```

The research must not discard the current SMC merely because the TradingView visual swing map is cleaner.

#### Desired combined interpretation for INIT

A future combined output should be able to express something like:

```text
1H:
major structure preserved
R1/R2 breakout cluster 0.10710-0.10720 broken
next major structural reference 0.11659

15M:
intermediate breakout path 0.10503 -> 0.10548 -> 0.10670 -> 0.10710
projected Lower TL 0.10801
continuation / retest state derived causally

5M:
execution structure and trendline defense/break
micro continuation evidence

BS S/R:
zone maturity
touch/sweep quality
role reversal
ATR width
structural invalidation

RESULT:
structural roadmap + causal trigger + zone-quality evidence
```

This fixture is specifically intended to test whether the combined model improves **entry timing before vertical expansion**, rather than merely explaining the move afterward.

---

### DIAUSDT

Use to verify:

- HH/HL continuation;
- rising lower trendline hold;
- horizontal resistance interaction;
- whether trendline + S/R improves continuation-entry timing.

### NOMUSDT

Use 5M/15M to verify:

- fast expansion;
- breakout through horizontal resistance;
- whether early child structure captures movement before late HTF confirmation;
- chase protection after vertical extension.

### SCRUSDT

Use the annotated 1H example to verify:

- lower trendline break;
- reclaim/hold vs failed reclaim;
- valid breakdown interpretation;
- line state must be causal, not inferred from later candles.

### ENSOUSDT

Use to verify:

- upper/lower trendline crossing;
- compression between projected lines;
- interaction with horizontal resistance;
- why line-family label must be separated from current support/resistance role.

---

## 18. Safety / authority boundary

For the first implementation/replay PR:

```text
ENTRY_AUTHORITY_CHANGE      = NO
READY_MUTATION              = NO
STRATEGY_MUTATION           = NO
LANE_MUTATION               = NO
RISK_MUTATION               = NO
SL_MUTATION                 = NO
TARGET_MUTATION             = NO
EXIT_MUTATION               = NO
SNR_CANONICAL_REPLACEMENT   = NO
TELEGRAM_MUTATION           = NO
PAPER_POSITION_MUTATION     = NO
BE_MUTATION                 = NO
BINANCE_ORDER_CHANGE        = NO
LIVE_ORDER_CHANGE           = NO
```

The output is research/shadow evidence only.

No lower timeframe may override a hard higher-timeframe invalidation.

No 1M signal may promote a symbol by itself.

No majority-vote model is allowed.

---

## 19. Relationship to BS / BE boundary

Canonical system contract remains:

```text
BS determines what is tradable and produces the complete immutable trade plan.
BE determines how an already-approved BS plan is executed at the exchange.
```

This research belongs entirely to **BS analytical/entry evidence**.

It must not move decision logic into BE.

---

## 20. Proposed implementation artifacts

Suggested research-only components:

```text
research/mtf_parent_structure_v1.py
research/tv_hhll_5x5_reference_v1.py
research/trendline_geometry_v1.py
research/tv_snr_hilo20_reference_v1.py
research/mtf_structure_entry_ab_replay_v1.py
```

Names may be adjusted to match repository conventions after source inspection.

Suggested result artifacts:

```text
/mnt/spot/ext/replay/mtf_parent_structure_v1/
  manifest.json
  fixture_parity.json
  ab_summary.json
  ab_rows.json
  false_validation_rows.json
  entry_lead_rows.json
```

No runtime timer should be added during the initial replay phase.

---

## 21. Required implementation order — max 20 minutes per work session

The user's operational rule remains: **one repair session must stop at approximately 20 minutes, finished or unfinished, then report done/not-done clearly**.

### Session 1 — comparator / fixture freeze

- verify current main and runtime provenance;
- freeze HH/HL 5/5 reference semantics;
- freeze Smarter SnR period-20 reference semantics;
- freeze OPN/DIA/NOM/SCR/ENSO replay windows;
- no runtime mutation.

### Session 2 — 5/5 + parent-child structural engine

- implement read-only 5/5 structural reference;
- implement parent/child/micro state machine;
- record `pivot_time` and `available_at`;
- unit tests for no-lookahead and invalidation.

### Session 3 — trendline + SnR comparator

- implement dynamic upper/lower line geometry;
- implement crossing/break/retest states;
- implement Swing HiLo20 reference outputs;
- compare against current BS S/R without replacement.

### Session 4 — causal A/B/C/D replay

- same cohorts and cutoffs;
- compute entry lead, price improvement, MFE/MAE, TP1/SL-first, false validation, chase and RR;
- freeze raw result artifacts.

### Session 5 — evidence review

- compare variants;
- decide KEEP_RESEARCH / REJECT / PROMOTION_CANDIDATE;
- if promotion candidate, create a **separate** authority-change PR with explicit thresholds and regressions.

Do not combine research implementation and canonical promotion in one hidden step.

---

## 22. Definition of done for this research

The research is complete only when all are true:

```text
[ ] Current main + runtime provenance recorded
[ ] User HH/HL 5/5 parity fixture exists
[ ] Parent-child 1H->15M->5M inference is causal
[ ] No historical offset lookahead
[ ] Dynamic trendline output exists with anchor provenance
[ ] Trendline crossing semantics tested
[ ] Swing HiLo20 reference comparator exists
[ ] Existing BS S/R remains unchanged
[ ] OPN fixture replayed across 1H/30M/15M/5M
[ ] DIA/NOM/SCR/ENSO fixtures replayed
[ ] A/B/C/D use identical opportunities and cutoffs
[ ] Entry lead measured
[ ] Entry-price improvement measured
[ ] False early validation measured
[ ] MFE/MAE measured
[ ] TP1-first / SL-first measured
[ ] +4/+8/+10/+20 outcomes measured
[ ] Direct-SL and chase impact measured
[ ] Results segmented by lane/strategy/regime
[ ] No READY/Telegram/PAPER/BE/LIVE mutation
[ ] Git documentation updated with result + exact SHA
```

---

## 23. Context that must NOT be lost in later chats

1. User uses **5/5 by default** in TradingView HH/HL.
2. 3/3 was discussed only as an experiment and is not the reference default.
3. The purpose of lower TF is to inspect the **inside of the current HTF swing**, not to vote across TFs.
4. The system should not wait five 1H candles merely to know whether an apparent 1H low is developing into an HL.
5. Early inference must remain causal and invalidatable.
6. 15M is the primary child/setup structure for a 1H parent.
7. 5M is the micro/execution confirmation layer.
8. 30M is supporting/bridge evidence, not an owner.
9. 1M is optional refinement and must not own direction.
10. Current causal SMC remains valuable and must not be discarded to mimic TradingView.
11. Current BS S/R remains canonical during research.
12. User Smarter SnR reference uses **Swing HiLo period 20**.
13. User trendline reference uses **period 20 + Close Body**.
14. Current BS lacks explicit dynamic diagonal trendline geometry.
15. Trendline, S/R and HH/HL answer different questions and should be combined as evidence, not collapsed into one indicator.
16. Trendline "Upper/Lower" labels must not imply permanent support/resistance role after lines cross.
17. Existing room policy remains **inside-active-resistance hard block; finite room observational**.
18. Do not reintroduce fixed 4% resistance-room gating.
19. Earlier entry is not automatically better; false early validation must be measured.
20. Compare new vs old before any canonical promotion.
21. The primary user objective is better entry timing without losing structural quality.
22. The expected useful effect is earlier entry closer to developing HTF HL, lower chase, improved RR/room and earlier deterioration detection — but all must be proven by replay.
23. Screenshots are fixtures/context, not retrospective truth labels.
24. D1 parent inference must use a staged hierarchy: D1 -> 12H -> 4H -> 1H before smaller execution timeframes; do not jump directly from D1 to 5M/1M.
25. 8H/6H may remain optional intermediate SOP evidence unless replay proves they should become mandatory owners.
26. **5M is the minimum structural/execution timeframe.** No mandatory parent-child structural inference is allowed below 5M.
27. 1M is optional TELEMETRY_ONLY and has no structure, READY, trend-reversal, or parent-validation authority.
28. Dynamic trendline is specifically part of the reason 5M can remain the structural floor: it supplies continuous trajectory evidence between discrete 5M pivots.
29. A parent HH/LL extreme is initially a **terminal-swing candidate**, not a final pivot. Accepted 5M extension invalidates the old terminal candidate and rolls the candidate forward.
30. Failed 5M breakout/acceptance alone is insufficient; early parent-HH/LL validation requires a causal lower-timeframe structural reversal, strengthened by trendline break/reclaim and SnR context.
31. BS should preserve a causal **parent turning zone / candidate high-low zone** so it can identify where price is beginning to stall before the parent 5/5 label appears.
32. The same resolution logic must be symmetric for HH and LL candidates.
33. 1M may be used as **micro-confirmation telemetry** for a 5M structural event, especially to observe repeated HL/LH behavior around a 5M dynamic trendline test.
34. 1M remains non-authoritative: it cannot create READY, validate a parent swing by itself, or overturn a hard 5M/15M/HTF invalidation.
35. The OPN 1M fixture with two valid HLs after a 5M trendline defense is the qualitative reference for this telemetry role.
36. INITUSDT is the dedicated TradingView-vs-current-BS comparison fixture for HH/HL readability, intermediate SnR breakout levels and trendline geometry.
37. INIT corrected TradingView fixture levels must preserve their original R/S and Upper/Lower family labels; do not numerically re-sort them into new semantic identities.
38. R1/R2/R3 and S1/S2/S3 are source/provenance families first; their current practical support/resistance role must be derived from break/retest/role-reversal state.
39. Upper/Lower trendline names are anchor families first; their current spatial order and practical role must be derived dynamically.
40. The intended combined design is: TV-like 5/5 structural map + Swing HiLo20 breakout roadmap + Trendline20 geometry + existing BS 2/2–3/2 causal SMC + existing BS ATR-zone maturity/risk engine.
41. No outcome-based candidate selection.
42. Research results must be documented in Git before any later promotion work.

---

## 24. Immediate next action after this design PR

Do **not** change READY yet.

The next work session should start with:

```text
READ-ONLY IMPLEMENTATION / REPLAY PHASE
```

First deliverable:

```text
TV_HHLL_REFERENCE_5X5
+
MTF_PARENT_STRUCTURE_V1
```

on a bounded fixture set, especially OPN 1H -> 15M -> 5M.

Only after causal parity is proven should Trendline20 and Swing HiLo20 be added to the A/B/C/D comparison.

---

## 25. Final design statement

The intended architecture is:

```text
                         4H macro
                            |
                            v
                      1H PARENT SWING
                  candidate HL / LH / HH / LL
                            |
                 inspect inside the swing
                            |
                            v
                      15M CHILD STRUCTURE
                CHoCH -> HH/HL -> BOS/reclaim
                            |
                 inspect internal transition
                            |
                            v
                       5M MICRO STRUCTURE
                    trigger / reclaim / hold
                            |
              +-------------+-------------+
              |                           |
              v                           v
      HORIZONTAL S/R               DYNAMIC TRENDLINE
       location / obstacle           trajectory / break
              |                           |
              +-------------+-------------+
                            |
                            v
                  EARLY STRUCTURE EVIDENCE
                            |
                            v
          EXISTING BS RISK / SMC / ANTI-CHASE / QUALIFICATION
                            |
                            v
                 CANONICAL READY (UNCHANGED)
```

The research goal is not "more signals".

The goal is:

> **recognize a developing higher-timeframe structure earlier, from causal lower-timeframe evidence, while preserving location, trajectory, risk, anti-chase and canonical BS safety.**


---

## 24. Final disposition — research closed

Date: 2026-10-03

After completion of the preregistered Session 4 causal A/B/C/D replay, the tested approach did not demonstrate the intended entry improvement.

Observed bounded evidence:

- B: 1/6 entries;
- B lead vs baseline: +2.43 minutes;
- B entry-price improvement: 0%;
- B outcome: SL-first;
- C: 0 entries;
- D: 0 entries;
- B/C/D missed NOMUSDT, the only >=10% mover from the frozen decision anchor.

Final decision:

RESEARCH_STATUS = REJECTED
RESEARCH_LIFECYCLE = CLOSED
SESSION_5 = CANCELLED
PROMOTION_CANDIDATE = NO
CANONICAL_CHANGE = NO
RUNTIME_DEPLOYMENT = NO

The research artifacts remain preserved for audit/history only. Do not resume tuning this hypothesis or promote any B/C/D rule without a new explicit user request and a new preregistered hypothesis.
