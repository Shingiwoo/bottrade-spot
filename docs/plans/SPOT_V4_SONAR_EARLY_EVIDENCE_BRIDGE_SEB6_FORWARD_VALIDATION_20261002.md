# SPOT V4 — SONAR EARLY EVIDENCE BRIDGE SEB-6 FORWARD VALIDATION PREREGISTRATION

Date: 2026-10-02

Status: **SOURCE COMPLETE / PREREGISTERED / FORWARD COHORT NOT YET ACTIVATED**

## 1. Purpose

SEB-6 adds the forward-only validator required before any promotion of the
Early Evidence bridge.

The validator measures operator/research value only. It does not alter trading
authority.

```text
SPOT_V4_EARLY_EVIDENCE_FORWARD_VALIDATION_V1
schema_version=1.0.0

decision_authority=NONE
execution_effect=NONE
automatic_promotion=false
```

The production forward cohort is intentionally **not started in SEB-6 source
work** because the Early Evidence runtime is still deferred to SEB-7 exact-SHA
activation.

## 2. Provenance baseline

```text
BASE_MAIN_SHA=cdab0779c1ea9aa890f711c79e3521192bce8c4a
BRANCH=research/spot-v4-seb6-forward-validation-20261002
```

Relevant predecessor:

```text
SEB-5R implementation PR=#581
SEB-5R implementation merge SHA=1556529d33b30a4ea870bd0313dfbdad41ff3c4b
SEB-5R final documentation PR=#583
```

## 3. Forward-only watermark contract

On the first production run after SEB-7 activation:

```text
activation_watermark = first validator observed_at
```

That watermark is persisted in state and inherited forever by that cohort.

Registration requires:

```text
external_first_seen_at >= activation_watermark
```

Therefore:

```text
historical episode before activation
→ never registered as forward evidence
```

A deployment or restart must not reset the watermark.

## 4. Episode identity

Forward rows are keyed by:

```text
episode_id
+ symbol
```

The Early Evidence episode itself already uses bounded stable external-event
identity and causal current-BS binding.

Same-symbol later episodes remain separate forward observations.

## 5. Price anchor and outcome source

The forward anchor is not current/reconstructed price.

Required anchor:

```text
episode_identity.anchor_source_event_id
→ exact persisted external event
→ event.price
```

If the exact anchor event price is unavailable:

```text
anchor_price_status=UNAVAILABLE
```

The validator does not synthesize a replacement anchor.

Forward outcome observations use only prices observed by the existing
Micro Sonar after registration.

## 6. Frozen metrics

SEB-6 records the minimum planned metrics:

```text
external_detection_count
internal_detection_count
matched_detection_count

external_first_lead_ms
internal_first_lead_ms
external_vs_internal_lead_ms

board_surface_latency_ms

detected_then_plus4_2h
detected_then_plus4_6h
detected_then_plus8_6h

false_attention_rate
stale_attention_rate

external_detected_no_bs_count
external_detected_then_bs_count
external_detected_then_near_count
external_detected_then_ready_count

extended_at_surface_count
anti_chase_block_count
```

### Lead-lag semantics

```text
external_vs_internal_lead_ms > 0
= external first detection preceded causal internal bridge detection
```

No causality claim is made.

### Board surface latency semantics

The backend cannot measure browser paint time.

Therefore:

```text
board_surface_latency_ms
=
bridge_first_seen_at
-
external_runtime_first_ingested_at
```

It measures **board-eligible backend latency**, not client render latency.

## 7. Outcome definitions

The frozen research outcomes are:

```text
+4% within 2h
+4% within 6h
+8% within 6h
```

This uses the existing project +4% first-edge benchmark. It does not become a
new entry gate.

False attention is frozen for this cohort as:

```text
resolved at 6h
AND
did not reach +4% within 6h
```

Stale attention is:

```text
freshness_state_at_registration != FRESH
```

These definitions must not be changed after the cohort starts. A changed
definition requires a new policy version / new cohort.

## 8. Current-BS progression telemetry

The validator records first forward observation of:

```text
internal detection
BS presence
near-entry research state
canonical READY
EXTENDED state
anti-chase block
```

Near-entry is a research classification only and currently includes:

```text
WAIT_RETEST
WAIT_PULLBACK
WAIT_RECLAIM
WAIT_ACCEPTANCE
WAIT_CONFIRMATION
WAIT_TRIGGER
WAIT_FINAL_TRIGGER
```

It cannot create READY or ENTRY NOW.

## 9. Review gate and verdict

SEB-6 uses:

```text
MIN_REVIEW_RESOLVED_6H=30
```

This is a sample-sufficiency review gate only, aligned with existing Spot
forward-validation conventions. It is not a trading threshold.

Until that gate is reached:

