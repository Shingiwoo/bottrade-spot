# BOTTRADE-SPOT — P8-S15 Stacked P3 ↔ Main Integration Reconciliation (SOURCE ONLY)

Date: 2026-10-10 WIB, bounded session approx. 05:39–05:47 WIB. 20-minute ceiling enforced.

**Status: STAGED_INTEGRATION_SOURCE_QA_PASS; BROADER_REGRESSION_BLOCKED; P8_RELEASE_NOT_ACCEPTED; NO MAIN MERGE; NO PRODUCTION DEPLOY.**

## Baseline / exact provenance

- Main head observed before reconciliation: `1b589bf4b06f613958e9875bc47627138b9cc4e6` (PR #1059 Custom Plan V2 merged).
- Draft P3 #1060 baseline: `a17ef806550cf8002e51dee0ead98007bd14da34` (S14 browser 140/140, source 224/224). P2 #1058 and P1 #1057 remain separate Draft stacked ancestors.
- `main...P3` Git compare before reconciliation: diverged, 158 commits ahead, 17 commits behind, common base `89c1f33ddfb54557c859159d33e94d76ef935e85`. Counts describe commit history, NOT unmerged functional defects.
- QA-only checkout under `/mnt/spot/ext/tmp/spot-live-ui-p8-s15-20261010/repo`, with exact main ref fetched. No production paths, schedulers, BS owner, BE, PAPER, Telegram, or orders touched.
- Existing source-of-truth: `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`, `docs/canonical/CHANGE_CONTROL.md`, Master Plan V1.1. Read-only Web presentation remains subordinate to BS canonical READY, BE to execution.

## Conflict replay and precise resolution

A non-committing `git merge --no-commit --no-ff origin/main` detected precisely two content conflicts:

1. `spot_v4_web/static/candidate.html`: merged `main` retained legacy `candidate-workspace.js?v=alert3a5v2`; P3 had `?v=p3-copy-evidence-v4-20261009`, which includes newer exact-identity/Candidate Detail/Copy gating. Resolution: preserve the P3 version; keep its workspace CSS and root CSS `spot-live-ui-p3-s14-20261010` cache parity.
2. `tests/test_spot_v4_candidate_workspace_alert2_custom_plan_v1.py`: same legacy vs P3 script-token test conflict. Resolution: preserve P3 exact-token assertion AND its added `CUSTOM_PLAN_SCHEMA_V2` backward-compatibility safeguard.

Main's change to `CHANGELOG.md` was auto-merged; no other code conflicts occurred. Existing Custom Plan V2 code had been previously incorporated into P3; source code was confirmed byte-identical against P3-S14 for 8 critical blobs (`app.py`, `candidate_reconciliation.py`, root `index.html`/`app.js`/`app.css`, Workspace `candidate.html`/`candidate-workspace.js`, custom tracker script). **The integration changes no application/producer code relative to the reviewed S14 P3 source.**

No force push; this is a source-only integration of `main` into the **Draft P3 branch**, never a merge of any PR to `main`.

## Test evidence and negative controls

- Exact merged QA tree: P1/P2/P3 + FUI + historical Live UI + Custom Plan V2 + legacy Candidate Workspace Alert2: **234 passed, 0 failed**. Node `--check` (both UIs), Python compilation (`app.py`, reconciliation, tracker), Git whitespace PASS.
- Extended 60-file Web/Candidate/Focused/READY/Custom/PAPER selection was bounded with `--maxfail`. Initially blocked by absent QA-only pandas; installed only under isolated QA target; no installation to production runtime.
- **Differential forensic baseline**: original unmerged P3 commit `a17ef80...` yielded **424 passed, 18 failed**, stopped after the 18th failure. The merged QA tree produced **exactly the same 424 passed / 18 failed and exact same first 18 failed test IDs**. No new failure among those 18 first failure points. Do **not** call the broader test suite PASS, or generalize to later unexecuted tests.
- Failure families include stale literal asset-token expectations from older UI generations; a legacy alert deletion test harness now incompatible with async code; Custom Signal feed test expecting legacy `schema_version=1.1.0` although implementation presents `1.2.0`; historical FPI6 test requiring no horizontal scroll although V4 S14 intentionally requires scoped local scroll; paper/replay/resilience assertions not yet triaged. These were observed on P3 before main integration and must be investigated separately, not skipped/waived.
- P3 current `ENTRY NOW` remains fail-closed until genuine BS exact READY + independently verified executable ask/quantity/depth/freshness and zone. No synthetic READY created. No app/API/quote/READY authority semantics changed.

## Mandatory remaining gates

1. Triage all 18 legacy failures without suppressing tests; verify semantic tests vs genuinely obsolete presentation assertions using main/source historical behavior. Continue broad regression past `--maxfail` in a later bounded session.
2. Review P1 #1057 and P2 #1058 Draft ancestry and PR #1060 stack against `main` before merge. P3 source integration alone is not final PR or production acceptance.
3. Full regression across the 696 test files and browser final exact **approved integration/release SHA** are still NOT COMPLETE. Prior S14 Chromium 140/140 is evidence for byte-identical frontend, not a substitute for final release receipt.
4. No production Web deploy, rollback receipt, runtime hash parity, positive natural executable READY acceptance, or new order authority. All production cutovers remain blocked until approvals and acceptance.

## Change control impact

```text
CHANGE_ID=SPOT_V4_LIVE_UI_P8_S15_MAIN_RECONCILIATION_20261010
SECTOR_OWNER=WEB_PRESENTATION
CHANGE_TYPE=PATCH_SOURCE_BRANCH_INTEGRATION_AND_DOCUMENTATION
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=P3_DRAFT_GIT_ANCESTRY,LEGACY_WORKSPACE_ASSET_TEST
EXPLICITLY_UNCHANGED=BS_READY,PAPER,BE,TELEGRAM,LIVE_ORDER,STRATEGY,PROFILE,SCHEDULERS
INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=NO
SCHEMA_VERSION_BEFORE=UNCHANGED
SCHEMA_VERSION_AFTER=UNCHANGED
RESEARCH_EVIDENCE=NA_PRESENTATION_ONLY
HOLDOUT=NA_NO_TRADING_POLICY_CHANGE
FORWARD_VALIDATION=NOT_APPLICABLE
ROLLBACK_TARGET=a17ef806550cf8002e51dee0ead98007bd14da34
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

**Final: P8-S15 P3↔main source reconciliation prepared; broader P8 regression FAIL remains genuine release blocker.**
