# Spot V4 — P1.5 Sonar→BS Conversion Attribution V1

Status: **RUNTIME CUTOVER PASS / FORWARD COHORT COMPLETE / MANUAL REVIEW COMPLETE / REPAIR PLAN READY**
Date: **2026-10-02**

## Objective

P1.5 converts the same-wave forensic into a bounded forward attribution cohort without changing trading authority.

Question measured:

```text
internal Sonar
→ exact current opportunity
→ exact generation
→ entryable
→ qualified
→ Canonical READY
→ Signal Dev PAPER admitted or suppressed
```

The model is evidence-only. It does not decide BUY/SELL, READY/AVOID, Strategy, Entry, target, invalidation, or execution.

## Runtime model

```text
MODEL          = SPOT_V4_SONAR_BS_CONVERSION_ATTRIBUTION_V1
SCHEMA_VERSION = 1.0.0
AUTHORITY      = NONE
EXECUTION      = NONE
```

Files:

```text
screener_v33/spot_v4/sonar_bs_conversion_attribution_v1.py
scripts/spot_v4_sonar_bs_conversion_attribution_v1.py
tests/test_spot_v4_sonar_bs_conversion_attribution_v1.py
```

## Existing scheduler reuse

No new timer/cron is introduced.

The existing Unified-BS cycle already invokes External Intelligence as a fail-open sidecar. The existing External Intelligence script already invokes:

```text
Early Evidence bridge
→ Early Evidence forward validation
```

P1.5 extends only this existing chain:

```text
Early Evidence bridge
→ PASS
Early Evidence forward validation
→ PASS
P1.5 Sonar→BS conversion attribution
```

P1.5 is fail-open to the parent sidecar and has no execution authority.

## Forward-only registration

First production run freezes a new P1.5 `activation_watermark`.

Only episodes satisfying both conditions may register:

```text
bridge_first_seen_at >= P1.5 activation_watermark
AND
causal internal Sonar stage observed
```

Accepted Sonar stages:

```text
BUILDING
ARMED
IGNITION
EARLY_ARMED
```

Historical SAND/MANA/ENJ/MINA/AXS/ALGO fixtures remain development/forensic controls only and are not backfilled as forward evidence.

## Bounded cohort

```text
MAX_COHORT_SIZE         = 60
MIN_REVIEW_RESOLVED_6H  = 30
```

Once the cohort is full, later episodes are not registered into this V1 cohort.

Before 30 resolved-6h rows:

```text
WAIT_FORWARD_SAMPLE
```

At sample sufficiency:

```text
READY_FOR_MANUAL_CONVERSION_REVIEW
```

No automatic promotion exists.

## Exact identity

Registration identity:

```text
Early-Evidence episode_id + symbol
```

BS chain identity:

```text
symbol + opportunity_id + generation_id
```

Opportunity-only observations are preserved separately as:

```text
opportunity_id + NO_GENERATION
```

No symbol-only fallback is allowed for Entry, Qualification, READY, or PAPER attribution.

## Stage attribution

Each episode keeps first forward observation of Sonar stage and every exact BS chain observed afterward.

Per exact chain P1.5 records:

```text
opportunity first seen
generation first seen
entry policy status
entryable first seen
qualification status
qualified first seen
owner_conflict
Canonical READY first seen
canonical signal_id
PAPER admitted first seen
PAPER suppressed first seen
PAPER suppression reasons
latency from first Sonar
latency from ARMED when ARMED was actually observed
```

Furthest attribution states:

```text
SONAR_ONLY
OPPORTUNITY_NO_GENERATION
GENERATION_NOT_ENTRYABLE
ENTRYABLE_NOT_QUALIFIED
QUALIFIED_NOT_READY
CANONICAL_READY_NO_PAPER_OBSERVED
READY_PAPER_SUPPRESSED
PAPER_ADMITTED
```

`resolved_6h_attribution_state` is frozen at first 6h resolution and is not rewritten by a later conversion. Current/furthest state may continue to advance for observability.

## Outcome reuse

P1.5 does not request Binance or any new market source.

Forward outcome is copied only from the exact existing SEB forward registration:

```text
source    = SPOT_V4_EARLY_EVIDENCE_FORWARD_VALIDATION_V1
reference = SEB_EXTERNAL_EPISODE_ANCHOR
```

Copied fields include:

```text
resolved_6h
MFE / MAE
first +4
first +8
time to +4
time to +8
+4 within 6h
+8 within 6h
```

This preserves causal separation: P1.5 attributes conversion; it does not create a second price/outcome collector.

## PAPER binding

