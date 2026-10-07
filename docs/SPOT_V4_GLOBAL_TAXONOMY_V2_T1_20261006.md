# Spot V4 — Global Taxonomy V2 — T1 Universe Resolution Baseline — 2026-10-06

Status: **SOURCE VALIDATED / RESEARCH ONLY / NO TRADING AUTHORITY**

## Purpose

T1 freezes the current active universe into a deterministic resolution registry before broad classification begins.

This tranche does **not** attempt to classify the remaining universe automatically.

## Input snapshot

```text
Memory snapshot at        = 2026-10-05T23:59:59.999000Z
Active universe           = 405
Legacy classified active  = 33
Legacy excluded active    = 0
Pending classification    = 372
```

## Resolution semantics

Every active symbol is represented exactly once as one of:

```text
CLASSIFIED
EXCLUDED
PENDING_CLASSIFICATION
```

Current T1 output:

```text
CLASSIFIED             = 33
EXCLUDED               = 0
PENDING_CLASSIFICATION = 372
```

No unresolved symbol is silently assigned to `OTHER`.

## Coverage accounting

```text
UNIVERSE_RESOLUTION_COVERAGE
= (classified + explicitly_excluded) / active_universe
= 33 / 405
= 8.148148148148149%
```

The canonical `TAXONOMY_CLASSIFICATION_COVERAGE` is intentionally **null** at T1 because the eligible-rotation denominator is not yet fully resolved.

For diagnostics only:

```text
CLASSIFICATION_AGAINST_ACTIVE_UNIVERSE = 33 / 405 = 8.148148148148149%
```

This prevents unresolved exclusions from being silently counted as eligible.

## Legacy carry-forward policy

The 33 currently classified active symbols are carried into T1 as:

```text
resolution_status    = CLASSIFIED
eligible_for_rotation= true
review_status        = LEGACY_CARRIED_FORWARD
taxonomy_confidence  = null
```

No HIGH/MEDIUM/LOW confidence is fabricated before V2 review.

## Pending review queue

All other active symbols are emitted as:

```text
resolution_status     = PENDING_CLASSIFICATION
eligible_for_rotation = null
primary_sector        = null
secondary_sectors     = []
taxonomy_confidence   = null
review_status         = REVIEW_REQUIRED
```

The CLI writes:

```text
latest.json
registry.jsonl
pending_review.jsonl
```

## Deterministic provenance

Inputs are persisted with file SHA256.

The registry itself has a deterministic SHA256 over the ordered symbol records.

Reference preview:

```text
REGISTRY_SHA256 = 1709d3602c4f229929ceacba2ce9da165bf6f885cd922e6dd1012405add85852
```

## Exhaustive boundary

T1 always emits:

```text
exhaustive             = false
anti_other_bucket_rule = true
```

No code in T1 can set exhaustive=true.

## Verification

```text
Targeted regression = 18 PASS
Runtime preview      = PASS
Full CR + T1 suite   = 115 PASS / 1 SKIP
Active               = 405
Classified           = 33
Pending              = 372
Resolution coverage  = 8.148148148148149%
Classification cover = null / PENDING_ELIGIBILITY_RESOLUTION
```

## Authority

```text
DECISION_AUTHORITY = NONE
EXECUTION_EFFECT = NONE
READY_MUTATION = NO
PAPER_MUTATION = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
```

## Next tranche

T2 may generate **proposed** memberships from documented evidence sources, but proposals must remain separate from canonical classification until reviewed.
