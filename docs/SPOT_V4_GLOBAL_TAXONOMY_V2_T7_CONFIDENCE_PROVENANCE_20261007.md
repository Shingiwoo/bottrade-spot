# Spot V4 — Global Taxonomy V2 — T7 Confidence + Provenance Audit — 2026-10-07

Status: **SOURCE T7 PASS / CONFIDENCE 100% AUDITED / PROVENANCE 100% COMPLETE / EXHAUSTIVE FALSE**

## Purpose

T7 assigns evidence-backed confidence to every canonical taxonomy row and proves that every classification/exclusion can be traced back to reviewed source evidence.

Confidence is derived from source authority. It is not manually assigned per symbol to satisfy a coverage target.

## Confidence policy

```text
HIGH
= OFFICIAL_PROJECT_DOCUMENTATION
= OFFICIAL_PROJECT_WHITEPAPER
= OFFICIAL_PROJECT_REPOSITORY
= OFFICIAL_PROJECT_SUPPORT

MEDIUM
= OFFICIAL_PROJECT_WEBSITE
= OFFICIAL_EXCHANGE_ANNOUNCEMENT
= OFFICIAL_EXCHANGE_RESEARCH
= OFFICIAL_ECOSYSTEM_BLOG

LOW
= OFFICIAL_PROJECT_SOCIAL
```

If a symbol had multiple supporting sources, T7 would use the minimum authority grade across the evidence set.

Unknown / unsupported source types fail closed instead of receiving an inferred confidence.

## Provenance requirements

For T3-derived rows T7 verifies:

```text
canonical decision_id
→ exact T3 reviewed decision
→ exact source_evidence_sha256 list
→ exact T2 accepted evidence row
→ recomputed evidence hash matches
→ source_id present
→ source_url present and HTTP(S)
→ source_type present
→ claim_basis present
→ reviewer_id present
→ reviewed_at present
→ review_basis present
```

For one-time legacy canonical reviews:

```text
canonical decision_id
→ exact legacy canonical review
→ recomputed evidence fingerprint
→ source_url/source_type/claim_basis
→ reviewer metadata
→ exact canonical evidence hash
```

For BTC external anchor:

```text
canonical BTC anchor row
→ exact canonical anchor policy
→ primary / role / rotation_scoring / rs_benchmark parity
→ project-policy SHA256 recorded
```

ETH's canonical policy override is also explicitly audited through `policy_override_audited=true`.

## Real 405-symbol result

```text
ACTIVE_UNIVERSE                  = 405
AUDITED_ACTIVE_ROWS              = 405
CONFIDENCE_COVERAGE_PCT          = 100.0
PROVENANCE_COMPLETENESS_PCT      = 100.0
PROVENANCE_FAILURES              = 0

HIGH                             = 277
MEDIUM                           = 127
LOW                              = 1
HIGH_PLUS_MEDIUM                 = 404

HIGH_PLUS_MEDIUM_PCT             = 99.75308641975309
LOW_PCT                          = 0.24691358024691357

EXTERNAL_ANCHORS_AUDITED         = 1
BTC_ANCHOR_CONFIDENCE            = HIGH
ETH_POLICY_OVERRIDE_AUDITED      = YES
```

Required gates:

```text
HIGH + MEDIUM >= 95%  → PASS (99.7531%)
LOW <= 5%             → PASS (0.2469%)
ALL ACTIVE AUDITED    → PASS
PROVENANCE COMPLETE   → PASS
BTC ANCHOR AUDIT      → PASS
```

## LOW-confidence row

Only one active symbol is LOW:

```text
DOGSUSDT
source_type = OFFICIAL_PROJECT_SOCIAL
source = official DOGS community Telegram channel
```

T7 intentionally retains LOW because the canonical evidence is official social/community material rather than first-party technical documentation. It is not upgraded merely to improve aggregate metrics.

## Source-authority distribution

The underlying 397 T2 evidence rows before the eight legacy reviews use:

```text
OFFICIAL_PROJECT_DOCUMENTATION = 269
OFFICIAL_PROJECT_WEBSITE       = 102
OFFICIAL_EXCHANGE_ANNOUNCEMENT = 16
OFFICIAL_EXCHANGE_RESEARCH     = 4
OFFICIAL_PROJECT_REPOSITORY    = 2
OFFICIAL_PROJECT_SUPPORT       = 1
OFFICIAL_ECOSYSTEM_BLOG        = 1
OFFICIAL_PROJECT_WHITEPAPER    = 1
OFFICIAL_PROJECT_SOCIAL        = 1
```

The eight legacy canonical reviews add:

```text
OFFICIAL_PROJECT_DOCUMENTATION = 4
OFFICIAL_PROJECT_WEBSITE       = 4
```

All source evidence has required URL, source identifier / review decision, and claim basis.

## Integrity safeguards

T7 fails closed on:

```text
tampered evidence SHA256
unresolved evidence hash
canonical ↔ T3 evidence-hash mismatch
decision-id mismatch
symbol mismatch
missing source URL / type / basis
missing reviewer metadata
unsupported source type
missing policy override provenance
BTC anchor-policy mismatch
incomplete canonical row
```

## Validation

```text
T7 targeted regression                    = 14 PASS
Full Capital Rotation + Global Taxonomy   = 389 PASS / 1 SKIP
Real 405-symbol T7 preview                 = PASS

ALL_ACTIVE_ROWS_AUDITED                    = TRUE
PROVENANCE_COMPLETE                        = TRUE
HIGH_PLUS_MEDIUM_THRESHOLD_PASS            = TRUE
LOW_THRESHOLD_PASS                         = TRUE
EXTERNAL_ANCHOR_AUDIT_PASS                 = TRUE
```

## Authority boundary

```text
T7_STATUS           = PASS
taxonomy_exhaustive = FALSE
decision_authority  = NONE
execution_effect    = NONE
runtime_mutation    = NO

READY_MUTATION      = NO
PAPER_MUTATION      = NO
TELEGRAM_MUTATION   = NO
BE_MUTATION         = NO
LIVE_ORDER_CHANGE   = NO
NEW_SCHEDULER       = NO
```

## Next

T7 passing does not make taxonomy exhaustive.

Next required phases:

```text
T8 historical sector replay
→ freeze taxonomy version per replay
→ no-lookahead sector membership
→ verify deterministic historical sector metrics

T9 negative controls
→ detect false sector-strength / breadth artifacts
→ verify exclusion and secondary-sector safeguards under adverse fixtures

T10 final exhaustive gate
→ only after T8 + T9 PASS
→ taxonomy_exhaustive = TRUE
```
