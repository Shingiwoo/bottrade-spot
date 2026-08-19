# Spot V4 Terminal Impulse Forward Shadow V1

## Purpose

`SPOT_V4_TERMINAL_IMPULSE_FORWARD_SHADOW_V1` is the strictly-later validation stage for the frozen terminal-impulse deceleration features established by `SPOT_V4_TERMINAL_IMPULSE_DECELERATION_FORENSIC_V1`.

The discovery study was intentionally historical. It found a directionally coherent pattern on its 26-row discovery subset, but the feature shape was derived from that same subset. Therefore this forward module does not reuse those rows as validation evidence and does not tune any threshold on them.

This module is research-only. It does not change canonical READY, room, risk, stop geometry, SMC, anti-chase, trigger confirmation, paper execution, live execution, Telegram, or the FAIR collector.

## Frozen feature contract

The feature definitions are copied without modification from the terminal-impulse forensic.

Primary features:

```text
ratio_3_to_12 = displacement_3bar_atr / displacement_12bar_atr
ratio_6_to_12 = displacement_6bar_atr / displacement_12bar_atr
```

The ratios are available only when `displacement_12bar_atr > 0`.

Predeclared failure-risk direction:

- lower `ratio_3_to_12` -> higher failure risk;
- lower `ratio_6_to_12` -> higher failure risk.

Secondary features:

```text
gap_12_minus_3 = displacement_12bar_atr - displacement_3bar_atr
gap_12_minus_6 = displacement_12bar_atr - displacement_6bar_atr
```

Predeclared failure-risk direction:

- higher `gap_12_minus_3` -> higher failure risk;
- higher `gap_12_minus_6` -> higher failure risk.

The existing continuous displacement, deceleration, volume, `2.5x` volume-climax diagnostic, and interaction terms are retained as context. Volume is not a hard gate in this forward study.

`FEATURE_CONTRACT_SHA256` is persisted into the state and every capture. A later run fails closed if the stored contract hash differs from the code contract.

## Immutable cutover

The collector state has one immutable UTC `cutover_at`.

On the first run, `--initialize-cutover-now` creates it from that run's UTC `as_of`. On every later run the existing value is reused. The flag does not reset it.

An explicit `--cutover` may be used only when creating a new state. Supplying a different cutover to an existing state fails with `IMMUTABLE_CUTOVER_MISMATCH`.

Only generations with:

```text
accepted_at > cutover_at
```

can enter the forward cohort. Equality is rejected. Historical discovery rows therefore cannot leak into the forward cohort.

## Candidate population

Candidate selection does not inspect any frozen terminal-impulse feature value.

The script reads the existing forward high-mover tracker, reconstructs recent tracker episodes, and replays the existing persistent continuation acceptance logic using closed 5-minute / 15-minute data. Every reconstructed persistent-acceptance generation after cutover is considered for capture.

The detector may look back before cutover only far enough to preserve a generation whose trigger occurred before cutover but whose actual `accepted_at` occurred strictly after cutover. Cohort membership is always determined by `accepted_at`, not by the feature value or future outcome.

## Capture-before-outcome contract

A reconstructed acceptance is captured only when all of the following are true:

1. `accepted_at > cutover_at`;
2. `accepted_at <= as_of`;
3. capture delay is no greater than the configured capture-lag limit (default 20 minutes);
4. point-in-time feature reconstruction succeeds;
5. neither `TARGET4_FIRST`, `INVALIDATION_FIRST`, nor `BOTH_SAME_BAR` is already observable on closed candles before the capture time.

The pre-capture outcome check exists only to prevent retrospective contamination. It never promotes a candidate and it never uses the outcome to choose between feature values.

A candidate whose outcome is already observable before first capture is permanently marked `OUTCOME_ALREADY_OBSERVABLE_AT_CAPTURE` and excluded from the forward cohort. A candidate first seen after the capture-lag budget is marked `CAPTURE_LAG_EXCEEDED`.

A first run with zero captures is a valid state. It simply means no eligible post-cutover acceptance was present inside the capture window.

## Frozen point-in-time snapshot

At `accepted_at`, the collector stores:

- symbol and forward candidate identity;
- episode anchor;
- generation number;
- trigger timestamp;
- acceptance timestamp;
- entry reference;
- +4% target proxy;
- fresh canonical structural invalidation;
- canonical room context, with gate effect explicitly `NONE_FORWARD_RESEARCH_CONTEXT_ONLY`;
- persistent-acceptance evidence;
- the complete frozen terminal-impulse feature payload;
- feature-contract hash.

The feature payload receives an immutable SHA-256 hash.

Future outcome resolution stores that same feature hash but does not modify the feature payload. Every run verifies the stored payload against the hash and fails closed on mutation.

## Outcome resolution

The forward outcome is intentionally the same research proxy used by the ladder studies, not canonical TP1:

```text
TARGET4_FIRST
INVALIDATION_FIRST
BOTH_SAME_BAR
HORIZON
```

The target is frozen at `entry_reference * 1.04`.

The structural invalidation is recomputed from canonical `5m`, `15m`, `1h`, and `4h` support/resistance evidence available at acceptance and then frozen.

Default horizon is 24 hours.

A captured row remains `PENDING` until either target/invalidation is observed or the full horizon has elapsed. Resolution is appended as a separate journal event.

`BOTH_SAME_BAR` and `HORIZON` are not treated as binary winner/failure labels.

## Append-only journal and mutable index

Two research artifacts are maintained outside the active runtime:

- a mutable state JSON used as an index;
- an append-only JSONL journal containing `INIT`, `CAPTURE`, `SKIP`, and `RESOLUTION` events.

The active high-mover tracker is read only. The collector does not reset, rewrite, truncate, or otherwise mutate the FAIR/high-mover collector.

## Forward evaluation

The report exposes descriptive binary-resolved effects for the four frozen primary/secondary features:

- winner coverage;
- invalidation coverage;
- winner median;
- invalidation median;
- risk-oriented pairwise AUC in the direction frozen before forward collection.

The report also exposes symbol concentration.

V1 deliberately does not:

- sweep thresholds;
- tune a cutoff;
- train a classifier;
- fit weights;
- build an aggregate score;
- reverse feature direction after seeing forward outcomes;
- propose a production gate.

Its research decision is always:

```text
FORWARD_COLLECTION_ONLY_NO_POLICY_DECISION
```

until a later, explicitly separate validation step is justified by enough truly forward outcomes.

## Safety invariants

Every report must preserve:

```text
READ_ONLY=TRUE
EXECUTION_EFFECT=NONE
PRODUCTION_GATE_CHANGE=NO
THRESHOLD_CHANGE=NO
COHORT_RESET=NO
ROOM_THRESHOLD_RECOMMENDATION=KEEP_4PCT
PRODUCTION_CHANGE_RECOMMENDATION=NO
```

The forward collector is not evidence to relax the active 4% room threshold by itself.

## Operational cadence

The default 20-minute capture-lag budget assumes the research collector is invoked frequently enough to journal an acceptance before the outcome becomes observable. A five-minute research timer is appropriate operationally, but scheduling is deliberately not installed by this script.

First validate the exact Git SHA and first-run state contract. Scheduling should be enabled only after that validation passes.
