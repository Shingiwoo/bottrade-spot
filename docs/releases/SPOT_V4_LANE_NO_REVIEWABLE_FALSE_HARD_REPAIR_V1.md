# Spot V4 — Lane No-Reviewable False-Hard Repair V1

Status: **PASS_PRODUCTION_ACTIVATION**
Date: 2026-09-25

## Problem

Fresh Rotation opportunities such as ACHUSDT and PIXELUSDT reached Phase 5 `ENTRYABLE_RESEARCH_CANDIDATE`, while exact Phase-6 evidence returned `WAIT_STRATEGY_PROFILE / NO_REVIEWABLE_MATCH`.

The Final Qualification sanitizer previously collapsed every non-verified Lane evidence state into `CANONICAL_LANE_EVIDENCE_IGNORED_UNVERIFIED`. Phase 10A did not have an explicit taxonomy rule for that reason, so the unknown-code fail-closed rule surfaced it as `HARD / FIX_REQUIRED`.

That presentation was too strong for a normal no-reviewable-owner requalification state.

## Root cause

The underlying causal evidence was present and valid: exact opportunity/generation identity was present, exact market-context identity was present, closed-bar feature construction passed, and no future/outcome source was read.

For ACHUSDT and PIXELUSDT the Strategy Matrix produced `matched_cells=[]`, `reviewable_matches=[]`, `NO_REVIEWABLE_MATCH`, `lane=null`, and `causal_identity_verified=false`.

Canonical Lane must therefore remain absent and Canonical READY must remain blocked. The defect was blocker semantics/explainability, not permission to force a Lane value.

## Repair

Final Qualification schema advances `SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1` from `1.2.0` to `1.2.1`.

The sanitized annotation now preserves `source_evidence_status` and `source_reason_codes[]`.

Normal current-generation Strategy Matrix requalification reasons `NO_REVIEWABLE_MATCH`, `INCOMPATIBLE_REVIEWABLE_STRATEGY_FAMILIES`, and `PROFILE_NOT_REVIEWABLE` map to `WAIT_REVIEWABLE_LANE` and canonical reason `CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE`.

Phase 10A taxonomy advances `SPOT_V4_BLOCKER_TAXONOMY_RESEARCH_V1` from `1.0.0` to `1.0.1`.

The new reason is classified as `RESEARCH`, `canonical_block=true`, `research_continuation=CONTINUE`, origin `P6`.

True integrity failures remain hard and are explicitly registered: `CANONICAL_LANE_EVIDENCE_IGNORED_UNVERIFIED` and `CANONICAL_LANE_MISSING_OR_INVALID` remain `HARD / FIX_REQUIRED`.

## Exact production-state replay before deploy

Using current production state as read-only input with the patched modules:

- ACHUSDT → `WAIT_REVIEWABLE_LANE`, `CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE`, `RESEARCH / CONTINUE`, `canonical_block=true`.
- PIXELUSDT → `WAIT_REVIEWABLE_LANE`, `CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE`, `RESEARCH / CONTINUE`, `canonical_block=true`.
- Synthetic true-unverified Lane → `HARD / FIX_REQUIRED / taxonomy_known=true`.

Direct assertions: **PASS**.

## Unchanged authority

No Lane inference change, Strategy/Profile promotion, Entry change, Target/Exit change, READY bypass, existing READY rewrite, Paper execution change, Telegram authority change, BE change, live-order change, timer, or service is introduced.

A coin without a reviewable Lane owner remains blocked from Canonical READY until a future exact-generation requalification produces valid Lane evidence.

## Binance documentation check

The current official Binance Spot API documentation was checked before this repair. The repair introduces no new endpoint or market-data fetch. Existing public Spot market-data use remains within the supported `/api/v3` market-data surface.

## Deployment acceptance

Production deployment must prove exact Git SHA, runtime source parity, natural Unified BS cycle exit 0, false-HARD removal for the same causal condition, `canonical_block=true`, no READY bypass, true-integrity Lane reasons remaining HARD/FIX_REQUIRED, deployment receipt, and Git closeout.
## Production activation closeout

Implementation PR `#310` was merged and deployed from exact SHA `da43232d2aecef1c497baebbc028a132b34b6c6c`.

Runtime acceptance:

```text
RUNTIME_PARITY                  = 2/2 PASS
RUNTIME_COMPILE                 = 2/2 PASS
NATURAL_UNIFIED_BS_CYCLE        = PASS
NATURAL_SERVICE_EXIT            = 0
NEW_TIMER                       = NO
NEW_SERVICE                     = NO
SERVICE_RESTART                 = NO
ROOT_REQUIRED                   = NO
```

Natural post-deploy state:

```text
ACHUSDT:
  qualification_status          = WAIT_LANE_EVIDENCE
  source_evidence_status        = WAIT_STRATEGY_PROFILE
  source_reason                 = NO_REVIEWABLE_MATCH
  reason                        = CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE
  lane                          = null
  canonical_ready               = false

PIXELUSDT:
  qualification_status          = QUALIFIED_RESEARCH_CANDIDATE
  source_evidence_status        = IDENTITY_EVIDENCE_VERIFIED
  lane                          = FAST
  canonical_ready               = true
```

PIXEL changed naturally because the later exact-generation evidence producer resolved a reviewable owner. The repair did not infer or inject `FAST`.

At acceptance, three current opportunities carried `CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE`, while zero carried the old generic `CANONICAL_LANE_EVIDENCE_IGNORED_UNVERIFIED` reason.

Post-cycle replay with the exact deployed runtime taxonomy classified the current no-reviewable examples (ACEUSDT, ACHUSDT, FETUSDT) as:

```text
blocker_class         = RESEARCH
research_continuation = CONTINUE
canonical_block       = true
taxonomy_known        = true
canonical_gate_bypassed = false
```

The true-unverified control remains `HARD / FIX_REQUIRED / taxonomy_known=true`.

Deployment receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_LANE_NO_REVIEWABLE_FALSE_HARD_REPAIR_V1.deploy.receipt.txt`
