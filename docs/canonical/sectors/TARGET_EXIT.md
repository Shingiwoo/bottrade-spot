# Target + Exit Contract

PRE-CUTOVER LEGACY OWNER: `current V4 target/paper-management authority`\nUNIFIED BS POST-CUTOVER OWNER: `SPOT_V4_CANONICAL_BS_PLAN_READY_V1` adopting Phase-7 core target/exit plan

INPUT: qualified entry geometry, structure, volatility, resistance/liquidity room, lane/strategy/profile.

OUTPUT: dynamic target ladder and exit-profile identifier/management semantics.

MAY NOT: change symbol, lane, strategy, profile, entry thesis, or delegate target invention to BE.

The +4% concept is a minimum-edge benchmark where applicable, not a universal fixed single target.


## Successor/new-plan target integrity — 2026-09-20

A new successor/rearm entry is a new BS plan candidate. Its target ladder must be derived from that plan's qualified entry and structural invalidation.

A stale TP inherited from an earlier plan may not be used to score or publish the later entry.

For the current research contract:

```text
TP1_DISTANCE_PCT >= max(4%, 2 * structural_risk_pct)
TP1 anchor = actual qualified entry
```

This remains separate from resistance-room distance.

## Decision-time target audit note — 2026-09-20

For causal profile research, target geometry is evaluated against the entry
known in the frozen plan at decision time. A later paper fill is execution
evidence and must not replace the decision-time entry inside the feature
snapshot.

The current research minimum remains:

```text
TP1_DISTANCE_PCT >= max(4%, 2 * structural_risk_pct)
```

Failure of this research contract is decomposition evidence, not automatic
strategy rejection.

## V3.2 target-geometry decomposition — 2026-09-20

A plan that fails the frozen research target contract is classified as target
geometry defect before realized outcome is interpreted:

```text
TP1_DISTANCE_PCT >= max(4%, 2 * structural_risk_pct)
```

A later TP hit cannot retroactively make a decision-time target contract
coherent.

Current evidence shows a large Macro Scalp target-geometry mismatch. This
requires research reconciliation of the target owner; it does not authorize
synthetic entry changes, stale-target reuse, or automatic strategy blocking.

## Minimum-target tick normalization — 2026-09-20

For a LONG plan, the canonical minimum TP1 is a lower-bound contract.

After the raw target is constructed:

```text
raw_tp1_distance >= max(4%, 2R)
```

exchange-grid normalization must preserve that inequality.

Therefore:

```text
canonical minimum TP1 -> ceil to Binance tickSize
later target ladder   -> existing floor policy
```

Tick normalization must not silently convert a valid plan into
`TP1_BELOW_CURRENT_RESEARCH_CONTRACT`.

This rule does not alter entry, structural invalidation, risk cap or
resistance-room semantics.

## Phase 8D Unified BS target/exit adoption — 2026-09-22

The Unified BS final compiler adopts the Phase-7 core target/exit plan only
after exact-generation integrity checks.

Current canonical fail-closed semantics at promotion are:

```text
TP1 >= max(4%, 2R)
TP1 normalized to Binance PRICE_FILTER.tickSize
exit policy = FULL_TP1_V1
runner = false
trailing = false
stop widening = forbidden
```

Unpromoted structural-target extensions, room/resistance hypotheses and runner
policies remain research annotations and cannot alter the canonical plan.
