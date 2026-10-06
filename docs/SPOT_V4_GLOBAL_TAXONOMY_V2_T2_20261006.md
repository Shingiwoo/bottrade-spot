# Spot V4 — Global Taxonomy V2 — T2 Proposal Evidence Layer — 2026-10-06

Status: **SOURCE VALIDATED / RESEARCH ONLY / PROPOSAL-ONLY**

## Purpose

T2 creates a strict evidence-to-proposal layer for Global Taxonomy V2.

It does not classify unresolved symbols by ticker-name heuristics and it does not write canonical taxonomy rows.

## Source audit result

The current repository does not contain a trustworthy broad external category/sector metadata source for the 372 unresolved active symbols.

Therefore T2 ships the proposal engine and evidence contract first.

Runtime baseline with an empty evidence bundle:

```text
ACTIVE_UNIVERSE                       = 405
EVIDENCE_ACCEPTED                     = 0
EVIDENCE_REJECTED                     = 0
SYMBOLS_WITH_EVIDENCE                 = 0
PROPOSALS                             = 0
PROPOSAL_EVIDENCE_COVERAGE_PCT        = 0.0
CANONICAL_RESOLUTION_COVERAGE_PCT     = 8.148148148148149
CANONICAL_CLASSIFICATION_COVERAGE     = null
SOURCE_GAP                            = NO_EVIDENCE_BUNDLE_ROWS
```

This is intentional. No evidence means no proposal.

## Sector framework

T2 defines the Section 26.4 sector framework without assigning symbols automatically:

```text
L1 / L2 / Scaling
AI / Data / Compute
DeFi
DEX / Trading / Perps
Infrastructure / Web3 Infra
Interoperability / Bridges
Storage
Oracle
DePIN
RWA
Gaming / Metaverse
Meme / Meme Infra
Privacy
Payments
BTC Ecosystem
Staking / Restaking
Social / Consumer
Exchange / Launchpad Ecosystem
```

No `OTHER` sector exists.

## Evidence contract

Each evidence row must identify:

```text
symbol
source_id
source_url
source_type
retrieved_at
claim_type
claim_basis
```

Optional provenance:

```text
source_timestamp
source_hash
```

Membership evidence adds:

```text
primary_sector_claim
secondary_sector_claims[]
```

Exclusion evidence adds:

```text
exclusion_reason_claim
```

Rejected evidence reasons are explicit.

## Proposal semantics

Valid evidence may create:

```text
CLASSIFICATION proposal
EXCLUSION proposal
AMBIGUOUS proposal
```

A proposal always has:

```text
canonical_write = false
taxonomy_confidence = null
review_status = PROPOSED | AMBIGUOUS_REVIEW_REQUIRED
```

Conflicting primary-sector sources do not get resolved automatically.

A classification claim and exclusion claim for the same symbol also becomes ambiguous review.

## Hard prohibitions

T2 rejects or forbids:

```text
TICKER_NAME_HEURISTIC
GENERIC_OTHER_BUCKET
PRICE_BEHAVIOR_AS_SECTOR_IDENTITY
UNSOURCED_MODEL_GUESS
UNKNOWN_PRIMARY_SECTOR
UNKNOWN_SECONDARY_SECTOR
PRIMARY_DUPLICATED_IN_SECONDARY
```

## Canonical coverage boundary

Proposal evidence does not alter T1 coverage.

```text
canonical universe resolution coverage
→ unchanged

canonical taxonomy classification coverage
→ remains null until eligibility resolution is complete
```

Proposal evidence coverage is a separate research metric.

## Deployment boundary

The T2 cutover is research-only:

- exact-SHA;
- preserves `evidence_input.jsonl` byte-for-byte;
- no Web restart;
- no Paper timer change;
- no new scheduler;
- no canonical registry mutation;
- rollback restores prior T2 outputs and app files.

## Verification

```text
T2 targeted regression      = 17 PASS
Empty-evidence preview      = PASS
Full Capital Rotation + T2  = 124 PASS / 1 SKIP
Cutover bash syntax         = PASS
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

Populate evidence bundles in reviewed batches from documented sources.

Evidence ingestion must remain separate from canonical approval. T3 review decides whether a proposal becomes canonical, changes secondary memberships, becomes an explicit exclusion, or stays unresolved.
