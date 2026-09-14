# Spot V4 P4 Historical Causal Replay V1

```text
MODEL = SPOT_V4_P4_HISTORICAL_CAUSAL_REPLAY_V1
STATUS = RESEARCH_ONLY / READ_ONLY
AUTHORITY = DIAGNOSTIC_REPLAY_ONLY
PRODUCTION_MUTATION = NO
READY_MUTATION = NO
PAPER_EXECUTION_MUTATION = NO
LIVE_ORDER_CHANGE = NO
LIVE_EXECUTION = HARD_BLOCKED
SELECTION_USES_OUTCOME = NO
HISTORICAL_STRUCTURE_RECONSTRUCTION = NO
EXISTING_P3_P4_COHORT_MUTATION = NO
```

## Objective

This replay answers one narrow question: with the historical artifacts that actually exist, how far can prior detections travel through the **current** P3 causal-provenance validator and P4 intake contract without inventing missing past state?

It is not a backfill mechanism and cannot create canonical READY signals. Production P3/P4 and the post-Wave1 forward cohort remain unchanged.

## Causal contract

The replay freezes the first safe `SPOT_V4_STRATEGY_MATRIX_PROMOTION_ARBITRATOR_V2` observation for each `detection_id`. A generation may use that owner only when the owner observation already existed before the generation decision. Signals are joined only by exact `detection_id`; generation identity remains exact `signal_id`.

Only stored `structure_provenance` is allowed. Missing CHoCH/BOS/trigger evidence is never reconstructed from later candles or outcomes. P3 validation is delegated to the current `SPOT_V4_CAUSAL_PROVENANCE_GATE_V1` validator; P4 evaluation is delegated to the current `SPOT_V4_P3_P4_SHADOW_INTAKE_V1` evaluator.

The signal projection intentionally excludes MFE, MAE, TP hits and other outcome fields before selection. Outcome data may be analyzed only after a replay decision in a separate evaluation.

## Binance time semantics

The causal boundary follows Binance Spot kline semantics: kline start/close and event timestamps are Unix timestamps interpreted in UTC; the WebSocket kline payload exposes `x` to indicate whether a kline is closed; Spot supports the `5m`, `15m`, and `1h` intervals used by the current timing contract. Historical klines are uniquely identified by open/close time. See the official Binance Spot API documentation:

- https://github.com/binance/binance-spot-api-docs/blob/master/web-socket-streams.md
- https://github.com/binance/binance-spot-api-docs/blob/master/web-socket-api.md

V1 does **not** fetch Binance market data. It audits already-captured native artifacts, which keeps historical selection separate from later market knowledge.

## Regression contract

Targeted tests cover:

1. first-observed owner freeze;
2. missing historical signal remains WAIT with no reconstruction;
3. complete point-in-time provenance/planner/timing reaches `P4_SHADOW_INTAKE_REVIEWABLE` in a synthetic positive fixture;
4. an owner snapshot observed after the signal decision cannot be backfilled;
5. outcome leakage inside provenance is rejected before P4;
6. replay authority remains diagnostic-only with LIVE hard-blocked.

Staging result before PR: `6/6 PASS`.

## First historical audit — 2026-09-14

Existing VPS artifacts produced:

```text
ARBITRATOR_UNIQUE_ROUTES = 12
ARBITRATOR_PROMOTABLE_ROUTES = 11
WAVE1_ROUTES = 10
PLANNER_ROUTE_COVERAGE = 11/12
EXACT_SIGNAL_ROUTE_COVERAGE = 1/12
EXACT_STRUCTURE_PROVENANCE_ROUTE_COVERAGE = 1/12

STRICT_GENERATION_ROWS = 12
STRICT_P3_PASS = 0
STRICT_P4_INTAKE_ACCEPTED = 0
STRICT_P4_REVIEWABLE = 0
STRICT_STATE_COUNTS =
  WAIT_NATIVE_SIGNAL_ARTIFACT: 11
  UPSTREAM_BLOCKED: 1

STRUCTURAL_PROVENANCE_SIGNALS = 47
STRUCTURAL_P3_PASS = 9
STRUCTURAL_P3_REJECT_OR_INCOMPLETE = 38
```

