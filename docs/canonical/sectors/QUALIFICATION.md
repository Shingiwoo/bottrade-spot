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
