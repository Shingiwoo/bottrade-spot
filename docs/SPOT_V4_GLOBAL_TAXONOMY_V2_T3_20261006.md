# Spot V4 — Global Taxonomy V2 — T3 Review Layer — 2026-10-06

Status: **SOURCE VALIDATED / RESEARCH ONLY / REVIEW-ONLY**

## Purpose

T3 implements the review layer required by Section 26.6 for ambiguous and multi-sector proposals.

T3 does not write canonical taxonomy. Canonical PRIMARY/SECONDARY support remains T4, and canonical exclusion semantics remain T5.

## Review actions

Allowed review actions:

```text
ACCEPT_PROPOSAL
SELECT_PRIMARY
ACCEPT_EXCLUSION
REJECT_PROPOSAL
NEED_MORE_EVIDENCE
```

Each review row must include:

```text
symbol
decision_id
reviewer_id
reviewed_at
action
review_basis
```

Selection actions may add:

```text
selected_primary_sector
selected_secondary_sectors[]
selected_exclusion_reason
```

## Evidence boundary

Every accepted review must reference an existing T2 proposal.

Selected primary/secondary sectors must already exist in the T2 evidence for that symbol.

Selected exclusion reasons must already exist in T2 exclusion evidence.

T3 cannot invent a new sector or exclusion reason during review.

## Ambiguity handling

Generic ACCEPT_PROPOSAL is rejected for ambiguous T2 proposals.

Ambiguous sector proposals require explicit SELECT_PRIMARY.

Conflicting classification/exclusion evidence requires an explicit reviewed choice.

Duplicate review decisions for the same symbol are rejected.

## Canonical boundary

Every accepted T3 review emits:

```text
canonical_write = false
taxonomy_confidence = null
```

T3 output is a reviewed recommendation only.

It does not update:

- T1 canonical registry;
- Capital Rotation sector map;
- taxonomy exhaustive status;
- READY / PAPER / Telegram / BE / LIVE.

## Current runtime baseline

T2 currently has no evidence rows and therefore no proposals.

Expected T3 baseline:

```text
T2_PROPOSALS                  = 0
REVIEWED_SYMBOLS              = 0
PROPOSAL_REVIEW_COVERAGE_PCT  = 0.0
SOURCE_GAP                    = NO_T2_PROPOSALS_TO_REVIEW
CANONICAL_RESOLUTION_COVERAGE = 8.148148148148149%
CANONICAL_CLASSIFICATION      = null
```

This is expected and not treated as an error.

## Deployment boundary

The T3 cutover is research-only:

- exact-SHA;
- preserves review_input.jsonl byte-for-byte;
- no Web restart;
- no Paper timer change;
- no scheduler;
- no canonical registry mutation;
- rollback included.

## Verification

```text
Targeted T3 regression = 16 PASS
Runtime preview        = PASS
Full CR + T3 suite     = 134 PASS / 1 SKIP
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
NEW_SCHEDULER = NO
```

## Next step

After evidence bundles generate T2 proposals and T3 reviews exist:

```text
T4 → PRIMARY + SECONDARY canonical membership support
T5 → explicit canonical exclusion semantics
```

Neither T4 nor T5 may bypass T3 review evidence.
