# SPOT V4 — Final Qualification Evidence V1

Status: **RESEARCH EVIDENCE PRODUCER / NO DECISION AUTHORITY**

## Purpose

Phase 6 Final Qualification has always required exact generation-scoped
strategy/profile/room/risk evidence:

```text
opportunity_id + generation_id
```

The Phase 6 runner already expected:

```text
research/spot_v4_final_qualification_inputs_v1/latest.json
model = SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1
```

but no producer owned that contract. As a result, valid Phase-5 entryable
generations could remain indefinitely at:

```text
WAIT_STRATEGY_PROFILE_EVIDENCE
```

This component closes that missing producer path. It does not weaken the
Phase-6 fail-closed contract.

## Pipeline position

```text
Phase 5 — FINAL ENTRY POLICY
        ↓
FINAL QUALIFICATION EVIDENCE V1
        ↓
Phase 6 — FINAL QUALIFICATION
        ↓
Phase 7 — TARGET / EXIT
        ↓
Phase 8 — CANONICAL_PENDING BS PLAN
```

No new timer is added. The producer runs inside the existing Strategy Matrix
scheduler after Phase 5 and before Phase 6.

## Exact identity

Evidence is generated only for the current Phase-5
`ENTRYABLE_RESEARCH_CANDIDATE` identities.

The binding is:

```text
opportunity_id
+
generation_id
+
market_context_id
```

Symbol-only strategy/profile joins remain forbidden.

## Point-in-time feature construction

For each exact generation, the producer reads Binance Spot closed candles
bounded by the exact Phase-2 `market_data_as_of` timestamp:

```text
5m  = 100 closed candles
15m = 60 closed candles
```

It recomputes current causal Strategy Matrix inputs including:

- EMA13 hold counts;
- above/below EMA13 state;
- distance to EMA13;
- location versus current 1h/4h high;
- simple 5m higher-low proxy;
- Phase-2 coin-vs-BTC relative strength;
- Phase-2 BTC / USDT.D market context.

Any candle close timestamp after the Phase-2 boundary causes fail-closed
evidence.

## Strategy reviewability

This producer does not turn Strategy Matrix research into canonical
Lane/Strategy authority.

For Phase-6 research qualification, matrix cells with an already-complete
causal rule are reviewable:

```text
FAST
- BREAKOUT
- PULLBACK
- MOMENTUM

MEDIUM
- BREAKOUT
- PULLBACK
- MOMENTUM
- TREND_FOLLOWING

SWING
- BREAKOUT
- PULLBACK
- MOMENTUM
- TREND_FOLLOWING
```

The currently under-specified reversal cells remain fail-closed:

```text
FAST_REVERSAL_EXHAUSTION
MEDIUM_REVERSAL_EXHAUSTION
SWING_REVERSAL_RECLAIM
```

Research-reviewable does not mean canonical promotion.

## Research owner resolution

Multiple compatible expansion/continuation matches may be reduced by a frozen,
outcome-blind static priority.

A mixed family involving an incompatible research thesis remains fail-closed.
The producer never searches historical outcome to select a winner.

## Profile evidence

The producer uses a Git-tracked point-in-time Strategy-Matrix profile
hypothesis contract:

```text
FAST_EXPLOSIVE
PULLBACK_EXPANSION
CONTINUATION_TREND
SWING_EXPANSION
MAJOR_MOVER_CANDIDATE
NO_EDGE_UNCLASSIFIED
```

`NO_EDGE_UNCLASSIFIED` is not accepted as verified Phase-6 profile evidence.

Profile evidence remains research-only. Canonical Profile authority is still
unchanged.

## Market-context compatibility

The research compatibility gate is fail-closed when:

- Phase-2 context is incomplete/non-causal;
- BTC is in `STRESS`;
- Phase-2 macro regime reports rising USDT.D.

An incompatible context can still have exact identity evidence, but Phase 6
will keep it at a market-context WAIT state.

