# Entry Contract

PRE-CUTOVER LEGACY OWNER: `current V4 RC1 paper entry/plan path`\nUNIFIED BS POST-CUTOVER OWNER: `SPOT_V4_CANONICAL_BS_PLAN_READY_V1` adopting exact Phase-5 entry evidence

INPUT:
- opportunity/generation identity
- lane + strategy
- profile when canonical
- market context
- causal structure/provenance

OUTPUT:
- entry model/zone
- trigger
- invalidation/SL
- chase ceiling
- expiry/retest policy

MAY NOT CHANGE:
- universe
- opportunity identity
- lane/strategy
- profile identity
- market regime
- target/exit policy
- BE execution sizing

15M/5M/HTF research does not gain authority until promoted through change control.


## Structural evidence note — 2026-09-20

`CAUSAL_ALTERNATING_CONFIRMED_SWINGS_V1` is available from core SMC as
point-in-time HH/HL/LH/LL evidence. It filters consecutive same-side confirmed
pivots into an alternating swing chain while preserving `confirmed_at`
causality.

This is an additive evidence capability only. It does **not** replace the
current V4 RC1 entry/qualification authority until the normal promotion
lifecycle is completed.


## Full-plan coupling note — 2026-09-20

Entry research is not complete when it finds only a better fill. A successor entry candidate must be validated as one coherent plan:

```text
entry
→ structural invalidation
→ risk
→ target geometry
→ exit intent
```

Evidence that improves entry timing while scoring against a stale target from a prior plan is invalid for promotion.

## Decision-time entry feature rule — 2026-09-20

P2 V3.1 distinguishes the plan entry known at decision time from a later paper
fill.

For causal profile discovery:

```text
decision-time feature = entry_reference / frozen plan entry
post-decision evidence = fill_price
```

A later fill may be used for execution-quality or realized-plan analysis after
feature freeze, but it may not be fed back into the point-in-time profile
classifier.


## Early candidate feature freeze — 2026-09-20

`SPOT_V4_EARLY_SETUP_PROFILE_FORWARD_V1` observes the existing initial
detection episode and freezes a research candidate only after:

```text
causal 5M HH → HL
→ later closed 5M break/reclaim above the HH
→ causal 15M HH + HL supportive at that break timestamp
```

The research plan is recomputed from that candidate entry with a structural
invalidation derived from the confirmed 5M HL and a fresh TP1. It does not
score the earlier entry against a stale plan.

This capability is forward research only. It does not replace the current V4
RC1 Entry or Qualification owner.


## Strict candidate-time prefix rule — 2026-09-20

Early-entry research may not select an old break from a structure chain built
with later candles. `SPOT_V4_EARLY_SETUP_PROFILE_FORWARD_V1_1` evaluates each
possible break on the exact 5M/15M closed-candle prefix available at that break.

A next-5M-open research entry is rejected when the observer reaches it more
than 90 seconds late. This prevents unavailable/backdated fills from entering
the forward cohort.

The capability remains research-only and does not change the V4 RC1 Entry owner.

## Exact Strategy Matrix EPLR lifecycle — 2026-09-20

A Strategy Matrix planner outcome belongs to the exact frozen `EPLR-*` plan,
not to its parent detection's movement outcome.

Before settlement the bridge freezes:

```text
entry plan id
plan hash
entry type / condition / zone
structural invalidation
target ladder
planner admission state
```

Pending plans are invalidated unfilled when structural invalidation occurs
before entry. A fill bar is excluded from TP/SL evidence, and unresolved
same-bar ordering remains ambiguous.

A favorable later market path may not convert an `EVIDENCE_MISSING` or
non-reviewable planner into an admissible plan.

## Exact EPLR bridge result — 2026-09-20

The first exact Strategy Matrix planner settlement now covers all 37 frozen
`EPLR-*` identities without using detection movement or legacy `EPL-*`
outcomes.

Only 10 were decision-time planner-admissible. Their frozen current result is:

```text
TP1_FIRST = 4
STOP_FIRST = 5
AMBIGUOUS_ENTRY_INVALIDATION_SAME_BAR = 1
```

This is research evidence, not canonical Entry promotion. The ambiguity remains
unresolved because the frozen evaluator uses closed 5M evidence and does not
invent intrabar ordering.

## Post-stop EPLR attribution — 2026-09-20