The only exact historical Arbitrator-route → signal/provenance join in the strict cohort is `CTSIUSDT / DET-b6fa674bf92a5a8b9fade6b3 / MEDIUM_MOMENTUM`. Under the current P3 contract its stored provenance is rejected because the required first CHoCH/BOS fields are missing and the source itself declares missing provenance. P4 therefore correctly remains upstream-blocked.

## Interpretation

`STRICT_P4_REVIEWABLE=0` must **not** be interpreted as proof that P4 is too strict. Eleven of twelve strict historical routes do not have an exact historical signal/provenance artifact to replay. The historical continuity gap occurs before P4.

The separate structural cohort is important: 9 of 47 stored provenance-bearing historical signals pass the current P3 validator. That demonstrates that the validator can accept historical native structures when complete evidence exists, but those 9 signals do not have the exact first-observed Arbitrator-owner continuity required to claim a current-contract P4 replay.

Current diagnosis:

```text
PRIMARY HISTORICAL BOTTLENECK = OWNER -> NATIVE SIGNAL/PROVENANCE CONTINUITY
P4 OVER-STRICTNESS = NOT PROVEN
P4 RELAXATION = NO
PRODUCTION POLICY CHANGE = NO
```

Forward Wave1 collection therefore remains the authoritative source for promotion/performance evidence. This replay is an audit tool for finding where historical evidence continuity breaks, not a substitute for natural forward qualification.

## Final merged research acceptance — 2026-09-14

The replay implementation was merged through PR `#77` with exact head guard.

```text
PR = 77
PR_HEAD_SHA = fd86ab74a16502ee203c3af8c150c2fe41a1a2e8
MERGE_SHA = c7185bcf1c69446a2003daff644857d45ab6e9d1
DOCUMENTATION_SYNC_RUN = 259
DOCUMENTATION_SYNC = PASS
TARGETED_TESTS = 6/6_PASS
SOURCE_GIT_BLOB = 5064abf2f618c3e3f25f2dd8c9545388921d4cfb
RUNTIME_SHA256 = ec2c8347ed7c25721db4812517a80f101845a2a7e4f83e7421c5e790e41d0a7b
GIT_RUNTIME_BLOB_PARITY = PASS
SCHEDULER_ENTRY = NONE
```

The exact merged source was installed only as a research observer at:

`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p4_historical_causal_replay_v1/observer.py`

It is **not** wired into the production scheduler. A post-merge replay against current stored artifacts completed at `2026-09-14T03:06:47.366049Z` with snapshot `4bdf5d0d61b8c14b3acc5e449b7bcd92a2c3eed6cbae76c3615eb945a79cca99` and preserved the same substantive result:

```text
ARBITRATOR_UNIQUE_ROUTES = 12
WAVE1_ROUTES = 10
STRICT_P3_PASS = 0
STRICT_P4_INTAKE_ACCEPTED = 0
STRICT_P4_REVIEWABLE = 0
STRUCTURAL_P3_PASS = 9/47
```

Deployment evidence is frozen at:

- `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_p4_historical_causal_replay_v1/deploy.receipt.latest.json`
- `/mnt/spot/ext/tmp/spot_v4_p4_historical_causal_replay_v1_c7185bc/final.deploy.receipt.json`

Final safety state remains:

```text
AUTHORITY = DIAGNOSTIC_REPLAY_ONLY
RESEARCH_ONLY = YES
SELECTION_USES_OUTCOME = NO
HISTORICAL_BACKFILL = NO
HISTORICAL_STRUCTURE_RECONSTRUCTION = NO
EXISTING_P3_P4_COHORT_MUTATION = NO
CANONICAL_READY_ELIGIBLE = NO
PRODUCTION_MUTATION = NO
READY_MUTATION = NO
PAPER_EXECUTION_MUTATION = NO
LIVE_EXECUTION = HARD_BLOCKED
P4_RELAXATION = NO
FINAL_STATUS = PASS_MERGED_RESEARCH_ONLY_REPLAY_DEPLOYED
```
