# Spot V4 Weekly Macro — Weekend Inventory Hardening V1

Status: FIX PLAN + SOURCE HARDENING / DOCUMENTATION

Date: 2026-10-04

## Incident

The first real M9D canary source packet for week 2026-10-05/2026-10-11
reported:

```text
weekend_blocking_gate.blocking_event_count = 0
weekend_blocking_gate.status               = READY_FOR_REASONING
```

but no explicit weekend-event inventory had been supplied.

That allowed an omitted weekend inventory to be interpreted as a verified
empty inventory. The result was a valid frozen canary baseline that did not
contain the 2026-10-04 OPEC+ weekend catalyst.

This is a source-completeness bug, not a reason to rewrite the frozen baseline.

## Correct rule

```text
weekend inventory omitted
!=
verified no weekend events
```

Required semantics:

```text
weekend_events = None
→ inventory_status = UNVERIFIED
→ WAIT_SOURCE before deadline
→ never READY_FOR_REASONING

weekend_events = []
→ inventory_status = VERIFIED
→ explicit verified-none inventory
→ READY_FOR_REASONING if all other gates pass

blocking event present + official result unavailable
→ WAIT_SOURCE

blocking event present + official result verified
→ READY_FOR_REASONING
```

At deadline, the existing configured policy remains authoritative:

```text
FAIL_CLOSED_NO_BASELINE
or
PUBLISH_PARTIAL_WITH_WAIT_OFFICIAL
```

No result may be inferred.

## Current W41 canary handling

Frozen baseline:

```text
baseline_id = MW-2026-W41-CANARY-v1
week_id     = 2026-10-05/2026-10-11
```

must remain immutable.

Do not:
- edit the baseline body;
- republish a conflicting second baseline for the same week;
- treat Reuters/source reporting before the meeting as an official OPEC result;
- silently backfill OPEC into the original source cutoff.

The current canary must remain acceptance-pending until the weekend catalyst is
reconciled causally.

Correct W41 recovery path:

```text
OPEC+ official result becomes available
→ verify official source
→ capture oil / US2Y / US10Y / DXY / BTC reaction causally
→ baseline reaches valid_from
→ M4 creates a real macro_context_id
→ publish M7 REVISION_1 if the OPEC evidence changes or qualifies the path
→ keep baseline immutable
→ only then close the W41 canary acceptance record
```

If the official result remains unavailable:

```text
WAIT_OFFICIAL
→ macro context may remain observational/degraded
→ no fabricated revision
→ BS core continues
```

## Code hardening

M9B now distinguishes:
- omitted inventory;
- explicitly verified empty inventory;
- blocking inventory with unresolved official result;
- blocking inventory with verified official result.

The CLI no longer converts an omitted weekend-events file to an empty list.

The source packet records:

```text
inventory_verified
inventory_status
WEEKEND_EVENT_INVENTORY_UNVERIFIED
```

so omission cannot silently become READY.

## Authority boundary

Unchanged:

```text
decision_authority = NONE
ready_effect       = NONE
execution_effect   = NONE

READY_MUTATION              = NO
PAPER_MUTATION              = NO
CANONICAL_TELEGRAM_MUTATION = NO
BE_MUTATION                 = NO
LIVE_ORDER_CHANGE           = NO
```

## Acceptance

Required tests:

```text
omitted weekend inventory → WAIT_SOURCE
explicit [] inventory → VERIFIED + READY when other gates pass
unresolved OPEC-style blocker → WAIT_SOURCE
deadline fail-closed policy preserved
deadline explicit partial policy preserved
no Binance collector change
no trading-authority change
```

## Recovery-path executability fix — 2026-10-05

Audit after the first W41 canary identified a second-order recovery gap:
standard M2 build_event_state() correctly rejects events not already present
in frozen M1. That made the documented omitted-weekend-event recovery path
non-executable without bypassing M2 validation.

The fix adds a reconciliation-only M2 builder and CLI input. It does not change
the frozen W41 baseline or relax normal M2 event validation.

For W41 OPEC reconciliation, the official OPEC source may now be recorded as a
new immutable M2 event state bound to the existing baseline using the first time
the official result is actually observed by the system. Subsequent M3 reaction
evidence remains causal and M7 remains conservative.

The W41 canary still MUST NOT be closed until required reaction evidence is
available. If transmission markets are closed, the correct state is
WAIT_REACTION_MARKET_OPEN, not a fabricated revision.


## W41 OPEC official reconciliation event — production evidence

Exact recovery capability deploy:

DEPLOY_SHA=03b3371766b4135a5f1863066fadd3922a09b161
TARGETED_M2_M3_M4_M7_M9D_TESTS=82/82_PASS
RUNTIME_PARITY=2/2_PASS
SERVICE_RESTART=NO
NEW_SERVICE=NO
NEW_TIMER=NO

Official OPEC reconciliation state:

event_id=WKND-OPEC-2026-10-04
event_state_id=MES-d87e6bff216be48071c6e666
lifecycle=OFFICIAL_ACTUAL
actual_status=OFFICIAL_VERIFIED
official_first_observed_at=2026-10-04T18:50:38Z
actual=MAINTAIN_SEPTEMBER_2026_REQUIRED_PRODUCTION_FOR_NOVEMBER_2026
reconciliation_only=true
reconciliation_reason=OMITTED_WEEKEND_INVENTORY
time_basis=FIRST_OFFICIAL_OBSERVED_AT

The frozen baseline remains unchanged. The result records what the official
publisher actually announced and does not infer a directional BTC surprise.

M3_REACTION_STATUS=WAIT_REACTION_MARKET_OPEN
M7_REVISION_STATUS=NOT_EVALUATED_UNTIL_CAUSAL_REACTION
M9D_CANARY_CLOSEOUT=WAIT_REACTION_MARKET_OPEN

The next step is causal post-open transmission evidence. No revision or canary
closeout may be fabricated before that evidence exists.