A frozen EPLR `STOP_FIRST` is not automatically a direction failure. The
existing 48-hour forensic contract is reused: recovery to the original frozen
TP1 identifies an entry/invalidation-geometry repair candidate; an incomplete
window remains unresolved. Same-bar ambiguity remains no-decision.

## EPLR failure-attribution result — 2026-09-20

The first exact planner-admissible post-stop attribution found one confirmed
entry/invalidation-geometry repair candidate: `SKLUSDT FAST_MOMENTUM`. Its
frozen TP1 was reached 975 minutes after STOP_FIRST. Four other STOP rows still
have incomplete 48-hour windows and remain unresolved. No Entry rule changes
are authorized from this retrospective sample.

## Planner-entry chase observability — 2026-09-20

For Planner Refresh V1.2, legacy `local_chase_pct` may describe the source
detection move and must not be assumed to equal the move to the later EPLR
entry reference.

The mutable refresh summary now exposes explicit source checkpoint, source
detection move, planner-entry chase from source checkpoint, and planner-entry
drift from source detection. These fields are observational only and do not
change Entry authority or gating.

## Early Setup V1.1.1 observability patch — 2026-09-20

The existing `SPOT_V4_EARLY_SETUP_PROFILE_FORWARD_V1_1` path now uses
fair unresolved-episode scheduling and records detection→break→next-open→observer
latency components. This prevents newest-first research starvation from being
misclassified as an entry-timing failure.

The patch is observability-only. It creates no Entry authority, no historical
backfill, no universal retest rule and no production entry/invalidation change.

## SKL FAST_MOMENTUM repair diagnostic — 2026-09-20

Track D's SKL execution-repair case was evaluated with a preregistered,
retrospective counterfactual. The same FAST geometry derived from market data
bounded to the original detection would have filled at the first post-detection
0.00370 touch and reached its frozen TP1 before invalidation if materialized at
the causal cutoff. The exact later EPLR instead stopped first.

This supports **materialization-latency / early-geometry preservation research**,
not a canonical entry change. A late-entry + old-stop combination is explicitly
rejected because it exceeds the existing research risk cap. No global retest
requirement is created and no V1.1 historical backfill is permitted.

## Early Setup V1.1 outcome separation — 2026-09-21

`SPOT_V4_EARLY_SETUP_PROFILE_OUTCOME_SETTLEMENT_V1` is a downstream research-only outcome plane. It may read immutable `ESP-*` registrations and market evidence after the candidate entry, but it may not mutate the registration, feed outcome state into the early-entry selector, or affect canonical Entry / Qualification / READY.

First-touch settlement is 5M closed-candle resolution with same-candle TP1+SL kept ambiguous. The 24h horizon is forensic evidence only.

## Phase 8D Unified BS entry adoption — 2026-09-22

At Unified BS READY emission, the final compiler adopts the exact-generation
Phase-5 entry evidence only after the Phase-6/7 integrity chain has completed.

The adopted canonical fields are the frozen entry reference/policy and
structural generation invalidation used by the complete plan.

Research lane/strategy/profile values are not prerequisites for this adoption.

```text
stop widening = FORBIDDEN
future/outcome read = FORBIDDEN
symbol-only join = FORBIDDEN
```


## 2026-10-06 — S2 lane-aware structural invalidation candidate contract

Phase 5 no longer implies that its 5M generation anchor is the final structural invalidation for every Lane. It exports causal invalidation candidates and preserves the separation between execution geometry and thesis geometry.

Current candidates are `GENERATION_5M` from `PHASE4_FROZEN_GENERATION_ANCHOR_5M` and `THESIS_15M` from `PHASE4_FROZEN_THESIS_ANCHOR_15M`.

The legacy `candidate_invalidation` field remains as the 5M generation/execution candidate for compatibility, but it is explicitly marked `EXECUTION_GENERATION_CANDIDATE_ONLY`. Final structural invalidation ownership is resolved only after exact-generation Canonical Lane is known in Qualification.

No Strategy/Profile research annotation may choose the structural stop.


## 2026-10-06 — S3 frozen support/resistance geometry

Phase 3 now derives support/resistance from the same closed-candle 5M/15M boundary already used for generation/thesis invalidation. It reuses the existing `support_resistance.py` zone engine and `SNR_INVALIDATION_BUFFER_ATR_MULT`; no fixed-percent stop buffer is introduced.