For Canonical READY rows, `signal_id` is the consumer identity.

Actual PAPER admission is read from the exact Signal Dev signal row/file when present. Suppression is read from the existing Signal Dev rejected state by exact canonical signal ID.

Actual admitted rows are additionally checked against symbol/opportunity/generation when those identity fields are present.

## Development controls

The source tests encode the important forensic cases:

```text
SAND-like exact chain       → PAPER_ADMITTED
ALGO-like exact READY       → READY_PAPER_SUPPRESSED
same symbol / wrong OID/GID → cannot promote exact chain
resolved 6h attribution     → immutable even if later converts
SEB outcome                 → reused; no market request
cohort                      → bounded
existing scheduler hook     → reused
```

## Predeploy validation

```text
py_compile = PASS

focused P1.5 + SEB forward tests       = 14/14 PASS
expanded zero-argument regression      = 42/42 PASS
external-source tmp_path fixture tests = 2/2 PASS

isolated live-source dry run:
historical backfill = 0
cohort_count        = 0
verdict             = WAIT_FORWARD_SAMPLE
market_request      = FALSE
automatic_promotion = FALSE
runtime             ≈ 0.92s
```

The zero-row first dry run is expected because the new activation watermark is later than all already-present bridge episodes.

## Binance documentation check

Official Binance Spot API changelog was checked on 2026-10-02. The latest Spot changelog entry is dated 2026-07-27.

P1.5 does not call Binance REST/WebSocket APIs, does not create orders, and does not alter exchange behavior; therefore no Binance API compatibility change is required.

## Explicit non-actions

```text
Sonar threshold change       = NO
new market request           = NO
new scheduler                = NO
Strategy mutation            = NO
Entry mutation               = NO
Qualification mutation       = NO
Canonical READY mutation     = NO
PAPER mutation               = NO
Telegram mutation            = NO
BE mutation                  = NO
LIVE order change            = NO
automatic promotion          = NO
```

## Runtime acceptance gate

After exact-SHA deployment require:

```text
source hash parity = PASS
runtime compile = PASS
existing Unified BS timer = active
External Intelligence parent sidecar = PASS
SEB bridge = PASS
SEB forward validation = PASS
P1.5 hook = PASS
first production P1.5 activation = no historical backfill
first natural post-activation eligible episode = registered once
symbol_only_join = false
market_request = false
READY/PAPER/Telegram/BE/LIVE mutation = false
```

Final status remains runtime-pending until exact-SHA deployment and natural-cycle verification complete.

## Runtime cutover closeout — 2026-10-02

Exact merged deployment:

```text
IMPLEMENTATION_PR                = 639
DEPLOY_SHA                       = 7006b2904e8ebe82b973f6b664f94ef5d1d66ceb
DEPLOY_STARTED_AT                = 2026-10-02T10:42:21Z
INSTALL_AT                       = 2026-10-02T10:42:22Z
DEPLOY_FINISHED_AT               = 2026-10-02T10:46:35Z
FINAL_STATUS                     = PASS_P1_5_RUNTIME_CUTOVER

STAGE_HASH_PARITY                = PASS
RUNTIME_HASH_PARITY              = 3/3 PASS
RUNTIME_COMPILE                  = PASS
SERVICE_RESTART                  = NO
NEW_TIMER                        = NO
MARKET_REQUEST                   = NO
LIVE_ORDER_CHANGE                = NO
```

Runtime source hashes:

```text
sonar_bs_conversion_attribution_v1.py
58ecd73860aa88ada49378e24951fc3d161d344d64d399a1efbe0f7f0c9dbacd

spot_v4_sonar_bs_conversion_attribution_v1.py
4b0e1a88a4b4494b64c6f79901da326b35bc59a331522e40e8035ccebbb14684

spot_v4_external_intelligence_shadow_v1.py
6d3a1205bcfea67e6c62509eb5395ad3f1eb63e7967bd38c427c03266734b9f7
```

### Natural-cycle acceptance

The cutover did not manually start Unified BS. The existing timer remained enabled and active.

```text
PRE_LAST_TRIGGER                 = 2026-10-02 12:40:09 CEST
POST_LAST_TRIGGER                = 2026-10-02 12:45:05 CEST
NATURAL_UNIFIED_BS_CYCLE         = PASS
UNIFIED_BS_SERVICE_RESULT        = success
UNIFIED_BS_SERVICE_EXIT          = 0
UNIFIED_BS_TIMER                 = active / waiting
```

P1.5 state was created by the natural runtime chain.

