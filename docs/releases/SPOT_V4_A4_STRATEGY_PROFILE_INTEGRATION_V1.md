# Spot V4 A4 Strategy/Profile Integration V1

Date: 2026-09-26

Status: **PASS_A4_RESEARCH_INTEGRATION**

A4 is a research overlay only. It does not replace or mutate the immutable
canonical BS plan.

## Purpose

Formalize the analytical chain:

```text
Lane
→ Strategy
→ Profile
→ Expected Move evidence
→ Magnitude context
→ Entry
→ Invalidation
→ Target map annotation
→ Continuation capacity
→ Exit / capture status
```

while preserving:

```text
BS canonical plan = unchanged
BE execution contract = unchanged
```

## Frozen input

The A4 run freezes the exact canonical READY feed consumed:

```text
READY rows = 401
snapshot SHA256 =
bd8e0131bb6acaa763fefd7ed8b79c96814f2a9119d25f48470da8afc4be1b11
```

All 401 READY rows produce exactly one A4 overlay.

## Strategy/Profile authority

Strategy/profile remains research-only.

A research annotation is usable only when:

```text
status = AVAILABLE_EXACT_IDENTITY
used_for_decision = false
annotation lane = canonical plan lane
evidence_as_of <= canonical decision_at
```

Result:

```text
usable exact annotation = 247
unusable/fail-closed    = 154
```

The 154 fail-closed rows consist of:

```text
IGNORED_UNVERIFIED                  = 126
canonical lane still null/unpromoted = 28
```

The 28 older READY plans already have exact research strategy/profile evidence,
but their canonical lane is still null. A4 refuses to substitute the research
lane for a missing canonical lane.

## Expected Move selection

A4 applies the following precedence:

```text
A3.2 support-aware cell evidence
↓
if unsupported and exact frozen F2 row exists:
    F2 PRECALIBRATION row-local fallback
↓
otherwise:
    no Expected Move case contract
```

A3.2 below-floor evidence remains distribution-only. It is never converted to
a tradable case contract.

Current A4 selection counts:

```text
CALIBRATED_DISTRIBUTION_ONLY_BELOW_EDGE_FLOOR = 183
PROVISIONAL_CALIBRATED_CASES_NO_PROMOTION     = 14
PRECALIBRATION_ROW_LOCAL_FALLBACK              = 25
NO_CASE_CONTRACT_A3_2_INSUFFICIENT_AND_NO_F2  = 24
NO_EXPECTED_MOVE_EVIDENCE                      = 155
```

Frozen F2 overlap:

```text
F2 rows                = 153
READY/F2 exact overlap = 153
plan_hash mismatch     = 0
```

## Integration states

```text
RESEARCH_INTEGRATED_DISTRIBUTION_ONLY_BELOW_EDGE = 183
RESEARCH_INTEGRATED_PROVISIONAL_LOW_N             = 14
RESEARCH_INTEGRATED_PRECALIBRATION_FALLBACK       = 48
RESEARCH_INTEGRATED_FORWARD_ONLY_OR_NO_HIST_CELL  = 2
CANONICAL_ONLY_STRATEGY_PROFILE_UNVERIFIED        = 154
```

The two forward-only cells remain uncalibrated and do not acquire historical
authority through A4.

## Target map

A4 copies the canonical target ladder unchanged and adds research annotations
only.

Target-to-distribution bands are produced only for A3.2 cells with STRONG or
MODERATE support.

Insufficient-support development distributions are not used for target
annotation.

Canonical target values and order are unchanged.

## Exit / capture

Canonical exit remains unchanged:

```text
FULL_TP1_V1
```

A4 adds only research state labels such as:

```text
KEEP_CANONICAL_BASELINE_EXPECTED_MOVE_BELOW_EDGE_FLOOR
KEEP_CANONICAL_BASELINE_PENDING_PROMOTION_REVIEW
KEEP_CANONICAL_BASELINE_PRECALIBRATION
KEEP_CANONICAL_BASELINE_NO_PROMOTED_CASE_CONTRACT
```

No runner, trailing, allocation, stop, or target behavior is promoted.

## Independent immutability audit

For all 401 overlays:

```text
canonical plan hash failures = 0
overlay hash failures        = 0
entry copy failures          = 0
invalidation copy failures   = 0
target copy failures         = 0
exit copy failures           = 0
```

Therefore A4 is additive research interpretation only.

## Runtime state

```text
Expected Move runtime mode = PRECALIBRATION
runtime mode change        = false

decision authority          = NONE
execution effect            = NONE
automatic promotion         = false
strategy/profile promotion  = false
Expected Move promotion     = false
target mutation             = false
exit mutation               = false
READY mutation              = false
PAPER mutation              = false
Telegram mutation           = false
BE mutation                 = false
live order change           = false
```

## Artifacts

Runtime research directory:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_a4_strategy_profile_integration_v1
```

Artifacts:

```text
ready_feed_snapshot.json
analytical_overlay.jsonl
summary.json
manifest.json
A4_PHASE_A_CLOSEOUT_RECEIPT.txt
```

Provenance:

```text
IMPLEMENTATION_GIT_SHA =
3837b05be20edfef9fb5c900ab4402d01d7d7ca4

script SHA256 =
6bfa513652c846d20850f1c7d36ab43c5a34a43625bc8e26e14b65bb898a5851

overlay file SHA256 =
5b3d746c4337e4e30e18beac1fd545b41ca44759f7579a3f6cd4de4c0a158b82

summary SHA256 =
f813dcaca5a1a212e78a71d089dd6ddced59516051348a4d38d0485f19127edf

manifest SHA256 =
75deddef7ab051838f2d4cc6bdf530ce524f92bfbd479509833b3c128b389a72

closeout receipt SHA256 =
a3c8a75934475d6f86608fee34f905769fcffd5247e98f6ba5f24c0bf3d44f6c
```

## Binance verification

The official Binance Spot API and Binance public-data repositories were
rechecked before A4. A4 itself does not fetch market data; it consumes frozen
research evidence and immutable READY plans.

## Next boundary

A4 research integration is closed.

```text
FINAL PRODUCTION REVIEW
= READY_WITH_ZERO_AUTO_PROMOTION
```

The next review may assess whether any Expected Move / Strategy/Profile /
Magnitude / Target / Exit sector is eligible for promotion.

Current evidence says automatic promotion count is zero.