```text
verdict=KEEP_SHADOW
verdict_reason=WAIT_FORWARD_SAMPLE
```

After the gate is reached:

```text
verdict=KEEP_SHADOW
verdict_reason=FORWARD_REVIEW_READY_MANUAL_NO_AUTO_PROMOTION
```

The code deliberately cannot auto-promote.

Final human/research review may choose only:

```text
KEEP_SHADOW
REPAIR
PROMOTE_PRESENTATION_ONLY
RETIRE
```

## 10. Same-cohort tuning prohibition

Frozen policy explicitly records:

```text
no_threshold_tuning_same_cohort=true
historical_backfill_as_forward=false
automatic_promotion=false
```

If a threshold/definition changes, the current cohort remains historical
evidence for that policy and the revised policy must start a new forward cohort.

## 11. Runtime topology

No new timer or scheduler is introduced.

Source flow after SEB-7 activation is designed as:

```text
existing external-intelligence cycle
        ↓
Early Evidence bridge
        ↓
if bridge PASS only
        ↓
Early Evidence forward validator
```

If the bridge cycle is not PASS:

```text
forward validator = SKIP_UPSTREAM_BRIDGE_NOT_PASS
```

The failure is fail-open for BS and cannot affect canonical trading.

## 12. Isolated VPS acceptance probe

A source-only probe was run against current persisted production research data
using temporary output:

```text
/mnt/spot/ext/tmp/seb6_forward_validation_isolated_20261002
```

The temporary Early Evidence bridge saw:

```text
EPISODES_RETAINED=352
FRESH_EPISODES=4
PERSISTENT_EPISODES=133
MULTI_HIT_EPISODES=77
CURRENT_BS_JOINED=179
CURRENT_READY=8
```

The forward validator then created a temporary watermark:

```text
2026-10-01T21:56:16.327823Z
```

and correctly registered:

```text
EXTERNAL_DETECTION_COUNT=0
RESOLVED_2H=0
RESOLVED_6H=0
VERDICT=KEEP_SHADOW
VERDICT_REASON=WAIT_FORWARD_SAMPLE
```

This is the required anti-backfill result: all 352 existing episodes predated
that temporary watermark and none was mislabeled as forward evidence.

The temporary watermark is **test-only** and must not be reused as the
production activation watermark.

## 13. Validation

The host runtime venvs do not provide pytest. No package was installed.

Tests were executed directly with their appropriate existing runtime venvs.

```text
SEB-6 direct tests                       7 / 7 PASS
Early Evidence bridge regression       20 / 20 PASS
External intelligence regression        8 / 8 PASS
Existing-cycle sidecar regression       2 / 2 PASS
Atomic hygiene regression               3 / 3 PASS
SEB-3/4/5R UI compatibility            21 / 21 PASS
---------------------------------------------------
TOTAL                                   61 / 61 PASS

Python compile                           PASS
Node syntax                              PASS
git diff --check                         PASS
isolated VPS anti-backfill probe         PASS
```

## 14. Binance API review

Official Binance Spot API changelog was checked before SEB-6 implementation.

Latest production changelog observed:

```text
Last Updated: 2026-09-18
```

The latest production notes concern SBE/FIX schema lifecycle. SEB-6 changes no
Binance endpoint, request weight, signing, stream contract, order behavior, or
execution behavior.

## 15. Safety status

```text
THRESHOLD_TUNING=NO
DISCOVERY_CHANGE=NO
ANTI_CHASE_CHANGE=NO
QUALIFICATION_CHANGE=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
NEW_SCHEDULER=NO
SERVICE_RESTART=NO
PRODUCTION_RUNTIME_ACTIVATION=NO
```

## 16. SEB-6 verdict

```text
SEB6_SOURCE_STATUS=PASS
SEB6_PREREGISTRATION=PASS
FORWARD_COHORT_STARTED=NO
FORWARD_COHORT_START=DEFERRED_TO_SEB7
CURRENT_VERDICT=KEEP_SHADOW
CURRENT_VERDICT_REASON=WAIT_FORWARD_SAMPLE
```

SEB-6 source and methodology are complete.

The next exact task is:

```text
SEB-7 — exact-SHA production activation
```

SEB-7 must create the **real** immutable production activation watermark on the
first successful forward-validator cycle and record it in the deployment
receipt.


---

## Final Git provenance

```text
IMPLEMENTATION_PR=#585
IMPLEMENTATION_COMMIT=1d46faa916efd397f73903ac5d40610418521665
IMPLEMENTATION_MERGE_SHA=c53cb59d534e9013686a79bc5a351de339c84129
MERGED_TO_MAIN=YES

RUNTIME_CUTOVER=NO
SERVICE_RESTART=NO
PRODUCTION_FORWARD_COHORT_STARTED=NO
NEXT=SEB7_EXACT_SHA_ACTIVATION
```
