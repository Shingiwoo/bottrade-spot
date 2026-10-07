# Spot V4 — Global Taxonomy V2 — T4/T5 Canonical Closure — 2026-10-07

Status: **SOURCE CANONICAL RESOLUTION 100% / EXHAUSTIVE FALSE / RUNTIME UNCHANGED**

## Scope

This phase closes the eight legacy-carried-forward symbols that had no T3 review path:

GTCUSDT, KMNOUSDT, NIGHTUSDT, NILUSDT, SENTUSDT, VTHOUSDT, WLDUSDT, ZAMAUSDT.

They are reviewed from first-party sources and are not copied from legacy labels.

## One-time legacy canonical review path

The eight symbols were already T1 legacy-classified and therefore were not part of the frozen T1 PENDING_CLASSIFICATION set that drove T2/T3 closure.

To avoid reopening the completed pending-stage semantics while still satisfying canonical review requirements, T4/T5 now supports a one-time auditable legacy canonical review input with these guards:

```text
symbol must exist in active T1
symbol must be LEGACY_CARRIED_FORWARD
symbol must NOT already have a T3 review
primary/secondary sectors must exist in Global Taxonomy V2 framework
OTHER is prohibited
source_url/source_type/claim_basis/reviewer/decision_id are required
duplicate review rows are rejected
```

## Canonical mappings

| Symbol | PRIMARY | SECONDARY |
| --- | --- | --- |
| GTCUSDT | INFRASTRUCTURE_WEB3_INFRA | SOCIAL_CONSUMER |
| KMNOUSDT | DEFI | — |
| NIGHTUSDT | PRIVACY | L1_L2_SCALING |
| NILUSDT | PRIVACY | AI_DATA_COMPUTE, INFRASTRUCTURE_WEB3_INFRA |
| SENTUSDT | AI_DATA_COMPUTE | INFRASTRUCTURE_WEB3_INFRA |
| VTHOUSDT | L1_L2_SCALING | INFRASTRUCTURE_WEB3_INFRA |
| WLDUSDT | SOCIAL_CONSUMER | L1_L2_SCALING, PAYMENTS |
| ZAMAUSDT | PRIVACY | INFRASTRUCTURE_WEB3_INFRA |

## Source basis

```text
GTC   = Gitcoin official GTC Token Center
KMNO  = Kamino official governance/staking + DeFi product suite
NIGHT = Midnight official data-protection blockchain docs
NIL   = Nillion official blind-computer/private compute docs
SENT  = Sentient Foundation official SENT tokenomics
VTHO  = VeChain official support docs describing VTHO gas on VeChainThor
WLD   = World official whitepaper / identity + financial network + World Chain
ZAMA  = Zama official Confidential Blockchain Protocol / FHE infrastructure
```

## Canonical closure result

```text
ACTIVE_UNIVERSE                   = 405
T3_REVIEWED_INPUTS                = 397
LEGACY_CANONICAL_REVIEWED_INPUTS  = 8
CANONICAL_REVIEWED_INPUTS         = 405

CLASSIFIED                        = 390
EXPLICITLY_EXCLUDED               = 15
PENDING_CANONICAL_REVIEW          = 0
RESOLVED                          = 405

UNIVERSE_RESOLUTION_COVERAGE_PCT  = 100.0
TAXONOMY_CLASSIFICATION_COVERAGE  = 100.0
CANONICAL_GAPS                    = 0
```

BTC remains a separate external canonical anchor:

```text
BTCUSDT = BTC_CORE / MARKET_ANCHOR_RS_BENCHMARK / ANCHOR_ONLY
```

ETH remains inside the active universe:

```text
ETHUSDT = L1_SMART_CONTRACT + STAKING_RESTAKING
ROLE = MARKET_ANCHOR_SECTOR_LEADER
ROTATION_SCORING = YES
```

## Confidence / exhaustive boundary

T4/T5 closure does not complete the full Global Taxonomy V2 DoD.

```text
taxonomy_confidence = null
confidence_status = PENDING_T7_AUDIT
taxonomy_exhaustive = FALSE
```

The exhaustive flag must remain false until:

```text
T6 breadth / primary-only denominator / secondary no-double-count
T7 confidence + provenance audit
T8 historical sector replay
T9 negative controls
T10 final exhaustive gate
```

## Validation

```text
T45 targeted tests = 8 PASS
Full Capital Rotation + Global Taxonomy = 367 PASS / 1 SKIP
Canonical preview = PASS
405 / 405 canonical reviewed inputs = PASS
Pending canonical review = 0
Universe resolution coverage = 100%
Taxonomy classification coverage = 100%
OTHER bucket = PROHIBITED
T3 overlap override = PROHIBITED
Non-legacy use of legacy review path = PROHIBITED
Decision authority = NONE
Execution effect = NONE
Runtime mutation = NO
```

## Runtime boundary

Production runtime remains at T2/T3 Batch 37 (297/297) until the exact sequential cutover chain is executed with the required privilege.

This PR does not deploy T4/T5 to production and does not alter READY, PAPER, Telegram, BE, live orders, or schedulers.

## Next

```text
T4/T5 = 405/405 RESOLVED
→ T6 breadth denominator + secondary double-count safeguards
→ T7 confidence/provenance audit
→ T8 historical replay
→ T9 negative controls
→ T10 exhaustive=true only if every gate passes
```
