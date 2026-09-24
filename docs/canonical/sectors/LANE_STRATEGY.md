# Lane + Strategy Contract

VERSION: **1.1.0**

PRE-CUTOVER LEGACY OWNER: `current V4 RC1 paper strategy/routing path`
UNIFIED BS LANE OWNER: `SPOT_V4_CANONICAL_BS_PLAN_READY_V1` adopting exact Phase-6 generation Lane evidence
UNIFIED BS STRATEGY VALUE: **UNPROMOTED / explicit null**

INPUT: opportunity + market context + causal structural evidence.

OUTPUT:
- canonical Lane: one of `FAST|MEDIUM|SWING` for the exact generation;
- Strategy: explicit `null` until a separate Strategy promotion.

MAY NOT: invent profile identity, choose exchange sizing, or let Telegram override the decision.

## Canonical Lane promotion — 2026-09-24

Lane is promoted independently from Strategy/Profile.

The source is the exact-generation Phase-6 evidence chain:

```text
opportunity_id + generation_id + market_context_id
→ closed-candle Strategy Matrix recompute
→ frozen Arbitrator-V2 owner policy
→ lane = FAST | MEDIUM | SWING
→ Final Qualification
→ Phase 7 Target/Exit
→ Canonical READY
```

The existing Arbitrator V2 ownership policy remains unchanged. Compatible
overlaps may resolve through the frozen static priority; this release does not
invent a new lane-ranking rule.

Canonical qualification now fails closed when current exact Lane evidence is
missing, stale, from the future, unverified, or invalid:

```text
WAIT_LANE_EVIDENCE
```

Symbol-only Lane joins remain forbidden.

Strategy and Profile remain research annotations:

```text
canonical lane     = FAST | MEDIUM | SWING
canonical strategy = null
canonical profile  = null
```

Already-emitted Canonical READY plans remain immutable and are never rewritten
by this promotion.
