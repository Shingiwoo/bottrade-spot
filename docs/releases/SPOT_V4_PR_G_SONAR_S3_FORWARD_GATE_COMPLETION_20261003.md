# Spot V4 — PR-G Sonar S3 Persistent Generation Forward Completion

Status: **SEMANTIC DEFECT FOUND / REPAIR IMPLEMENTED / PREDEPLOY PASS**
Date: **2026-10-03**

## Objective

Complete the Sonar S3 forward gate for persistent Opportunity → generation
requalification evidence without changing canonical authority.

Backlog acceptance requires at least one genuine:

```text
NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY
```

or equivalent canonical comparison case.

If the denominator grows while the challenger count remains zero, the backlog
requires evaluation as a possible semantic defect rather than indefinite
`WAIT_SAMPLE`.

## Runtime state before repair

Latest runtime state during PR-G forensic:

```text
S2 lineages                              = 120
current opportunity groups              = 32 -> 33 during audit
exact Phase4 joins                       = all current groups
canonical generation groups             = 5
new generation challengers              = 0
identity collisions                     = 0
```

Historical S3 event history already contained:

```text
CANONICAL_GENERATION_BOUND events        = 12
distinct opportunity ids                = 12
```

This is valid canonical comparison evidence, but the direct challenger path
still remained zero.

## Semantic defect

The deployed S3 v1.0 observer read the Phase4 generation identifier from:

```text
context.generation_id
```

The real `SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1` contract stores it at:

```text
context.generation.generation_id
```

Phase4 creates this nested generation object through its research-only
`_open_generation(...)` lifecycle and emits:

```text
lifecycle_state = GENERATION_ACTIVE_RESEARCH
generation_alive = true
generation = {
  generation_id,
  generation_seq,
  parent_generation_id,
  ...
}
```

Therefore the old S3 observer could see that Phase4 was
`GENERATION_ACTIVE_RESEARCH`, but it could not see the corresponding
generation identity. Such rows were incorrectly classified as:

```text
WAIT_PHASE4_GENERATION_ID
```

This made the direct challenger numerator structurally unable to increase.

## Repair

S3 schema advances:

```text
1.0.0 -> 1.1.0
```

Generation identity now resolves in this order:

```text
1. context.generation.generation_id
2. legacy context.generation_id fallback
```

If both are present and disagree, S3 fails the identity gate with:

```text
PHASE4_GENERATION_ID_CONTRACT_MISMATCH
```

The snapshot now also exposes:

```text
phase4_research_generation_source
phase4_active_research_without_generation_id_count
gate_status
```

Gate states:

```text
PASS_GENUINE_CHALLENGER
SEMANTIC_DEFECT_PHASE4_GENERATION_ID_MISSING
WAIT_GENUINE_CHALLENGER
```

Verdict becomes:

```text
PASS_S3_GENUINE_GENERATION_EVIDENCE
```

only when a genuine direct challenger is observable.

## Exact live-data dry-run

Branch code was staged outside production and evaluated against the current
live S2 + Phase4 research snapshots.

```text
PY_COMPILE=PASS
FOCUSED_ASSERTIONS=5/5_PASS
LIVE_DATA_DRYRUN=PASS

schema                              = 1.1.0
S2 lineages                         = 120
opportunity groups                  = 33
exact Phase4 joins                  = 33
canonical generation groups        = 5
without canonical generation       = 28

new generation challengers         = 3
active research without gen id     = 0
identity collisions                = 0

gate_status                         = PASS_GENUINE_CHALLENGER
verdict                             = PASS_S3_GENUINE_GENERATION_EVIDENCE
```

Recovered genuine cases:

```text
LPTUSDT
opportunity = UO-64e73ef4184ec6bce7c4
generation  = UG-dec0f89a00f80db2e1fe

CVXUSDT
opportunity = UO-a4229eacd01c65da6abb
generation  = UG-09af5d19ae0f27e9918e

BIGTIMEUSDT
opportunity = UO-baa45239383654f6f724
generation  = UG-3cfc3041845ca59e3039
```

Each case has:

```text
exact S2 persistent lineage
+
exact opportunity-id Phase4 join
+
Phase4 GENERATION_ACTIVE_RESEARCH
+
nested generation identity
+
no canonical generation bound yet
```

Therefore these are direct
`NEW_GENERATION_FROM_PERSISTENT_OPPORTUNITY` comparison cases.

## Event-history interpretation

The repair does **not** rewrite historical `events.jsonl`.

Existing event history remains causal evidence from the observer version active
at that time. The 12 historical `CANONICAL_GENERATION_BOUND` events are
retained unchanged.

When v1.1 reclassifies a currently active row from
`WAIT_PHASE4_GENERATION_ID` to a challenger, it must not claim that the
generation was born at the deployment timestamp. The generation identity
already existed in Phase4; PR-G repairs observation of that identity.

## Safety boundary

```text
decision_authority     = NONE
execution_effect       = NONE
creates_generation     = false
creates_opportunity    = false
automatic_promotion    = false
market_request         = false

Entry mutation         = false
Qualification mutation = false
READY mutation         = false
PAPER mutation         = false
Telegram mutation      = false
BE mutation            = false
LIVE order change      = false
```

Unified BS remains the canonical owner of setup/entry/invalidation/targets.
BE remains execution-only.

This repair changes only research observation semantics.

## Binance boundary

Official Binance Spot account/order documentation continues to represent
exchange execution independently through order state and execution fields such
as `status`, `executedQty`, `time`, and `updateTime`.

PR-G does not create, query, cancel, or mutate Binance orders and adds no market
request.

Reference:

```text
https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-api/account
```

## Deployment gate

After merge:

```text
deploy exact merged SHA
runtime source hash parity
no service restart
no scheduler change
natural existing Unified-BS / external-intelligence cadence
schema = 1.1.0
new_generation_challenger_count > 0
phase4_active_research_without_generation_id_count = 0
identity_collision_count = 0
gate_status = PASS_GENUINE_CHALLENGER
verdict = PASS_S3_GENUINE_GENERATION_EVIDENCE
```

S4 remains blocked until PR-G runtime acceptance is complete.

```text
FINAL_STATUS = PASS_PR_G_PREDEPLOY_S3_SEMANTIC_REPAIR
```