The causal snapshot is frozen into each generation at birth as `support_resistance_at_birth`, then propagated by Phase 5 as `support_resistance_geometry`. Later S/R movement cannot widen or trail an existing generation stop.

The snapshot carries nearest support/resistance, buffered LONG/SHORT structural invalidation candidates, buffer values, source policy, and the exact market-data cutoff.


## 2026-10-06 — S4 current admission S/R versus frozen stop S/R

Entry now carries two distinct causal S/R snapshots. `support_resistance_geometry` remains the generation-birth snapshot used by S3 structural-stop safety. `entry_support_resistance_geometry` is refreshed from the current Phase-3 closed-candle cut and is used only for admission/entry resistance checks.

This separation is intentional: a later role-reversal resistance may block a still-alive generation without retroactively widening or moving its frozen structural stop.


## 2026-10-06 — S5 current execution-readiness evidence

Phase 3 now derives a causal execution-readiness snapshot from the same closed 15M/5M candles used by the Unified pipeline. The snapshot is current admission evidence, not generation-birth stop evidence.

Authority remains hierarchical: 1H setup authority is not reassigned by S5; 15M is primary entry structure; 5M is execution precision. S5 may deny timing even while the higher-timeframe setup remains alive.

The structure-only policy `ADAPTIVE_15M_5M_EXECUTION_READINESS_V1` does not consume rVol, taker flow, RS, OI, funding, RSI, or MACD. Those remain deferred to S6.


## 2026-10-06 — S6 fresh-entry momentum/flow evidence

Phase 3 now adds closed-candle 5M/15M RSI14, MACD(12,26,9), histogram slope, price-vs-EMA13, 1H spot rVol versus the prior 3H, and Binance Spot kline taker-buy ratio/persistence. Taker fields are explicitly a kline proxy and not literal net capital flow.

`FRESH_ENTRY_MOMENTUM_FLOW_GUARD_V1` is additive to S4/S5 location and structure gates. It does not turn one MACD cross, one RSI level, one taker print, OI reservoir, or funding into standalone entry authority. OI/funding are not hard gates in S6 because same-cut decision impulse is not yet available on this canonical path.

The guard is intentionally asymmetric against over-confirmation: convergent 15M+5M deterioration can pause a fresh entry, while isolated/mixed warnings remain `MIXED_CONFIRMATION_CAUTION` and do not automatically block an otherwise valid structural entry.


## 2026-10-28 — R2 active-Generation adaptive current-admission bridge

Phase 5 (M18) now distinguishes two different concepts that were previously coupled:

```text
M13 research_disposition
!=
current entry-admission evidence
```

The M13 `WAIT_RETEST_CANDIDATE` disposition can be produced solely because the
**current** 15M thesis-risk observation exceeds the M13 research ceiling even
though an existing Generation already has immutable origin/anchors and the
current S4/S5/S6 admission evidence has subsequently recovered.

For an **already-active exact Generation only**, M18 may bridge that generic
retest disposition when all current causal admission evidence converges:

```text
phase3 disposition = WAIT_RETEST_CANDIDATE
micro guard        = CLEAR
current S5         = execution_readiness.gate_pass=true
S5 mode            = NORMAL_RETEST / SHALLOW_ACCEPTANCE / REACCELERATION
current S4         = resistance_entry_gate.gate_pass=true
current S6         = momentum_flow_guard.gate_pass=true
S4/S5 causal       = true
S6 closed-bar      = true
```

The bridge is `M18_ADAPTIVE_CURRENT_ADMISSION_BRIDGE_V1`.

It **does not**:
- open a Generation when M14 has none;
- convert `DEEPER_STRUCTURAL_ANCHOR_CANDIDATE` or non-CLEAR micro risk;
- re-anchor entry to current price;
- move/widen frozen Generation or Thesis invalidation;
- bypass anti-chase/rebase;
- supply Lane/Strategy evidence;
- bypass M19 S/R, execution-readiness, momentum, market, lane, invalidation, or R1 drift gates;
- create READY/PAPER/Telegram/BE/LIVE authority.

A bridged M18 candidate keeps the immutable Generation origin as
`candidate_entry_reference` and remains `requires_final_qualification=true`.

This closes a reachability defect: S4/S5/S6 were already defined as **current
admission evidence**, but under the old Phase-5 order they were unreachable
whenever the generic M13 research disposition was `WAIT_RETEST_CANDIDATE`.