```text
ACTIVATION_WATERMARK             = 2026-10-02T10:44:55.234722Z
FIRST_VERIFIED_EVALUATED_AT      = 2026-10-02T10:46:23.930663Z
COHORT_COUNT                     = 0
RESOLVED_6H_COUNT                = 0
VERDICT                          = WAIT_FORWARD_SAMPLE
NO_HISTORICAL_BACKFILL           = PASS
EXACT_IDENTITY_CONTRACT          = PASS
MARKET_REQUEST                   = FALSE
AUTOMATIC_PROMOTION              = FALSE
DECISION_AUTHORITY               = NONE
EXECUTION_EFFECT                 = NONE
```

`COHORT_COUNT=0` is expected at this checkpoint. No qualifying Early-Evidence/Sonar episode with `bridge_first_seen_at >= activation_watermark` had appeared yet. Existing pre-watermark episodes were correctly excluded.

### Adjacent pipeline health after cutover

Evidence Registry remained healthy after the deployment:

```text
total             = 14
fresh             = 14
stale             = 0
broken            = 0
ready_for_review  = 4
collecting        = 9
wait_dependency   = 1
```

A2 remained healthy and continued collecting:

```text
A2 technical_health = FRESH
A2 sample_count      = 1328
A2 last_evaluation   = 2026-10-02T10:18:36.102070Z
A2 timer             = active / waiting
A2 service result    = success / 0
```

SEB forward validation also remained healthy:

```text
external_detection_count = 254
internal_detection_count = 247
resolved_6h_count         = 120
review_sample_sufficient  = true
verdict                   = KEEP_SHADOW
automatic_promotion       = false
```

Signal Dev PAPER remained healthy after cutover:

```text
evaluated_at          = 2026-10-02T10:49:48.751250Z
status                = PASS_WITH_BLOCKED_ROWS
lifecycle_error_count = 0
live_order_change     = false
```

### Status semantics

```text
P1.5 source implementation       = DONE
P1.5 exact-SHA runtime cutover   = DONE
P1.5 natural scheduler cycle     = DONE
P1.5 forward evidence cohort     = ACTIVE_COLLECTING / WAIT_FORWARD_SAMPLE
P1.5 first eligible registration = PENDING
P1.5 manual conversion review    = PENDING >=30 resolved-6h rows
```

The engineering repair is deployed and operating. Full P1.5 evidence acceptance is intentionally not marked final until the first genuinely post-watermark eligible episode is registered once; no synthetic or historical episode will be used to satisfy that gate.

Canonical runtime receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_P1_5_SONAR_BS_CONVERSION-7006b290-20261002T101600Z/deploy.receipt.txt`

## Forward cohort manual-review closeout — 2026-10-03

The historical cutover notes above are preserved as deployment provenance. The P1.5 forward cohort has now completed its bounded collection and manual conversion review.

```text
COHORT_COUNT                  = 60 / 60
RESOLVED_6H_COUNT             = 60 / 60
REVIEW_SAMPLE_SUFFICIENT      = true
RUNTIME_VERDICT               = READY_FOR_MANUAL_CONVERSION_REVIEW
+4_WITHIN_6H                  = 14 / 60
+8_WITHIN_6H                  = 6 / 60
OPPORTUNITY_SEEN              = 44
GENERATION_SEEN               = 34
ENTRYABLE_SEEN                = 20
QUALIFIED_SEEN                = 7
CANONICAL_READY_SEEN          = 7
PAPER_ADMITTED                = 0
PAPER_SUPPRESSED              = 6
```

Winner conversion before first +4:

```text
Unified Opportunity before +4 = 12 / 14
Generation before +4          = 5 / 14
Entryable before +4           = 4 / 14
Qualified before +4           = 2 / 14
Canonical READY before +4     = 2 / 14
PAPER admitted before +4      = 0 / 14
```

Manual-review conclusion:

```text
SONAR DETECTION                = KEEP
DIRECT SONAR -> ENTRY          = REJECT
OPPORTUNITY -> GENERATION      = REPAIR PRIORITY #1
ENTRYABLE -> QUALIFICATION     = REPAIR PRIORITY #2
FAST PAPER ADMISSION           = KEEP FOR NOW
SONAR PROMOTION                = NOT YET
SONAR RETIRE                   = NO
```

Detailed forensic findings, acceptance gates, explicit non-actions, and staged S1-S6 repair plan are frozen in:

`docs/releases/SPOT_V4_SONAR_P1_5_MANUAL_REVIEW_AND_REPAIR_PLAN_2026-10-03.md`

This closeout does not change Strategy, Entry, Qualification, Canonical READY, PAPER, Telegram, BE, or LIVE authority.