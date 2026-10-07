# SPOT V4 — Final Qualification Research V1

Status: **COMPLETE / DEPLOYED SHADOW-ONLY / RESEARCH AUTHORITY ONLY**

## Source and deployment

- Implementation PR: #207
- Namespace isolation fix: #208
- Scheduler hook fix: #209
- Exact deployed source SHA: `e51b7acf3e493f8829d118a45b017b2682a6246d`
- Runtime state root: `research/spot_v4_unified_final_qualification_v1`
- Legacy state root preserved: `research/spot_v4_final_qualification_v1`

Phase 6 consumes `SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1` and evaluates whether the exact opportunity/generation has sufficient causal evidence to proceed to Phase 7.

It does not create targets, canonical READY, Paper signals, Telegram messages, BE intents, or exchange orders.

## Final pipeline position

```text
PHASE 1 — UNIFIED OPPORTUNITY
        ↓
PHASE 2 — UNIFIED MARKET CONTEXT
        ↓
PHASE 3 — UNIFIED INVALIDATION
        ↓
PHASE 4 — GENERATION / REQUALIFICATION
        ↓
PHASE 5 — FINAL ENTRY POLICY
        ↓
PHASE 6 — FINAL QUALIFICATION RESEARCH V1
        ↓
PHASE 7 — FINAL TARGET / EXIT PLAN
        ↓
PHASE 8 — CANONICAL BS PLAN / READY
```

## Qualification states

Phase 6 can emit:

- `WAIT_ENTRY_POLICY`
- `OBSERVE_PRE_ACTIVATION_ENTRY_CANDIDATE`
- `WAIT_MARKET_CONTEXT`
- `WAIT_STRATEGY_PROFILE_EVIDENCE`
- `WAIT_FRESHNESS`
- `WAIT_ROOM`
- `WAIT_RISK_POLICY`
- `WAIT_ANTI_CHASE`
- `WAIT_OWNER_CONFLICT`
- `WAIT_LIQUIDITY`
- `REJECT_RESEARCH_CANDIDATE`
- `QUALIFIED_RESEARCH_CANDIDATE`

## Exact identity invariant

Strategy/profile evidence is accepted only by exact:

```text
opportunity_id + generation_id
```

A symbol-only strategy/profile join is forbidden.

The Phase 1–5 spine does not yet expose a complete immutable lane/strategy/profile identity for every generation. Runtime lineage audit found that current Unified Generation IDs cannot safely be joined to legacy Strategy Matrix / Rise Profile evidence by identity.

Therefore missing exact strategy/profile evidence is:

```text
WAIT_STRATEGY_PROFILE_EVIDENCE
```

not an inferred strategy.

## Entry / market / room / risk gates

A research candidate may qualify only when:

1. Phase 5 status is `ENTRYABLE_RESEARCH_CANDIDATE`.
2. Generation starts at or after the Phase 6 activation watermark.
3. Phase 2 market context is causal, complete, and exact-`market_context_id`.
4. Lane / strategy / profile evidence is exact-generation scoped.
5. Market-context compatibility is confirmed.
6. Point-in-time room evidence is present and room is at least 4%.
7. Generation risk is valid and inside the strategy/profile-specific risk policy.
8. Anti-chase has no unresolved rebase requirement.
9. No active canonical symbol owner conflict exists.
10. Binance Spot public telemetry shows the symbol is tradable and best bid/ask is valid.

The 4% room check is a minimum tradable-edge gate, not a fixed TP.

No automatic stop widening is allowed.

## Binance boundary

Phase 6 reads only public Spot executability telemetry needed for research:

- symbol trading status;
- Spot trading permission;
- best bid / best ask;
- bid / ask quantity;
- 24h quote volume;
- descriptive spread.

Exchange filters, order rounding, notional sizing, and order construction remain BE responsibilities.

## No-retroactive qualification

Activation watermark:

```text
2026-09-22T07:50:29.476790Z
```

Any Phase 5 generation created before that watermark is observation-only and cannot be retroactively qualified by Phase 6.

## Validation

