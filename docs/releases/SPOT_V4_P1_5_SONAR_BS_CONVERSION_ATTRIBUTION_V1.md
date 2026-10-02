# Spot V4 — P1.5 Sonar→BS Conversion Attribution V1

Status: **SOURCE COMPLETE / PREDEPLOY VALIDATION PASS / RUNTIME CUTOVER PENDING**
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
