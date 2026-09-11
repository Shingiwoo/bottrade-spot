# Spot V4 P3 Natural Forward Acceptance — 2026-09-11

## Decision

`P3_CAUSAL_PROVENANCE_NATURAL_FORWARD_ACCEPTANCE=PASS`

P3 produced a naturally generated post-deploy provenance row using schema `1.1.0` that passes the P3 gate without backfill, historical reconstruction, or outcome-based selection.

This acceptance closes only the P3 evidence gate. It does **not** grant canonical READY authority to P3 or P4 and does not change production trading behavior.

## Git and runtime provenance

Current-main synchronization base:

- main commit: `62793e7e5315a633f20427cc86f488b0d58390c5`
- original P3 deploy source head: `03b432d803d7e7137ce77cab25b878c37a486b3b`
- original P3 branch: `research/spot-v4-causal-provenance-gate-v1`

Exact P3 components re-verified before acceptance:

- P3 gate Git blob: `3f3d50fb7b2d1bb48f545e1f0744012332b09531`
- P3 gate SHA256: `c91b9b6e7b0c4a81dc9e4662217f763d3a4b65172957c1668b5ddf01fe1972ba`
- schema 1.1 serializer Git blob: `946436bb75b9ea80a6f6bef6605d122d3ac32d50`
- schema 1.1 serializer SHA256: `f145a25448a63ff7e48cf8bca5e1d640048226288002305e8673dc12eb3b6d0e`
- deploy receipt runtime/Git blob parity: `PASS`

The stale historical PR also carried broad runtime-baseline restoration files. Those files are intentionally not merged by this acceptance sync because the active runtime integration surface has subsequently changed. P3 acceptance is therefore synchronized from current main using only the bounded P3 gate, schema-1.1 serializer, tests, and documentation whose identity is auditable.

## Natural schema 1.1 acceptance sample

Natural forward sample:

- symbol: `RPLUSDT`
- signal_id: `MSP-6481e558ef071bd3042c9f9e`
- detection_id: `DET-4a8a704aa3d04af18e887b62`
- provenance schema: `1.1.0`
- `structure_provenance_complete=true`
- `missing_provenance_fields=[]`
- `provenance_errors=[]`
- `native_forward_observability=true`
- `historical_reconstruction=false`
- `selection_uses_outcome=false`

Causal ordering:

- first CHOCH: `2026-09-10T13:39:59.999000Z`, timeframe `5m`
- first BOS: `2026-09-10T14:44:59.999000Z`, timeframe `5m`
- entry trigger / provenance decision boundary: `2026-09-10T15:29:20.733199Z`
- entry trigger source: `DECISION_AT_CALLER_TRIGGER_BOUNDARY`

This satisfies the P3 order contract:

`CHOCH < BOS <= ENTRY_TRIGGER <= PROVENANCE_DECISION <= GATE_OBSERVATION`

## Forward audit at acceptance review

Acceptance review confirmed:

- `source_integrity=PASS`
- `PROVENANCE_GATE_PASS_SHADOW=1`
- accepted natural sample: `RPLUSDT`
- ambiguous detection: `0`
- invalid signal JSON: `0`

`p4_shadow_eligible_count=0` at a later review instant is not a P3 failure. P4 eligibility is route-specific and also requires a contemporaneous P2-promotable route. P2 may legitimately block all current routes while the already-observed natural P3 schema-1.1 sample remains valid evidence.

## Safety invariants

Acceptance preserves:

- `execution_effect=NONE`
- `ready_allowed=false`
- `production_mutation=false`
- `strategy_mutation=false`
- `ready_mutation=false`
- `paper_execution_mutation=false`
- `telegram_mutation=false`
- `live_order_change=false`
- `historical_structure_reconstruction=false`
- `selection_uses_outcome=false`
- existing frozen signal backfill: `NO`

No cohort reset, threshold tuning, strategy mutation, or historical reconstruction is authorized by this acceptance.

## Next phase

P4 may now proceed as **shadow-only** research behind the P3 gate. P4 must remain fail-closed and may only consume routes with `p4_shadow_eligible=true` from P3. Its initial contract is entry-timing / planner research with 15m as the primary setup trigger where appropriate, 1h as secondary/context rather than a universal blocking trigger, and 5m as execution refinement for FAST setups.

P4 has no canonical READY or execution authority at this stage.