```text
Phase 1–6 targeted regression = 66/66 PASS
Python compile                = PASS

Runtime blob parity:
module         37e22526d31b2c8f48a94a1a5acb600267908e84
runner         943615889ffcd4fb9fa36bf45639b4ce193d04f8
scheduler hook 6db38e04a2d19548eff467602a43ca0710e312db

PARITY = PASS 3/3
```

## Runtime namespace incident and resolution

The first deployment used `research/spot_v4_final_qualification_v1`, which was already owned by a legacy Wave-1 qualification observer from September 14.

The collision was detected before closeout.

Resolution:

1. Phase 6 state moved to `research/spot_v4_unified_final_qualification_v1`.
2. Only files positively identified as Phase-6 artifacts were removed from the legacy directory.
3. Legacy `observer.py`, legacy receipt, backups, and scheduler logs were preserved.
4. The legacy observer naturally recreated its own `latest.json` with model `SPOT_V4_FINAL_QUALIFICATION_V1`.
5. Scheduler hook regression now asserts both the real runner filename and the isolated Phase-6 state root.

## Natural scheduler acceptance

Existing timer only:

```text
spot-v4-strategy-matrix-shadow-v1.timer
```

No new timer/systemd unit was created.

First accepted isolated cycle:

```text
evaluated_at          = 2026-09-22T07:50:29.476790Z
activation_watermark  = 2026-09-22T07:50:29.476790Z
opportunities         = 70
events emitted        = 70 initializations
```

Second accepted timer cycle:

```text
evaluated_at          = 2026-09-22T07:55:36.790633Z
activation_watermark  = 2026-09-22T07:50:29.476790Z
opportunities         = 70
events emitted        = 1 genuine state change
```

A subsequent scheduler invocation at `2026-09-22T07:56:27.882927Z` preserved the same watermark and emitted:

```text
events_emitted = 0
```

This is the final proof that identical/stable state does not reinitialize Phase 6.

Frozen event ledger:

```text
FINAL_QUALIFICATION_INITIALIZED   = 70
FINAL_QUALIFICATION_STATE_CHANGED = 1
UNKNOWN_EVENT                     = 0
NON_NONE_EXECUTION_EFFECT         = 0
```

## Safety boundary

```text
DECISION_AUTHORITY=RESEARCH_ONLY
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

TARGETS_EXIT=DEFER_PHASE7
CANONICAL_READY=DEFER_PHASE8
```

Phase 6 is complete. The next phase is **Phase 7 — Final Target / Exit Plan V1**.


## Exact-generation evidence producer closure — 2026-09-22

The missing `SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1` producer is now supplied
by a dedicated research-only component.

The producer runs after Phase 5 and before Phase 6 on the existing Strategy
Matrix scheduler.

It creates evidence only for current Phase-5
`ENTRYABLE_RESEARCH_CANDIDATE` rows and binds each row by:

```text
opportunity_id + generation_id + market_context_id
```

No symbol-only join is used.

The producer recomputes Strategy Matrix and profile hypotheses from closed
Binance Spot candles bounded by the exact Phase-2 market timestamp. It does not
consume MFE/MAE/TP/SL outcomes or raw post-discovery `peak_move_pct`.

The current research-reviewable matrix coverage includes the 11 cells with
complete causal rules. The three under-specified reversal cells remain
fail-closed. This is research evidence coverage, not canonical Lane/Strategy
promotion.

A pre-deploy live-state dry-run using the real Phase-6 activation watermark
showed that the infrastructure blocker was removed: exact evidence was verified
for two current generations. Both were subsequently held by the normal Phase-6
room gate rather than being forced through qualification.

Detailed contract:

`docs/research/SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1.md`

## Research-sector dependency policy — 2026-09-22

Phase 6 no longer treats unpromoted research sectors as hard decision
dependencies.

Decision rule:

```text
CANONICAL / CORE requirement
→ may WAIT / REJECT

RESEARCH / EXPERIMENTAL sector
→ annotation only
→ missing/stale/unverified research does not block qualification
→ exact identity is still required before any annotation is attached
```

Current research-only annotations include:

- Strategy Matrix lane / strategy;
- profile classification;
- lane-specific research risk cap;
- current 4H-high room proxy.

