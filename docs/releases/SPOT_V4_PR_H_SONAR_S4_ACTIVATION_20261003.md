# Spot V4 — PR-H Sonar S4 Generation → Entryable Timing Activation

Status: **IMPLEMENTED / PREDEPLOY PASS / ACTIVATION READY**
Date: **2026-10-03**

## Objective

Activate S4 only after the S3 forward gate is satisfied.

The canonical repair plan defines S4 as:

```text
Generation -> Entryable timing
```

and requires measurement of:

```text
SONAR -> generation latency
generation -> entryable latency
entryable -> +4 latency
move consumed at generation
move consumed at entryable
remaining capture room
```

S4 is research observation only. It does not relax entry gates and does not
make Sonar an entry authority.

## Activation gate

PR-G runtime acceptance provides:

```text
S3 schema                             = 1.1.0
new generation challengers            = 3
canonical generation comparisons      = 4 current
historical CANONICAL_GENERATION_BOUND = 12
exact Phase4 joins                     = 32 / 32
identity collisions                    = 0
active Phase4 missing generation id    = 0

S3 gate_status = PASS_GENUINE_CHALLENGER
S3 verdict     = PASS_S3_GENUINE_GENERATION_EVIDENCE
```

Therefore all PR-H dependencies are satisfied:

```text
genuine challenger evidence > 0 = PASS
canonical comparison available  = PASS
no lineage defect               = PASS
```

## S4 contract

Model:

```text
SPOT_V4_SONAR_GENERATION_ENTRY_TIMING_V1
schema = 1.0.0
```

Inputs are existing research evidence only:

```text
S3 persistent generation evidence
+
S2 exact Sonar lineage
+
Early Evidence Bridge exact episode identity
+
stored External Intelligence source-event evidence
+
Unified Generation/Requalification V1
+
Final Entry Policy Research V1
```

No Binance request is added.

Candidate unit:

```text
exact opportunity_id + exact generation_id
```

Comparison classes:

```text
S3_CHALLENGER
CANONICAL_COMPARISON
```

No symbol-only fallback is allowed.

## MOVE_CONSUMED_PCT

For Spot LONG research, the signed metric is:

```text
MOVE_CONSUMED_PCT(stage)
=
(stage_observed_price / frozen_sonar_anchor_price - 1) * 100
```

Negative values are preserved. They mean price retraced below the frozen Sonar
anchor before that stage; they are not clamped or reinterpreted as zero.

Primary objective:

```text
Sonar anchor price * 1.04
```

At first post-activation entryability S4 freezes the Phase5
`entry_reference_observed` and computes:

```text
remaining_capture_room_to_plus4_pct
=
4.0 - MOVE_CONSUMED_PCT(entryable)
```

The objective observation is snapshot-based, not an intrabar high/low claim.

## Forward boundary

First materialization is an activation baseline only.

It may freeze existing challenger/canonical identity and Sonar anchor evidence,
but it emits zero forward events.

A Phase5 state that was already ENTRYABLE before S4 activation is not
retroactively counted as a forward S4 entryable conversion.

Future events are:

```text
S4_GENERATION_TRACKING_STARTED
S4_ENTRYABLE_OBSERVED
S4_PRIMARY_OBJECTIVE_PLUS4_OBSERVED
S4_IDENTITY_REVIEW_REQUIRED
```

## Existing-cadence integration

The External Intelligence chain becomes:

```text
Early Evidence Bridge
 -> Forward Validation
 -> P1.5 Attribution
 -> S2 Evidence Lineage
 -> S3 Persistent Generation Requalification
 -> S4 Generation/Entryable Timing
```

S4 runs only after the existing S3 sidecar completes successfully.

```text
new scheduler = NO
new timer     = NO
market fetch  = NO
```

## Predeploy validation

Exact branch code was staged outside production.

```text
PY_COMPILE=PASS
FOCUSED_ASSERTIONS=5/5_PASS
LIVE_DATA_FIRST_ACTIVATION_DRYRUN=PASS
```

Current dry-run baseline:

```text
tracked generations          = 7
S3 challengers               = 3
canonical comparisons        = 4
identity failures            = 0
forward events first cycle   = 0
entryable forward            = 0
+4 objective observed        = 0
verdict                      = COLLECT_S4_GENERATION_ENTRYABLE_TIMING
```

The three challenger baseline rows are:

```text
LPTUSDT     UG-dec0f89a00f80db2e1fe
CVXUSDT     UG-09af5d19ae0f27e9918e
BIGTIMEUSDT UG-3cfc3041845ca59e3039
```

Current baseline also has four canonical comparison generations.

Pre-activation Phase5 ENTRYABLE states such as current MANA/RAY are intentionally
not counted as S4 forward entryable events.

## Safety

```text
decision_authority  = NONE
execution_effect    = NONE
creates_opportunity = false
creates_generation  = false
creates_entry       = false
automatic_promotion = false

Entry mutation         = false
Qualification mutation = false
READY mutation         = false
PAPER mutation         = false
Telegram mutation      = false
BE mutation            = false
LIVE order change      = false
```

BS remains plan authority. BE remains exchange execution only.

## Binance boundary

The latest Binance Spot account/order documentation continues to expose actual
exchange execution through fields such as `status`, `executedQty`, `time`,
and `updateTime`. S4 reads none of these endpoints and performs no exchange
order or market-data request.

## Deployment acceptance

After merge:

```text
deploy exact merged SHA
runtime hash parity
no service restart
no new scheduler
no new market request
natural existing cadence reaches S4
S4 activation watermark created
challenger generations > 0
canonical comparisons > 0
identity failures = 0
first materialization forward events = 0
decision authority = NONE
execution effect = NONE
```

```text
FINAL_STATUS = PASS_PR_H_PREDEPLOY_S4_ACTIVATION
```
