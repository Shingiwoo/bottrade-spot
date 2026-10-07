# Spot V4 — Global Taxonomy V2 — T6 Breadth / No-Double-Count Guards — 2026-10-07

Status: **SOURCE T6 VALIDATED / PRIMARY-ONLY BREADTH / EXHAUSTIVE FALSE / RUNTIME UNCHANGED**

## Purpose

T6 validates that canonical taxonomy membership can be consumed by Capital Rotation sector breadth without denominator corruption.

Canonical rules:

```text
PRIMARY sector
→ breadth denominator
→ leader density denominator
→ sector strength membership

SECONDARY sectors
→ context only
→ NEVER denominator
→ NEVER duplicate one symbol across breadth sectors

EXPLICITLY_EXCLUDED
→ not rotation eligible
→ not breadth member

ANCHOR_ONLY
→ benchmark / anchor context only
→ not follower breadth
```

This follows the Global Taxonomy V2 requirement that secondary membership must not cause breadth double-counting.

## T6 adapter

New source components:

```text
screener_v33/spot_v4/global_taxonomy_v2_t6.py
scripts/spot_v4_global_taxonomy_v2_t6.py
tests/test_spot_v4_global_taxonomy_v2_t6.py
```

T6 consumes the fully resolved T4/T5 canonical registry and emits a compatibility taxonomy for the existing Capital Rotation sector-map engine:

```text
taxonomy_mode = CANONICAL_PRIMARY_ONLY
membership_policy = PRIMARY_ONLY
secondary_membership_effect = CONTEXT_ONLY_NO_BREADTH_DENOMINATOR
coverage_complete = TRUE
exhaustive = FALSE
```

## Sector-map hardening

`capital_rotation_sector_map_v1.py` now supports explicit:

```text
excluded_symbols
active_anchor_only_symbols
external_anchor_symbols
membership_policy = PRIMARY_ONLY
```

Fail-closed guards reject:

```text
excluded symbol inside any sector
anchor-only symbol inside any sector
external anchor inside any follower sector
multi-primary membership under PRIMARY_ONLY policy
```

Coverage denominator is now:

```text
eligible active
=
active symbols
- explicitly excluded
- active anchor-only
```

rather than blindly using every active symbol.

## Real 405-symbol acceptance preview

Inputs:

```text
Capital Rotation memory snapshot = 2026-10-05T23:59:59.999000Z
Active universe                  = 405
T4/T5 canonical resolved         = 405 / 405
```

T6 result:

```text
ACTIVE                           = 405
ROTATION_ELIGIBLE_PRIMARY        = 390
EXPLICITLY_EXCLUDED              = 15
ACTIVE_ANCHOR_ONLY               = 0
EXTERNAL_ANCHOR_ONLY             = 1  (BTC)
PRIMARY_ASSIGNMENT_COUNT         = 390
UNIQUE_PRIMARY_MEMBERS           = 390
PRIMARY_DOUBLE_COUNT             = 0
SECONDARY_CONTEXT_ASSIGNMENTS    = 335
SECONDARY_USED_IN_BREADTH        = FALSE

SECTOR_MAP_ELIGIBLE              = 390
SECTOR_MAP_CLASSIFIED            = 390
SECTOR_MAP_EXCLUDED              = 15
SECTOR_MAP_UNCLASSIFIED          = 0
SECTOR_MAP_COVERAGE              = 100.0%
```

The only empty primary breadth sector is:

```text
BTC_CORE
```

This is expected: BTC is the external RS benchmark / market anchor and is not a follower row in the 405-symbol Capital Rotation memory.

## Coverage-state correction

Legacy sector-map semantics previously reported:

```text
exhaustive=false
→ PARTIAL_EXPLICIT_UNCLASSIFIED
```

even when unclassified count was already zero.

T6 hardening changes this to:

```text
unclassified > 0
→ PARTIAL_EXPLICIT_UNCLASSIFIED

unclassified = 0 and exhaustive = false
→ COMPLETE_COVERAGE_AUDIT_PENDING

exhaustive = true
→ EXHAUSTIVE
```

Therefore current source preview is:

```text
taxonomy_coverage_state = COMPLETE_COVERAGE_AUDIT_PENDING
promotion_eligible = FALSE
promotion_blocked_reason = NON_EXHAUSTIVE_TAXONOMY
```

This prevents 100% coverage from being misreported as final exhaustive validation.

## Leader density / breadth denominator

Because the generated sector taxonomy contains each eligible symbol exactly once:

```text
sum(primary sector member counts) = 390
unique primary members             = 390
double-count                       = 0
```

Leader density and all existing breadth thresholds are therefore computed only over primary membership for T6.

Secondary memberships remain available in:

```text
secondary_context
```

but are not passed into the sector-map denominator.

## Validation

```text
T6 + sector-map targeted regression = 15 PASS
Full Capital Rotation + Global Taxonomy = 375 PASS / 1 SKIP

Real 405-symbol preview:
ACTIVE = 405
ELIGIBLE = 390
CLASSIFIED = 390
EXCLUDED = 15
UNCLASSIFIED = 0
COVERAGE = 100.0
PRIMARY_DOUBLE_COUNT = 0
SECONDARY_USED_IN_BREADTH = FALSE
EXCLUDED_OVERLAP = []
EXTERNAL_ANCHOR_OVERLAP = []
```

## Authority boundary

```text
taxonomy_exhaustive = FALSE
decision_authority = NONE
execution_effect = NONE
runtime_mutation = NO
READY_MUTATION = NO
PAPER_MUTATION = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
NEW_SCHEDULER = NO
```

## Next

T6 is complete when this PR is merged.

Next phase:

```text
T7 confidence + provenance audit
→ every resolved taxonomy row receives audited confidence
→ HIGH + MEDIUM >= 95%
→ LOW <= 5%
→ source / decision / evidence provenance completeness
→ no fabricated confidence
```

Only after T7, T8 replay, and T9 negative controls pass may T10 set `taxonomy_exhaustive=true`.
