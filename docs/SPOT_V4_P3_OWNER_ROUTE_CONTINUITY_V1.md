# Spot V4 P3 Owner Route Continuity V1

```text
MODEL = SPOT_V4_P3_OWNER_ROUTE_CONTINUITY_V1
AUTHORITY = P3 ROUTE-SOURCE ADAPTER ONLY
CURRENT_P2_PRECEDENCE = YES
P3_CAUSAL_VALIDATOR_CHANGE = NO
P3_THRESHOLD_RELAXATION = NO
P4_RELAXATION = NO
READY_MUTATION = NO
PAPER_EXECUTION_MUTATION = NO
LIVE_ORDER_CHANGE = NO
HISTORICAL_BACKFILL = NO
HISTORICAL_STRUCTURE_RECONSTRUCTION = NO
COHORT_RESET = NO
WATERMARK_RESET = NO
```

## Problem

Owner Continuity V1.2 solved owner-lifecycle loss after a promotable route disappeared from the latest P2 snapshot. The owner producer can therefore continue observing an immutable post-activation owner and can freeze native 15M→5M provenance.

P3 still consumed only `arbitrator.routes`. When current Arbitrator V2 naturally reported `route_count=0`, P3 produced `route_count=0` even though post-activation frozen owners and native provenance already existed. This is route-source starvation, not evidence that the P3 causal contract is too strict.

## Repair contract

The existing compatibility entrypoint `research/spot_v4_causal_provenance_gate_v1_1.py` keeps the externally visible P3 model and schema. A narrow adapter supplements the current P2 route list from Owner Continuity registrations only when the exact `detection_id` is absent from current P2.

Current P2 always has precedence. If current P2 contains the detection, no fallback route is created. If the same detection also has a valid frozen registration, its exact owner identity must remain consistent; identity drift fails closed.

A registration is eligible for fallback only when all of these remain true:

1. model is `SPOT_V4_STRATEGY_OWNER_NATIVE_PROVENANCE_V1`;
2. policy is exactly `FROZEN_REGISTRATION_POST_ACTIVATION_V1`;
3. `owner_persistence_eligible=true`;
4. frozen `owner_persistence_not_before` exactly matches the immutable runtime watermark;
5. `registered_at` is at or after that watermark;
6. `detection_id`, symbol, cell, lane and strategy are complete;
7. READY, PAPER, Telegram, production and LIVE mutation flags remain false;
8. execution effect remains `NONE`;
9. no historical backfill or structure reconstruction is allowed.

Pre-policy registrations are inventoried but never revived.

## Frozen-owner provenance binding

A fallback route still passes through the unchanged P3 V1 causal validator. In addition, frozen-owner provenance must bind exactly to the registration:

- `detection_id`;
- symbol;
- matrix cell;
- lane;
- strategy;
- owner-native producer identity.

The first accepted 15M CHoCH must occur strictly after `registered_at`. Therefore a same-detection legacy signal, a provenance row from another strategy/cell/lane, or pre-registration structure cannot become P4-shadow eligible through this adapter.

The unchanged P3 sequence remains:

```text
CHOCH < BOS <= ENTRY_TRIGGER <= PROVENANCE_DECISION <= P3_GATE_OBSERVATION
```

Incomplete, ambiguous or causally invalid provenance remains rejected by P3.

## Forward behavior

For a valid post-activation owner absent from current P2:

```text
FROZEN OWNER REGISTRATION
        ↓
P3 FALLBACK ROUTE SOURCE
        ↓
UNCHANGED P3 CAUSAL PROVENANCE VALIDATOR
        ↓
PASS SHADOW / WAIT PROVENANCE / REJECT
```

`WAIT_NATIVE_PROVENANCE` is an expected state for a valid owner that has not yet frozen complete native provenance. The adapter does not manufacture CHoCH, BOS, trigger timestamps, targets, outcomes, READY, or execution.

## Regression evidence before PR

Targeted regression using the project runtime virtualenv:

- existing P3 V1.1 compatibility tests: PASS;
- owner continuity producer tests: PASS;
- P3→P4 shadow/intake and related downstream scripts: exit 0;
- new route continuity golden tests: PASS;
- Python compile: PASS;
- `git diff --check`: PASS.

New golden coverage includes:

1. current-P2 precedence;
2. valid frozen-owner fallback;
3. QTUM/C98/CELR multi-owner fixture;
4. non-frozen/pre-policy rejection;
5. current-P2 owner identity drift fail-closed;
6. provenance cell/lane/strategy mismatch rejection;
7. pre-registration/stale provenance rejection;
8. incomplete causal provenance rejection;
9. missing owner source preserving existing current-P2 semantics.

## Live-data shadow evidence before deployment

A read-only shadow run against the live artifacts on 2026-09-16 wrote only to `/tmp` and did not mutate runtime state.

Observed source state:

```text
CURRENT_P2_ROUTE_COUNT = 0
OWNER_REGISTRATION_FILES = 21
VALID_POST_POLICY_REGISTRATIONS = 10
PRE_POLICY_REGISTRATIONS_REJECTED = 11
```

Shadow P3 result:

```text
SOURCE_INTEGRITY = PASS
EFFECTIVE_ROUTE_COUNT = 10
P4_SHADOW_ELIGIBLE = 1
PROVENANCE_GATE_PASS_SHADOW = 1
WAIT_NATIVE_PROVENANCE = 7
FROZEN_OWNER_PROVENANCE_REJECTED = 2
```

The passing route was existing owner-native `SYNUSDT`. Two same-detection legacy/native-union records were rejected because their frozen-owner identity did not match the owner registration; one also predated owner registration. This confirms that the repair restores routing without relaxing provenance acceptance.

## Deployment acceptance requirements

Deployment must use the exact merged Git SHA and preserve the existing Owner Continuity watermark. Do not reset the cohort or watermark and do not reconstruct prior history.

Required acceptance:

1. exact Git/runtime blob parity for the P3 wrapper and owner-route adapter;
2. controlled shadow run before replacing the active wrapper;
3. autonomous scheduler cycle after activation;
4. current-P2 precedence remains observable;
5. owner fallback route counts are auditable;
6. P3 source integrity remains PASS;
7. P4/READY/PAPER/LIVE safety flags remain unchanged;
8. canonical deployment receipt is written and then documented in Git.
