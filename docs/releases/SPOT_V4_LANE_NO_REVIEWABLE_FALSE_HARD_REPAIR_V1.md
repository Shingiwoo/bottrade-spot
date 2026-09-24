# Spot V4 — Lane No-Reviewable False-Hard Repair V1

Status: **IMPLEMENTED / PRE-DEPLOY VALIDATION PASS**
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