## Room evidence

Room is computed from Phase-2 current causal market context:

```text
room_pct = distance to current 4h high
```

This is source-neutral and does not reuse Fresh Rotation 30d room as the final
Phase-6 room decision.

Phase 6 continues to require:

```text
room_pct >= 4%
```

A generation with valid strategy/profile evidence but insufficient room becomes
`WAIT_ROOM`.

## Risk evidence

The producer carries research structural-risk ceilings by lane:

```text
FAST   <= 2.5%
MEDIUM <= 3.5%
SWING  <= 5.0%
```

These values are Phase-6 research qualification evidence only. They do not
change BE sizing, leverage, exchange filters, or live execution.

## Outcome / future-data boundary

The evidence producer does not consume:

- MFE;
- MAE;
- TP/SL outcome;
- `peak_move_pct`;
- post-decision settlement;
- future candles.

Runtime contract:

```text
future_source_read = false
outcome_source_read = false
retrospective_join = false
symbol_only_join = false
```

## Pre-deploy validation

```text
Python compile = PASS
Phase 1–8 targeted regression + evidence producer = 114/114 PASS
Phase-6 evidence targeted tests = 12/12 PASS
```

A read-only live-state dry-run using the real Phase-6 activation watermark
produced:

```text
entryable candidates        = 7
identity evidence verified  = 2
WAIT_STRATEGY_PROFILE       = 5
```

The two verified identities did not become QUALIFIED because actual current
room was insufficient:

```text
KATUSDT    -> WAIT_ROOM (~1.37%)
RENDERUSDT -> WAIT_ROOM (~0.92%)
```

This is the intended result: the missing-evidence blocker is removed without
manufacturing a trade.

## Safety

```text
DECISION_AUTHORITY=RESEARCH_EVIDENCE_ONLY
EXECUTION_EFFECT=NONE
SHADOW_ONLY=YES

STRATEGY_MUTATION=NO
ENTRY_MUTATION=NO
INVALIDATION_MUTATION=NO
TARGET_MUTATION=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```


## Generation-scoped identity freeze hardening

Natural evidence cycles exposed a moving-identity risk: the same active generation could match a reviewable Strategy Matrix cell on one 5-minute cycle and fall back to `NO_REVIEWABLE_MATCH` on the next cycle solely because new closed candles changed the current Matrix facts.

That is not acceptable for generation identity.

The hardening contract is:

```text
first exact-generation VERIFIED evidence
→ freeze lane
→ freeze strategy_id
→ freeze profile_id
→ freeze primary_cell
→ freeze supporting matched/reviewable cells
→ freeze strategy/profile facts snapshot
```

For the same exact generation, later cycles may still refresh:

```text
market_context_compatible
room_pct / room gate
current feature-integrity status
evidence freshness timestamp
```

They may not rewrite the already-frozen strategy/profile identity.

The binding used to reuse frozen identity is strict:

```text
opportunity_id
generation_id
entry_policy_id
symbol
side
```

Any mismatch fails closed as `FROZEN_IDENTITY_BINDING_MISMATCH`.

A live-state smoke against prior natural evidence verified that the previously verified BANANAS31USDT and ZILUSDT generation identities remained unchanged while room continued to refresh. The repeat emitted zero evidence events.

Post-hardening regression:

```text
Phase 1–8 targeted regression + evidence producer = 116/116 PASS
evidence targeted tests = 14/14 PASS
```

## Phase 8 prerequisite repair: identity retention — 2026-09-22

The original identity-freeze patch only consulted the preceding cycle's
verified `contexts`. Reproduction found that a temporary Phase-5
`WAIT_RETEST`, missing market context, or invalid/future feature candle
discarded that snapshot. The same generation could lose or replace its first
verified identity on recovery. A binding mismatch also failed closed for only
one cycle before the original binding was forgotten.

