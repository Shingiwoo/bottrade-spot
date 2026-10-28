## 2026-10-24 — Production acceptance for bounded Phase-6 evidence

PR #1618 (`f56f86f582727c1281263211f477ea8f8a24a070`) is deployed on the
existing Unified BS owner. During the controlled production smoke cycle,
11 entryable candidates completed Final Qualification Evidence in
`38.114453s`, with the existing 90-second sidecar timeout unchanged.

The same cycle continued successfully through Final Qualification, Parent
Thesis Lifecycle, Lane Entry Timing, Remaining Move, Final Target/Exit and
Canonical BS Plan READY. Broker/service journals for the smoke window contained
no Binance HTTP 429/418 and no `TimeoutExpired`.

This acceptance verifies runtime latency only. Qualification semantics,
identity freeze, Strategy Matrix/Lane/Profile decisions, room/risk,
invalidation, READY ownership, PAPER, Telegram, BE and LIVE boundaries remain
unchanged.

## 2026-10-24 — Phase-6 evidence bounded parallelism

Phase-6 Final Qualification Evidence may evaluate independent current-generation
candidate evidence concurrently with a bounded worker pool. This is a runtime
latency repair only.

The concurrency boundary is deliberately before identity freeze: exact
`opportunity_id + generation_id` validation happens first; each worker computes
only the same causal closed-candle evidence previously computed serially; then
identity freeze, retained-generation handling, deterministic sorting, event
classification and state publication remain serial.

The default worker count is 6 and the hard maximum is 8. A shared
`BinancePublicClient` remains authoritative for request pacing and exact-as-of
cache behavior. This change grants no READY, PAPER, Telegram, BE or LIVE
authority and does not alter Strategy Matrix, Lane/Profile, room/risk,
invalidation or entry semantics.

# Qualification Contract

PRE-CUTOVER LEGACY OWNER: `V4 canonical PAPER qualification owner`\nUNIFIED BS POST-CUTOVER OWNER: `SPOT_V4_CANONICAL_BS_PLAN_READY_V1` adopting Phase-6 core qualification

INPUT: complete generation plan + room/risk/anti-chase/liquidity/conflict/freshness evidence required by the active contract.

OUTPUT: READY / WAIT / BLOCK for the exact generation.

MAY NOT: backfill missing causal evidence from future data or delegate READY authority to Telegram/research.

Qualification is the only BS sector that grants canonical READY after all upstream ownership decisions are fixed.

## Phase 8D Unified BS qualification adoption — 2026-09-22

The Unified BS final compiler adopts Phase-6 **core** qualification for the
exact generation as canonical qualification at READY emission.

Canonical Lane is now a required exact-generation dependency. Strategy,
Profile, room proxy and lane-specific research risk caps remain outside the
canonical decision dependency.

Core fail-closed evidence now includes exact Lane evidence in addition to exact
identity, causal market context, anti-chase, structural risk, canonical owner
conflict and visible Spot executability.

Missing/stale/future/unverified Lane evidence produces `WAIT_LANE_EVIDENCE`.
Symbol-only Lane reconstruction is forbidden.

Only the Phase-8D READY owner grants canonical READY. Phase 6 itself remains an
upstream evidence/qualification stage and cannot directly publish READY.


## Lane evidence WAIT vs integrity failure — 2026-09-25

`WAIT_LANE_EVIDENCE` remains fail-closed for Canonical READY, but its
research/explainability class must preserve the upstream cause.

When exact Phase-6 evidence exists, closed-bar feature construction succeeds,
and the Strategy Matrix/Arbitrator has no reviewable owner for the current
generation:

```text
evidence_status = WAIT_STRATEGY_PROFILE
reason          = NO_REVIEWABLE_MATCH
                 | INCOMPATIBLE_REVIEWABLE_STRATEGY_FAMILIES
                 | PROFILE_NOT_REVIEWABLE
```

Final Qualification must expose:

```text
qualification_status = WAIT_LANE_EVIDENCE
reason                = CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE
canonical_block       = true
```

This is a **requalification/research continuation state**, not an integrity
fault and not permission to infer or invent Lane.

Actual evidence-integrity failures remain distinct:

```text
CANONICAL_LANE_EVIDENCE_IGNORED_UNVERIFIED
CANONICAL_LANE_MISSING_OR_INVALID
→ HARD / FIX_REQUIRED
```

