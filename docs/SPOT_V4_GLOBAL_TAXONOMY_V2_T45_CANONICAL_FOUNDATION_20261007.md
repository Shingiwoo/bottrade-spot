# Spot V4 — Global Taxonomy V2 — T4/T5 Canonical Foundation — 2026-10-07

Status: **SOURCE FOUNDATION VALIDATED / CANONICAL PREVIEW 98.0247% / RUNTIME UNCHANGED**

## Purpose

This phase starts canonical T4/T5 semantics after T2/T3 source closure.

It does not promote taxonomy_exhaustive and does not change Capital Rotation authority.

## Canonical contract

```text
T4 = canonical PRIMARY + SECONDARY membership
T5 = explicit canonical exclusion
T6+ = breadth / confidence / replay / negative-control validation
```

The source preview remains:

```text
DECISION_AUTHORITY = NONE
EXECUTION_EFFECT = NONE
RUNTIME_MUTATION = NO
taxonomy_exhaustive = FALSE
```

## Anchor semantics

The canonical handoff requires explicit BTC / ETH handling.

```text
BTCUSDT
PRIMARY = BTC_CORE
ROLE = MARKET_ANCHOR_RS_BENCHMARK
ROTATION_SCORING = ANCHOR_ONLY
RS_BENCHMARK = YES

ETHUSDT
PRIMARY = L1_SMART_CONTRACT
SECONDARY = STAKING_RESTAKING
ROLE = MARKET_ANCHOR_SECTOR_LEADER
ROTATION_SCORING = YES
```

BTC is external to the 405-symbol Capital Rotation memory because historical memory intentionally removes BTC from follower rows and uses it as the RS benchmark. It is therefore represented in a separate canonical anchor registry rather than silently changing the 405-symbol rotation denominator.

## T4/T5 builder

New source components:

```text
config/spot_v4_global_taxonomy_v2_anchor_policy.json
screener_v33/spot_v4/global_taxonomy_v2_t45.py
scripts/spot_v4_global_taxonomy_v2_t45.py
tests/test_spot_v4_global_taxonomy_v2_t45.py
```

The sector framework now explicitly supports:

```text
BTC_CORE
L1_SMART_CONTRACT
```

No generic OTHER bucket is introduced.

## Current canonical preview

Built from:

```text
Frozen T1 active universe = 405
Source T3 reviewed inputs = 397
```

Result:

```text
ACTIVE_UNIVERSE            = 405
CLASSIFIED                 = 382
EXPLICITLY_EXCLUDED        = 15
PENDING_CANONICAL_REVIEW   = 8
RESOLVED                   = 397
EXTERNAL_ANCHORS           = 1
UNIVERSE_RESOLUTION        = 98.0246913580247%
TAXONOMY_CLASSIFICATION    = NULL / pending eligibility resolution
EXHAUSTIVE                 = FALSE
```

## Eight remaining canonical-review gaps

These eight symbols exist only through legacy carried-forward taxonomy and have never passed a T3 reviewed evidence path:

```text
GTCUSDT
KMNOUSDT
NIGHTUSDT
NILUSDT
SENTUSDT
VTHOUSDT
WLDUSDT
ZAMAUSDT
```

Their legacy primary labels are intentionally **not** copied into the canonical primary field.

Instead:

```text
resolution_status = PENDING_CANONICAL_REVIEW
review_status = CANONICAL_REVIEW_REQUIRED
canonical = FALSE
```

This avoids converting stale legacy labels such as `AI_DATA` / `INFRASTRUCTURE` into canonical Global Taxonomy V2 membership without evidence review.

## Confidence boundary

T4/T5 does not fabricate confidence.

All resolved rows currently emit:

```text
taxonomy_confidence = null
confidence_status = PENDING_T7_AUDIT
```

Confidence distribution cannot satisfy exhaustive DoD until T7.

## Coverage semantics

Universe-resolution coverage is valid now:

```text
397 / 405 = 98.0246913580247%
```

Taxonomy-classification coverage remains undefined because the final eligible-rotation denominator is not deterministic until all 8 remaining symbols are reviewed as classification or exclusion.

## Validation

```text
Targeted T1/T2/T3/T45 = 22 PASS
Full Capital Rotation + Global Taxonomy = 363 PASS / 1 SKIP
Canonical preview build = PASS
BTC anchor semantics = PASS
ETH canonical override = PASS
OTHER bucket = PROHIBITED
Runtime mutation = NO
```

## Next action

```text
review 8 legacy-only symbols
→ canonical classification / explicit exclusion
→ PENDING_CANONICAL_REVIEW = 0
→ UNIVERSE_RESOLUTION_COVERAGE = 100%
→ then T6 breadth / duplicate guard
→ T7 confidence + provenance audit
→ T8 replay
→ T9 negative controls
→ T10 exhaustive=true only after all gates PASS
```