Schema 1.1.0 adds `frozen_identities`, separate from current qualifying
`contexts`. It retains the first verified snapshot for each exact
opportunity+generation still present in Phase 5, including WAIT rows. The
strict entry-policy/symbol/side binding is checked on every reuse. Current
feature integrity, room and market compatibility continue to refresh; an
archive entry cannot itself qualify a waiting or invalid generation.

The archive is bounded by the current Phase-5 generation registry. Removed or
replaced generations are pruned. Migration seeds only currently verified
1.0.0 contexts; already lost snapshots are not reconstructed from events or
historical data. First snapshots are deep-copied to avoid alias mutation.

Validation:
- Before repair: 6 new regression cases failed; 12 existing module tests passed.
- After repair: evidence module and runner 20/20 PASS.
- Phase 1–8 targeted suite (13 files): 126/126 PASS.
- Existing NumPy timedelta deprecation warnings remain in unrelated fixtures.

No trading thresholds or canonical authority change. Phase 8C continues to
require a natural post-activation complete plan and a stable repeat cycle.
This fix is not a claim that WAIT_ROOM or WAIT_STRATEGY_PROFILE must disappear.

Binance documentation checked 2026-09-22:
- https://developers.binance.com/en/docs/products/spot/filters
- https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market

The fix changes persistence only; closed-candle boundaries and tick-size
normalization remain owned by their existing components.


## Canonical Lane / unpromoted Profile decoupling — schema 1.6.0 — 2026-10-07

PR #266 promoted the exact-generation Lane produced by the frozen
Strategy-Matrix / Arbitrator-V2 chain, but did not promote Strategy or Profile.

A later authority audit found one stale coupling in this evidence producer:
after the owner had already resolved a valid Lane, an unclassified Profile
(`NO_EDGE_UNCLASSIFIED` / `DATA_INCOMPLETE`) could still return
`WAIT_STRATEGY_PROFILE`. Final Qualification then observed no verified Lane
evidence and returned `WAIT_LANE_EVIDENCE`.

Schema 1.6.0 removes only that Profile hard dependency.

```text
owner unresolved / NO_REVIEWABLE_MATCH
-> Lane unresolved
-> fail closed
-> unchanged

owner resolves FAST|MEDIUM|SWING
+ lane-native compatibility PASS
+ exact identity valid
+ Profile unresolved
-> Lane remains verified
-> strategy_profile_status = UNRESOLVED_RESEARCH
-> Profile remains annotation-only
```

A resolved Profile is recorded as:

```text
strategy_profile_status = RESOLVED_RESEARCH
```

This does not promote `strategy_id` or `profile_id` into canonical decision
authority. Final Qualification still consumes only the promoted Lane from this
annotation object; Strategy/Profile remain `used_for_decision=false`.

The previous statement that `NO_EDGE_UNCLASSIFIED` is not accepted as verified
Phase-6 **profile** evidence remains true as a research-quality statement, but it
no longer invalidates an already-resolved canonical Lane.

Validation for this repair:

```text
Python compile = PASS
focused evidence + qualification tests = 69/69 PASS
broader candidate regression = 191 PASS / 3 baseline failures
exact main baseline = 186 PASS / the same 3 failures
differential novel failures = 0
```

The three baseline failures are the already-known Phase-7 target-count fixture
mismatches recorded by PR #916 S6. No target/exit code is changed here.

Safety remains:

```text
LANE_GUESSING=FORBIDDEN
STRATEGY_PROMOTION=NO
PROFILE_PROMOTION=NO
SYMBOL_ONLY_JOIN=FORBIDDEN
FUTURE_READ=FORBIDDEN
OUTCOME_READ=FORBIDDEN
ENTRY_THRESHOLD_CHANGE=NO
TARGET_EXIT_CHANGE=NO
READY_OWNER_CHANGE=NO
PAPER_CHANGE=NO
BE_CHANGE=NO
LIVE_ORDER_CHANGE=NO
```