The above fields are not copied into canonical lane/strategy/profile ownership
and are not used to decide qualification.

Phase 6 continues to require:

- Phase-5 ENTRYABLE exact generation;
- post-activation generation;
- causal Phase-2 market-context identity;
- anti-chase pass;
- positive structural generation risk from Phase 5;
- no active canonical symbol-owner conflict;
- current public Spot trading status and valid best bid/ask.

Room/resistance research is retained as telemetry only until a dedicated sector
is explicitly promoted. The user minimum-return contract is enforced downstream
by Phase 7 as TP1 >= max(4%, 2R).

Output schema is 1.1.0 and adds:

```text
research_annotations
research_dependency_used_for_decision = false
```

Symbol-only joins, future/outcome evidence, and retrospective research backfill
remain forbidden.


## Exact Lane evidence phase-handoff contract — schema 1.10.0 — 2026-10-07

The historical `opportunity_id + generation_id` evidence index remains an
internal lookup key only. It is **not sufficient** to authorize the current
canonical Lane handoff.

Current Final Qualification now requires an exact envelope match between the
Phase-5 row and the Lane evidence on:

```text
opportunity_id
generation_id
market_context_id
entry_policy_id
symbol
side
```

A mismatch fails closed as:

```text
WAIT_LANE_EVIDENCE
CANONICAL_LANE_EVIDENCE_EXACT_BINDING_MISMATCH
```

with the mismatched fields recorded in
`lane_evidence_binding_mismatches`.

This is distinct from the generation identity freeze in
`SPOT_V4_FINAL_QUALIFICATION_EVIDENCE_V1`.

The freeze intentionally preserves the first verified Lane for a still-active
generation across normal Market Context refreshes. Since Market Context IDs are
cycle-scoped, the freeze archive remains bound by generation/entry/symbol/side
while the **fresh evidence envelope** carries the current `market_context_id`.

Therefore:

```text
identity_source_market_context_id may be older
current evidence.market_context_id must match current Phase-5 market_context_id
```

This closes stale/manual Phase-6 handoff without breaking valid same-generation
Lane continuity.

Validation:

```text
focused Evidence + Final Qualification = 74/74 PASS
broader candidate suite = 196 PASS / 3 baseline failures
current main baseline = 186 PASS / the same 3 failures
differential novel failures = 0
```

No strategy/profile promotion, threshold change, Target/Exit change, READY
authority change, Paper/Telegram/BE mutation, or LIVE-order change is included.


## Core false-WAIT audit — 2026-10-07

Session 5 re-audited every Phase-6 blocker after the Lane/Profile decoupling and
exact-handoff repairs.

Verdict:

```text
NEW_CORE_FALSE_WAIT_FOUND=NO
NEW_PRODUCTION_CODE_CHANGE=NO
THRESHOLD_CHANGE=NO
AUTHORITY_CHANGE=NO
```

Validated blocker families remain:

```text
Phase5 non-entryable
market-context integrity
canonical Lane evidence
anti-chase
lane-aware execution invalidation
support-safe invalidation
MEDIUM/SWING thesis invalidation
active / role-reversal resistance
15M/5M execution readiness
fresh-entry momentum/flow deterioration
risk geometry
single-symbol owner arbitration
current Spot executability
```

Important authority clarification:

```text
Phase6 room proxy = RESEARCH_ANNOTATION_ONLY
used_for_decision = false
minimum target feasibility = Phase7 responsibility
```

Therefore Session 5 does not restore the retired Phase-6 room hard gate.

Read-only candidate dry-run against natural runtime state, using Evidence 1.6.0
and Final Qualification 1.10.0, found three current ENTRYABLE rows. ACMUSDT,
BARUSDT and INJUSDT all had no reviewable Arbitrator-V2 Lane owner and therefore
remained `WAIT_LANE_EVIDENCE`. No Lane was guessed.

Focused core regression:

```text
PR955 candidate = 152/152 PASS
current-main baseline = 142/142 PASS
```

The extra candidate controls are the Session-3/4 exact identity and authority
tests. No Session-5 source behavior was changed.