No rule in this clarification may bypass Lane, create READY, infer Strategy or
Profile, or mutate an existing immutable plan.


## 2026-10-06 — S2 lane-aware structural invalidation authority

Qualification is the first stage where exact-generation Canonical Lane and causal Entry candidates coexist, so it owns structural invalidation selection for this repair.

Policy: FAST permits 5M/15M; MEDIUM permits 15M/1H; SWING permits 1H/4H. Only candidates with explicit `causal_boundary_verified=true` are eligible, and the selected LONG structural price must be positive and below entry. Execution timeframe remains separately recorded as 5M.

Selected timeframe, scope, source provenance, legal timeframe set, available candidate set and fallback state are persisted under `invalidation_selection`. Strategy/Profile research annotations remain forbidden as decision inputs.

If no legal causal candidate exists for the Canonical Lane, qualification returns `WAIT_INVALIDATION_AUTHORITY` with `LANE_STRUCTURAL_INVALIDATION_EVIDENCE_MISSING`. Therefore a SWING candidate with only 5M/15M anchors waits for causal 1H/4H thesis evidence instead of silently inheriting a micro stop.


## 2026-10-06 — S3 support-safe structural stop gate

After Lane-aware invalidation selection, Qualification validates the selected structural stop against the generation-birth S/R snapshot.

For LONG, the stop must be at or beyond the existing buffered structural invalidation below mature support. If the selected stop is too shallow, Qualification may replace it only with the precomputed buffered S/R invalidation when that support timeframe is legal for the Canonical Lane. Otherwise it returns `WAIT_SUPPORT_SAFE_INVALIDATION` with `STRUCTURAL_STOP_NOT_SUPPORT_SAFE`.

For SHORT, the same validator supports a buffered resistance boundary when an upstream side-correct structural candidate exists. The current Unified Phase-3 swing-anchor producer remains LONG-oriented, so S3 does not invent SHORT swing highs in this tranche.

All support-safe decisions persist original stop, structural zone, required buffered price, re-selection state and provenance in `invalidation_selection`.


## 2026-10-06 — S4 active-resistance entry gate

Qualification promotes current `inside_active_resistance` from diagnostic evidence into an actionable entry gate through `CAUSAL_ACTIVE_RESISTANCE_ENTRY_GATE_V1`.

LONG behavior is fail-closed: current containment inside active resistance returns `WAIT_ACTIVE_RESISTANCE`; a latest-bar touch/wick rejection below the zone returns `WAIT_RESISTANCE_REJECTION_RECLAIM`; noncausal current S/R evidence also waits. Role-reversal resistance created from broken support is treated as real resistance and is not exempted.

Breakout acceptance may pass only from causal role-reversal-support evidence produced by the existing S/R engine. Accepted retest/maturity yields `BREAKOUT_RETEST_ACCEPTED`. A shallow continuation may pass as `SHALLOW_BREAKOUT_HOLD_ACCEPTED` only after at least one completed bar holds above the role-reversal support; no deep-retest percentage is invented.

After an accepted breakout the S/R engine's recomputed nearest resistance and room remain authoritative, so room is measured to the next active resistance rather than the already-broken level.


## 2026-10-06 — S5 adaptive 15M/5M execution-readiness gate

Qualification now requires causal `entry_execution_readiness` after the active-resistance gate passes.

Default LONG semantics:

- `15M latest low = LL` -> `WAIT_15M_STRUCTURE_RESET`;
- `5M LH + LL` -> `WAIT_5M_BEARISH_STRUCTURE`, even if 15M/1H setup context is still bullish;
- `15M HL + 5M HH/HL` -> `EXECUTION_READY_NORMAL_RETEST`;
- causal breakout/reclaim acceptance + 15M EMA13 hold >=4 closed candles + 5M EMA13 acceptance + 5M HL or micro-high reclaim -> `EXECUTION_READY_SHALLOW_ACCEPTANCE`;
- bullish 5M structure event + 5M HL + EMA13 reclaim while 15M has not printed LL -> `EXECUTION_READY_REACCELERATION`;
- otherwise -> `WAIT_5M_RECLAIM_OR_HL` or `WAIT_15M_RECLAIM`.

Missing or noncausal execution evidence fails closed as `WAIT_EXECUTION_READINESS`. This gate is structure/timing only and intentionally excludes S6 momentum/flow inputs.


## 2026-10-06 — S6 momentum/flow fresh-entry gate

