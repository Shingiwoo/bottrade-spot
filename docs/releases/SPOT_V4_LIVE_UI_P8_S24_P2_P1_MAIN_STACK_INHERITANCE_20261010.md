# BOTTRADE-SPOT — P8-S24 P2 Inherits P1's Current Main / Custom Plan V2

**Date:** 2026-10-10 WIB; bounded session max 20 minutes. **Source-only Draft integration; no production deployment or merge to main.**

## Source and authority

- Repo `Shingiwoo/bottrade-spot`, P2 Draft PR #1058 pre-integration SHA `12d715ecaea0fac8328ac2c666f9af72bec3fc06` on Draft P1 #1057. Updated reviewed P1 Draft SHA `d327930a8894b5c59de05d5d58b21aee4ea2f81b` incorporates exact immutable current `main` SHA `1b589bf4b06f613958e9875bc47627138b9cc4e6` via P1's own 2-parent merge.
- `docs/canonical/CHANGE_CONTROL.md` and `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md` remain authoritative. Existing BS owns selection and canonical READY; BE owns execution; Web P1/P2 remains presentation/read-only. The canonical FAST/MEDIUM/SWING lane must come from exact current BS generation; never map legacy HOLD to SWING, and no synthetic READY from research/visual rows.

## P2 source-only merge mechanics

- Isolated VPS git worktree `/mnt/spot/ext/tmp/spot-live-ui-p8-s24-20261010/p2` from exact P2 base, fetched P1 SHA and performed `git merge --no-commit --no-ff <P1 SHA>`.
- **0 conflicts**. The merged diff consists only of P1's inherited `main` Custom Plan Lane Stage V2 source and tests, `CHANGELOG`, docs plus P1's new S24 release note. P2's original canonical Lane DOM/JS/CSS sources need no manual conflict resolution.
- P2 source-specific acceptance was performed under QA-only Python dependencies; `PAPER_TRADING=true`, `LIVE=false`, `BLOCK_LIVE_ORDER=true`: P1 Menu/V4 ops-trio + Market Movers, P2 exact lane, FUI2B decision board, WIB macro, Custom Plan V2 and Workspace Custom Plan: **71/71 PASS**. `node --check` root and Workspace, Python compile Web/tracker, and Git diff whitespace checks PASS.

## Pre-existing historical UI tests must not be hidden

- Broad eight-suite run including old FUI2A and FUI2C: **82 PASS / 5 FAIL**. All five failing node IDs are legacy FUI2A one-screen order/old selection API/old asset revisions and one FUI2C old asset revision.
- Crucially, *exact same* FUI2A/FUI2C set run on an isolated copy of **original P2 SHA**, without the P1-main merge: **11 PASS / 5 FAIL**. Same two suites on merged P2: **11 PASS / 5 FAIL**, **identical five failed node IDs, 0 newly failing IDs**. Those historical assertions were already stale under V4; do not call full P2 repository QA pass or edit runtime business logic to satisfy them. P3's later S22 QA work has already reconciled the corresponding V4 tests on P3 head.

## Remaining blockers

- P3 Draft #1060 must inherit this exact new P2 merge SHA and revalidate its own P3 Web, Custom Plan, canonical gate, and full repo suite. Do not fast-forward/force-push any branch without verifying remote expected SHA.
- P8-S23 full latest P3 source test: **5,009 PASS / 1 FAIL**, only the **strict S7 frozen exact-source replay**, unchanged. PR stack merge to main, natural executable READY with fresh ask/depth/size, independent S7 holdout/successor approval, exact SHA browser acceptance, and deployment rollback receipt remain **PENDING**.

## Change control

```text
CHANGE_ID=SPOT_V4_P8_S24_P2_INHERITS_P1_MAIN_20261010
PLAN=P8_STACKED_DRAFT_RECONCILIATION
SECTOR_OWNER=EXISTING_SPOT_V4_WEB_CANONICAL_LANE_P2
CHANGE_TYPE=CAUSAL_INTEGRATION_OF_ALREADY_REVIEWED_P1_AND_MAIN_INTO_DRAFT_P2
CANONICAL_BEHAVIOR_CHANGE=NO_NEW_POLICY
DIRECTLY_AFFECTED=P2_DRAFT_ANCESTRY_MAIN_CUSTOM_PLAN_V2_INHERITANCE_AND_RELEASE_DOC
INDIRECTLY_AFFECTED=P3_DRAFT_UPSTREAM_ANCESTRY
EXPLICITLY_UNCHANGED=BS_READY,BE,PAPER_RUNTIME,TELEGRAM,STRATEGY,PROFILE,SCHEDULERS,LIVE_ORDER,S7_FROZEN_FIXTURE
INPUT_CONTRACT_CHANGE=NO_NEW_CONTRACT
OUTPUT_CONTRACT_CHANGE=NO_NEW_CONTRACT
SCHEMA_VERSION_BEFORE=P2_DRAFT_EXISTING
SCHEMA_VERSION_AFTER=INHERITED_MAIN_V2_SOURCE_NO_NEW_CANONICAL_AUTHORITY
RESEARCH_EVIDENCE=NONE_NEW
HOLDOUT=NONE_NEW
FORWARD_VALIDATION=NONE_NEW
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=12d715ecaea0fac8328ac2c666f9af72bec3fc06
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

**Final: P2-main-ancestry inherited without conflict; 71/71 targeted PASS; five pre-existing legacy FUI test failures still present on P2; NOT approved for production.**
