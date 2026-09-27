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


---

## Phase-B 40 closeout — 2026-09-28

Phase-B A4 Strategy/Profile Integration research is complete.

```text
status = PASS_A4_RESEARCH_INTEGRATION
phase = PHASE_B_TOTAL40

frozen READY rows = 576
analytical overlays = 576
unique overlay signal ids = 576

strategy/profile annotation:
usable = 422
unusable/fail-closed = 154

runtime Expected Move mode = PRECALIBRATION
runtime mode change = false
automatic promotion = false
production promotion performed = false
```

### Phase-B Expected Move integration behavior

A4 consumes the accepted Phase-B A3.2 research matrix but does not convert any
research case into canonical target or exit authority.

Accepted selection counts:

```text
CALIBRATED_CASES_RESEARCH_READY_NOT_PROMOTED = 19
CALIBRATED_DISTRIBUTION_ONLY_BELOW_EDGE_FLOOR = 311
PRECALIBRATION_ROW_LOCAL_FALLBACK = 25
NO_CASE_CONTRACT_A3_2_OOS_FAIL_AND_NO_F2 = 44
NO_CASE_CONTRACT_A3_2_INSUFFICIENT_AND_NO_F2 = 21
NO_EXPECTED_MOVE_EVIDENCE = 156
```

The 19 research-ready overlays correspond to the only A3.2 research-ready
historical cell:

```text
MEDIUM / PULLBACK / PULLBACK_EXPANSION
```

They remain:

```text
selection = CALIBRATED_CASES_RESEARCH_READY_NOT_PROMOTED
tradable_case_contract_usable = false
promotion_allowed = false
```

No canonical TP, exit or BE behavior is changed.

### OOS-fail protection

A3.2 classified:

```text
FAST / BREAKOUT / FAST_EXPLOSIVE
= HISTORICALLY_CALIBRATED_OOS_FAIL
```

Current READY overlays hitting that cell:

```text
63
```

A4 does not consume that cell as a calibrated case. It either:

```text
uses exact frozen F2 row-local PRECALIBRATION fallback
or
emits no case contract when no F2 overlap exists
```

This preserves the recent-OOS fail as a hard research boundary.

### Below-minimum-edge protection

Current overlays on:

```text
FAST / PULLBACK / PULLBACK_EXPANSION
```

with A3.2 distribution below the 4% edge floor:

```text
311
```

remain distribution-only:

```text
CALIBRATED_DISTRIBUTION_ONLY_BELOW_EDGE_FLOOR
tradable_case_contract_usable = false
```

### F2 fallback

Frozen F2 PRECALIBRATION source:

```text
source rows = 153
current READY exact overlap = 153
plan-hash mismatch = 0
```

F2 remains a row-local research hypothesis only.

### Integration states

```text
CANONICAL_ONLY_STRATEGY_PROFILE_UNVERIFIED = 154
RESEARCH_INTEGRATED_DISTRIBUTION_ONLY_BELOW_EDGE = 311
RESEARCH_INTEGRATED_FORWARD_ONLY_OR_NO_HISTORICAL_CELL = 2
RESEARCH_INTEGRATED_NO_PROMOTION = 19
RESEARCH_INTEGRATED_PRECALIBRATION_FALLBACK = 90
```

### Independent immutability audit

For all 576 overlays:

```text
canonical plan snapshot hash failures = 0
overlay hash failures = 0
entry copy failures = 0
invalidation copy failures = 0
target copy failures = 0
exit copy failures = 0
```

Therefore A4 remains additive research interpretation only.

### Accepted provenance

```text
implementation PR = #439
accepted source Git SHA =
9b27339a76f95447ef43ac4701bb3eef6cd037c5

runtime output =
/mnt/spot/ext/research/spot_v4_a4_phase_b_40_v1

READY snapshot SHA256 =
775c9d69ba27f52b999e6852b49e18ec9719f4c84705a8762c60e771f164fb27

A3.2 cell file SHA256 =
f154fccca636c8967bf52e415fc9da6a588e8745ff794d510f272aa9be11d73c

A3.2 manifest SHA256 =
256dabb4aee3b74961535f8ae93beb7a06ee344e435686b15b1f22db731ed7ea

A3.2 calibration semantic SHA256 =
69cd9cbe2bdabdbf8c5158b8ef9327b538ac78ae390a40c26f73ca7e5186b6fc

overlay semantic SHA256 =
9ae688965f44e0b5cccb0a056cc5c124eea920dffe9da9e7786ce7077633a5f1

overlay file SHA256 =
1006c33120d2db8c39ab6cf75784d929cc1dff70bf81007ba3981ace08c492b2

summary SHA256 =
6df65bebc11929c2f53c700391e63db6f3da92f19b7592803728efb9c213e514

manifest SHA256 =
92c5f2b18f3b1bd9425b4d1102546a3676c39e97747edce68a2493d2ce7072ff
```

### Runtime boundary

```text
decision authority = NONE
execution effect = NONE
canonical strategy/profile promotion = false
canonical Expected Move promotion = false
canonical target mutation = false
canonical exit mutation = false
READY/PAPER/Telegram/BE/live mutation = false
```

Final Production Review is now permitted under separate change control:

```text
FINAL PRODUCTION REVIEW
= READY_WITH_ZERO_AUTO_PROMOTION
```
