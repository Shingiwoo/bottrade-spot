# BOTTRADE-SPOT P8-S24 — P1 V4 Inherits 2026-10-09 main Custom Plan V2 Safely

**Date:** 2026-10-10 WIB. One bounded work session (maximum 20 minutes).

**State:** P1 Draft branch main inheritance QA PASS; release NOT approved. Follow-up P2/P3 ancestry integration requires separate exact-SHA verification, documented in subsequent S24 receipts if successful.

## Authority and baseline

- Existing Git repo: `Shingiwoo/bottrade-spot`. P1 source-only Draft PR #1057 starting Git SHA `0892e4ea0c383ea1757d25bc073fbef27fbfff08`; production/main read-only source commit `1b589bf4b06f613958e9875bc47627138b9cc4e6` (main includes #1059 Custom Plan Lane Stage V2). P2 Draft #1058 starting SHA `12d715ecaea0fac8328ac2c666f9af72bec3fc06`, P3 Draft #1060 starting SHA `06d440c1056cdb9dc1395d18a04a59cd38ba609c`.
- Frozen rule: `docs/canonical/CHANGE_CONTROL.md`, `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`; `docs/releases/SPOT_V4_LIVE_UI_P0_BASELINE_P1_SOURCE_ONLY_20261009.md`, S23 release. BS only builds approved canonical READY/trade plan, BE only executes, Web/Market Movers/Focused/manual Custom Plan remain non-executing. No READY duplication, new scheduler, external order, BE changes, or production release.
- At session start P1 was **17 commits behind / 19 ahead of `main`** from their merge base `89c1f33ddfb54557c859159d33e94d76ef935e85`. Those 17 commits comprise `main`'s existing Custom Plan V2 enhancement (#1059) that must be inherited for correct parent-head PR review. P2 inherited old P1; P3 inherited old P2 and independently included `main`.

## Integration and isolated QA

- Clean QA clone at `/mnt/spot/ext/tmp/spot-live-ui-p8-s24-20261010/repo`, exact P1 base SHA checked. Fetched main and both downstream draft refs; performed **non-fast-forward no-commit merge `origin/main` into P1**, **zero conflicts** and **only 8 main-owned files** imported: `CHANGELOG.md`, `docs/releases/SPOT_V4_CUSTOM_PLAN_LANE_STAGE_V2_CONTRACT_2026_10_09.md`, `scripts/spot_v4_custom_signal_tracker_v1.py`, `spot_v4_web/app.py`, `spot_v4_web/static/candidate-workspace.js`, `spot_v4_web/static/candidate.html`, `tests/test_spot_v4_candidate_workspace_alert2_custom_plan_v1.py`, `tests/test_spot_v4_custom_plan_lane_stage_v2.py`.
- Original P1 V4 operational trio order and selectors, all seven navigation links, selected 1H/4H/24H movers 10 gainers and 10 losers, copy buttons and fail-safe Manual Copy remained unchanged. Main Custom Plan V2 gains remain source-exact for these eight imported paths; no current-P1 code conflict resolution/semantic rewrite was necessary.
- QA-only Python dependencies in sibling `deps` (pandas/numpy/FastAPI/requests/httpx/tabulate) were installed outside production; `PAPER_TRADING=true`, `LIVE=false`, `BLOCK_LIVE_ORDER=true`. Focused 6-file suites: `test_spot_v4_live_ui_p1_trading_lane_hierarchy_v1.py`, `test_spot_v4_live_ui_p1_v4_ops_trio_market_movers_v1.py`, `test_spot_v4_final_live_ui_fui2b_decision_board_v1.py`, `test_spot_v4_live_ui_wib_macro_compact_v1.py`, `test_spot_v4_custom_plan_lane_stage_v2.py`, `test_spot_v4_candidate_workspace_alert2_custom_plan_v1.py` → **64/64 PASS**. Node syntax `app.js` and `candidate-workspace.js` PASS, Python compile `spot_v4_web/app.py` and Custom Signal tracker PASS, Git diff whitespace PASS.
- Current official Binance Spot REST API general information reviewed for boundary, **no Binance API or order operation** this session; no change in required future best ask/depth/quote executable-positive P8 acceptance.
- Loopback production GET `/api/v3/live-root`: HTTP 200 before session. **No deployment, runtime restart, real Telegram send, API write, trade/paper state mutation, LIVE enable**.

## Hold and next steps

This P1 merge is **source-only integration into a Draft branch**, not approved release. P2 must inherit the new P1 merge SHA, then P3 must inherit the new P2 SHA to restore a complete PR ancestry chain; these integrations need non-force push, exact source tests, no conflicting canonical authority, and docs receipts. Independently, S7 historical frozen exact source equality FAIL remains unwaived (S23 5,009 PASS / 1 FAIL / 0 errors). Its source provenance cannot be rewritten. Independent holdout + natural executable READY + exact SHA browser acceptance and approved Web cutover remain blockers.

## Change-control declaration

```text
CHANGE_ID=SPOT_V4_P8_S24_P1_MAIN_INHERITANCE_20261010
PLAN=P8_DRAFT_PR_ANCHOR_RECONCILIATION
SECTOR_OWNER=EXISTING_SPOT_V4_WEB_PRESENTATION_AND_CUSTOM_PLAN_V2_INHERITANCE
CHANGE_TYPE=CAUSAL_INTEGRATION_OF_ALREADY_CANONICAL_MAIN_SOURCE_INTO_DRAFT_P1
CANONICAL_BEHAVIOR_CHANGE=NO_NEW_BEHAVIOR_BEYOND_MAIN
DIRECTLY_AFFECTED=P1_DRAFT_GIT_ANCESTRY_EIGHT_ALREADY_MAIN_FILES_AND_ONE_RELEASE_DOC
INDIRECTLY_AFFECTED=P2_P3_DOWNSTREAM_DRAFTS_REQUIRE_RECONCILIATION
EXPLICITLY_UNCHANGED=BS_READY,PAPER_RUNTIME,BE,TELEGRAM,SCHEDULERS,STRATEGY,PROFILE,S7_FROZEN_FIXTURE,LIVE_ORDER
INPUT_CONTRACT_CHANGE=NO_NEW_CONTRACT
OUTPUT_CONTRACT_CHANGE=NO_NEW_CONTRACT
SCHEMA_VERSION_BEFORE=P1_EXISTING
SCHEMA_VERSION_AFTER=P1_INHERITS_CANONICAL_MAIN_V2
RESEARCH_EVIDENCE=SOURCE_INHERITANCE_QA_ONLY
HOLDOUT=NO_NEW_HOLDOUT
FORWARD_VALIDATION=NOT_COMPLETED
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=0892e4ea0c383ea1757d25bc073fbef27fbfff08
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

**Final: P1_MAIN_INHERITANCE_PREDEPLOY_QA_PASS; GLOBAL_P8_NOT_APPROVED.**
