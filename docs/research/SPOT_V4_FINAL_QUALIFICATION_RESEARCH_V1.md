# SPOT V4 — Final Qualification Research V1

Status: **DEPLOYED / SHADOW-ONLY / RESEARCH AUTHORITY ONLY**

Implementation source:

```text
PR #207
DEPLOYED_SOURCE_SHA = 305d5ff280d4f123fccd7309bc7d6bccec9212c0
```

Activation watermark from the first natural scheduler cycle:

```text
2026-09-22T06:50:37.561436Z
```

## Purpose

Phase 6 consumes `SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1` and decides whether the exact opportunity/generation has sufficient causal evidence to continue to Phase 7.

Phase 6 does **not** create targets, canonical READY, paper signals, Telegram messages, BE intents, or exchange orders.

```text
PHASE 5 — FINAL ENTRY POLICY
        ↓
PHASE 6 — FINAL QUALIFICATION RESEARCH V1
        │
        ├─ WAIT_ENTRY_POLICY
        ├─ OBSERVE_PRE_ACTIVATION_ENTRY_CANDIDATE
        ├─ WAIT_MARKET_CONTEXT
        ├─ WAIT_STRATEGY_PROFILE_EVIDENCE
        ├─ WAIT_FRESHNESS
        ├─ WAIT_ROOM
        ├─ WAIT_RISK_POLICY
        ├─ WAIT_ANTI_CHASE
        ├─ WAIT_OWNER_CONFLICT
        ├─ WAIT_LIQUIDITY
        ├─ REJECT_RESEARCH_CANDIDATE
        └─ QUALIFIED_RESEARCH_CANDIDATE
        ↓
PHASE 7 — TARGET / EXIT PLAN
```

## Qualification contract

A candidate can become `QUALIFIED_RESEARCH_CANDIDATE` only when all of the following are true:

1. Phase 5 state is `ENTRYABLE_RESEARCH_CANDIDATE`.
2. The generation started after the Phase 6 activation watermark.
3. The linked Phase 2 market context is complete, causal, and has the exact `market_context_id`.
4. Lane, strategy, and profile evidence is identity-scoped to the exact `opportunity_id + generation_id`.
5. Market-context compatibility has been explicitly confirmed by that identity-scoped evidence.
6. Point-in-time room evidence is present and room is at least 4%.
7. Generation risk is positive and does not exceed the strategy/profile-specific risk limit supplied by identity-scoped evidence.
8. Phase 4/5 anti-chase has no unresolved `CHASE_PREMIUM_WITHOUT_REBASE`.
9. No active canonical symbol owner exists.
10. Binance Spot public market telemetry shows the symbol is trading, Spot-enabled, and has a valid best bid/ask.

Exchange order filters, rounding, notional sizing and order construction remain BE concerns. Phase 6 observes public executability only.

## Identity rule

The most important Phase 6 invariant is:

```text
STRATEGY / PROFILE JOIN
= EXACT opportunity_id + generation_id

SYMBOL-ONLY JOIN
= FORBIDDEN
```

The current Phase 1–5 spine does not yet carry an exact lane/strategy/profile identity that can be safely joined to legacy Strategy Matrix / Rise Profile outputs. Runtime audit also found no exact current scheduler generation ID in those legacy evidence stores.

Therefore Phase 6 explicitly fails closed:

```text
missing exact strategy/profile evidence
→ WAIT_STRATEGY_PROFILE_EVIDENCE
```

It must not guess a strategy from symbol, current outcome, later matrix state, or a retrospective match.

## Room semantics

`MIN_ROOM_PCT = 4.0` is the minimum tradable edge benchmark, not a fixed TP.

Phase 6 can record causal descriptive proxies to prior 1H/4H highs, but these proxies cannot replace identity-scoped room evidence. Dynamic target geometry remains Phase 7.

## Risk semantics

Phase 6 does not install one universal risk ceiling.

It compares Phase 5's frozen generation risk against an identity-scoped `risk_max_pct` supplied by the lane/strategy/profile evidence contract.

This preserves the existing rule:

```text
STOP_WIDENING = FORBIDDEN
```

A failed risk check waits; Phase 6 does not move the stop.

## Liquidity / executability semantics

Phase 6 uses the existing read-only Binance Spot client for current public telemetry:

- exchange status;
- Spot trading permission;
- best bid;
- best ask;
- bid/ask quantity;
- 24h quote volume;
- descriptive spread.

No hard spread threshold was introduced because this cohort has not established one.

Price/quantity filters, notional constraints, sizing and exchange order mechanics remain deferred to BE.

## Activation / no-retroactive rule

Any Phase 5 entry candidate whose generation started before:

```text
2026-09-22T06:50:37.561436Z
```

is classified:

```text
OBSERVE_PRE_ACTIVATION_ENTRY_CANDIDATE
```

It cannot be retroactively qualified by the deployment of Phase 6.

## Regression

Staged exact-Git regression:

```text
Phase 1 → Phase 6 targeted tests = 64 / 64 PASS
Phase 6 tests                  = 18 / 18 PASS
Python compile                 = PASS
```

Runtime source/blob parity:

```text
Phase 6 module
37e22526d31b2c8f48a94a1a5acb600267908e84

Phase 6 runner
bd0ca697db40ad93bd91bc3d5795f3820c8c3c06

Strategy Matrix scheduler hook
eff918bd24c8a5d7a39cc551c3d8a294fd8abffd

PARITY = PASS 3/3
```

## First natural scheduler acceptance

Existing scheduler only:

```text
spot-v4-strategy-matrix-shadow-v1.timer
```

No Phase-6-specific timer was created.

Natural cycle:

```text
START = 2026-09-22T06:50:09Z
EXIT  = 2026-09-22T06:50:37Z
Result         = success
ExecMainStatus = 0
```

Phase 1–6 each preserved 70 opportunities.

Phase 6 output:

```text
OPPORTUNITIES = 70
QUALIFIED_RESEARCH_CANDIDATE = 0

OBSERVE_PRE_ACTIVATION_ENTRY_CANDIDATE = 4
WAIT_ENTRY_POLICY                      = 66
```

The four entryable Phase 5 candidates were deliberately observation-only because they predated the Phase 6 activation watermark.

Initial Phase 6 event ledger:

```text
FINAL_QUALIFICATION_INITIALIZED = 70
UNKNOWN_EVENT                   = 0
NON_NONE_EXECUTION_EFFECT       = 0
```

## Safety

```text
DECISION_AUTHORITY=RESEARCH_ONLY
EXECUTION_EFFECT=NONE
SHADOW_ONLY=YES

OPPORTUNITY_MUTATION=NO
MARKET_CONTEXT_MUTATION=NO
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

## Boundary after Phase 6

Phase 6 implementation is complete. Forward qualification must remain fail-closed until an exact identity-scoped strategy/profile evidence producer is available for a post-activation generation.

That is an evidence availability condition, not permission to use a symbol-only fallback.

The next architectural phase remains **Phase 7 — Final Target / Exit Plan V1**, which may only build target/exit plans for `QUALIFIED_RESEARCH_CANDIDATE` rows.
