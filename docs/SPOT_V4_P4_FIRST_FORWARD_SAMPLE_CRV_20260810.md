# SPOT V4 P4 first forward sample — CRVUSDT

Status: forensic PASS. Research-only. Execution effect: `NONE`.

## Provenance

The first persisted forward sample after the P4 cutover was:

```text
snapshot_id   = P4F-bfbce0dfd3a33e30a01118aa
symbol        = CRVUSDT
signal_id     = 38eb4c78a68f6a04b1c321f5
generation_id = PG-c385323f06e181d9235c
cutover_at    = 2026-08-10T14:00:17+00:00
trigger_at    = 2026-08-10T22:31:59.655818+00:00
frozen_at     = 2026-08-10T22:38:03.329237+00:00
freeze_latency_minutes = 6.061224
```

The sample was captured inside the configured READY-age window and after the immutable cutover.

## Frozen canonical geometry

```text
entry_reference = 0.2656
invalid_below   = 0.2566212
canonical_tp1   = 0.2931
```

P2 classified the sample as:

```text
profile                = CONTINUATION
target_count           = 6
runner_eligible_shadow = true
```

The frozen P3 policy pack remained:

```text
TP1 fraction = 0.50
fee rate     = 0.001

PREVIOUS_MILESTONE_LOCK
HALF_REACHED_R_LOCK
QUARTER_REACHED_R_LOCK
```

## Current settlement state at forensic review

```text
canonical_resolution_state = WINDOW_OPEN
settlement_state            = WINDOW_OPEN
filled                      = true
fill_price_proxy            = 0.2643047
finalized                   = false
scored                      = false
horizon_complete            = false
```

The sample therefore had a valid fill but had not yet resolved canonical TP1 versus stop at the time of review. No policy outcome is inferred while the settlement remains open.

## Forensic invariants

The VPS forensic verifier reported:

```text
FORENSIC_STATUS=PASS
POLICY_HASH_MATCH=True
SOURCE_FINGERPRINT_MATCH=True
VIOLATIONS=[]
PRODUCTION_GATE_CHANGE=NO
```

Additional frozen invariants verified by the P4 forensic contract:

- no outcome evidence present at freeze;
- P1 ranking not used;
- canonical READY not mutated;
- canonical TP1 not mutated;
- P2 canonical TP1 preserved as the first target;
- frozen TP1 allocation remained 50%;
- frozen fee assumption remained 0.001;
- all three P3 policies remained unchanged;
- frozen source fingerprint and policy hash matched the settlement;
- runner scope remains fail-closed to the P4 V2 post-fill boundary if TP1 later resolves first;
- production promotion remains disabled.

## Interpretation

This is the first forward sample proving that the complete P4 path can persist a genuinely post-cutover canonical READY generation, freeze its P2/P3 management plan without outcome leakage, create a linked settlement, and keep that settlement open without fabricating a terminal result.

The 6.061224-minute freeze latency is below the configured 10-minute READY-age ceiling but above the 5-minute source-file freshness threshold. These are different controls: file freshness measures when the source file was observed/written, whereas READY age measures elapsed time from the canonical READY timestamp. No parameter is changed from this single observation. Freeze-latency distribution should be monitored across subsequent forward samples before any tightening of the READY-age ceiling.

## Decision

```text
FIRST_FORWARD_SAMPLE_PIPELINE = PASS
FIRST_FORWARD_SAMPLE_FINALIZED = NO
P4_FORWARD_COLLECTION          = CONTINUE
STRATEGY_TUNING                 = NO
PRODUCTION_GATE_CHANGE          = NO
```