After S4 active-resistance and S5 execution-readiness pass, Qualification consumes `entry_momentum_flow_guard`.

Canonical states:

- `WAIT_COOLING`: 15M MACD histogram is negative and still deteriorating while 5M histogram is also negative. This is a two-timeframe cooling condition, not a single-cross rule.
- `WAIT_FLOW_RS_DETERIORATION`: momentum warning plus weak immediate spot flow plus deteriorating RS slope converge.
- `RELOAD_READY`: 5M histogram positive, 5M RSI slope recovering, 15M histogram slope turning up, and immediate flow is not weak.
- `MOMENTUM_FLOW_HEALTHY`: both 15M and 5M histograms non-negative without convergent flow+RS deterioration.
- `MIXED_CONFIRMATION_CAUTION`: evidence is mixed but does not meet a hard-WAIT combination; entry remains eligible if all prior canonical gates pass.

Weak immediate flow requires both below-baseline 1H rVol (`<1.0`) and seller-dominant 1H taker-buy ratio (`<0.5`). These are natural neutral boundaries, not optimization-fitted constants. Missing momentum evidence fails closed; OI/funding remain non-authoritative until same-cut impulse evidence is added and validated.

## Chat C source candidate, Phase-6 and S6 safeguards (2026-10-11)

PR #1069 adds exact-generation Phase-6 event evidence and fails closed
on missing observed EMA for S6 SHORT 15M/5M acceptance. It **does not**
relax canonical Qualification, 15M reset, anti-chase, structural risk,
resistance, liquidity, or READY authority. A research-only SWING 1H
primary/15M optional cohort can be preregistered manually from the
existing S6 runner, but mandatory canonical 15M remains until an
independent, no-lookahead holdout and explicit 15M closed-bar provenance
support a separately governed policy change. No automatic policy promotion.


## 2026-10-20 — P2-A original P6 qualification gate telemetry
The existing Phase-6 latest_summary may add p2a_qualification_gate_diagnostics, derived only from the already-built original P6 research registry. This audit-only field reports source ENTRYABLE_RESEARCH_CANDIDATE counts, qualification status, reason codes and source identity. It is NOT a new qualification decision, trading rank, structural stop authorization, canonical READY, target/exit promotion, BE execution route or Telegram instruction. Invalid source/model/authority verification produces SOURCE_UNVERIFIED. No new scheduler, market request, order, PAPER, BE or LIVE behavior. See docs/operations/SPOT_V4_P2A_PHASE6_BLOCKER_TELEMETRY_20261020.md.


## 2026-10-28 — R1 active-generation executable anti-chase repair

Final Qualification now fails closed when an already-active frozen Generation has moved materially away from its immutable candidate entry before READY.

The repair reuses the existing Phase-4 re-entry premium boundary rather than introducing a second threshold:

```text
REENTRY_PREMIUM_WATCH_PCT = 3.0
```

For an exact current Phase-5 entry candidate, M19 requires:

```text
candidate_entry_reference
+ current entry_reference_observed
+ entry_drift_pct_from_origin
```

and records `ACTIVE_GENERATION_EXECUTION_REBASE_V1`.

If current LONG price drift from the frozen origin is at or above the existing 3% rebase boundary:

```text
qualification_status = WAIT_ANTI_CHASE
reason                = EXECUTION_ENTRY_DRIFT_REBASE_REQUIRED
```

Missing current drift evidence also fails closed as `EXECUTION_ENTRY_DRIFT_EVIDENCE_MISSING`.

This closes the prior evaluability gap where Phase 4 could leave an active generation with `anti_chase=NOT_EVALUATED`, Phase 5 could remain ENTRYABLE, and M19 could qualify the stale frozen origin after a 3%+ expansion. The repair does not mutate the frozen plan, widen a stop, synthesize a new entry, or infer a fresh generation. A valid rebase/requalification must arrive through the existing upstream generation lifecycle.

Signal Dev PAPER retains an independent first-actionable-price safety check. Admission/fill at >=3% premium to the immutable entry is rejected as `EXECUTION_ENTRY_DRIFT_REBASE_REQUIRED`; target-consumed and stop-breached reasons retain precedence. PAPER also records planned-vs-effective edge/risk/RR degradation for audit without restoring retired global 4%/2R target floors.

The 2026-10-22 dynamic structural-target policy remains unchanged: causal structural price lines own TP levels. R1 is a stale-entry/rebase safety rule, not a fixed reward-distance target rule.
