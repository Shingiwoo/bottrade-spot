# BOTTRADE-SPOT — P8-S25: P2 Historical FUI2A/FUI2C V4 Test Reconciliation

Date: **2026-10-10 WIB**. Work limited to one bounded session (maximum 20 minutes).

**Status: P2 historical test reconciliation PASS in focused QA; release and production deployment BLOCKED.**

## Git source, existing authority and frozen boundaries

- Repo `Shingiwoo/bottrade-spot`; P2 Draft PR #1058 base exact SHA `e8745458550ba8676625bcd3a7c45ebf77df3a94`, parent P1 Draft PR #1057 `d327930a8894b5c59de05d5d58b21aee4ea2f81b`, downstream P3 Draft PR #1060 starting SHA `65b1eeb8ef0b5ce0873b61efb4a3f71f99c025a0`; actual `main` `1b589bf4b06f613958e9875bc47627138b9cc4e6`.
- Consulted repo `docs/canonical/CHANGE_CONTROL.md`, `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`, and P8-S24 nested-branch integration reports; compared the two exact same tests against P3's later V4 contract corrections. Current P2 HTML/JS/CSS and P3 tests were read from Git before changes, with assertions confirmed against P2 DOM and real method names.
- **BS** alone owns canonical READY and immutable full trade plan, **BE** alone executes exchange orders; P2 FAST/MEDIUM/SWING is purely a Web view of an existing BS generation, NOT a parallel READY authority. Existing V4 Operational Trio (`Live Alert`, `Focused Positions`, one `Market Movers` panel with 1H/4H/24H Top-10 gainers/losers) and P2 Board controls retained exactly. No production Web code, BS/BE, strategy, economic PAPER, Telegram, scheduler, order, test baseline freeze or deploy path mutated.
- Mode `PAPER_TRADING=true`, `LIVE=false`, `BLOCK_LIVE_ORDER=true` in QA; live production `/api/v3/live-root` returned HTTP 200 at start. QA dependencies installed only into isolated VPS path under `/mnt/spot/ext/tmp/spot-live-ui-p8-s25-20261010/deps`.

## Historical failure root cause (pre-existing before S24 P1/main ancestry reconciliation)

Five stale assertions failed in the **P2-only** intermediate branch before and after P8-S24 integration, as proven by exact node ID sets in S24 receipt:

1. `test_fui2a_one_screen_comparison_order_and_identity_are_explicit`: expected retired `candidateDetailTitle` directly on root. V4 root now has operational trio → Primary-4 → Decision Board → Rotation → PAPER, while modal detail lives in **separate Candidate Workspace** `candidate.html`. The test now checks these real boundaries, unique Movers panel and intact Workspace modal fields; it does not invent a second decision owner.
2. `test_fui2a_shell_is_preserved_and_activated_only_by_fui2b_read_model`: expected historical `data-decision-mode=ROTATION`, but canonical P2 has `data-decision-lane=FAST/MEDIUM/SWING` and explicit `data-decision-action=ENTRY`, with old ROTATION mode absent. Test verifies correct source-bound lane controls; it does not promote unknown/legacy rows.
3. `test_fui2a_rotation_source_table_is_compact_and_bounded`: expected retired `selectCandidate(c, rank, "ROTATION_SOURCE")`; P2 uses `openCandidateWorkspace(c,"ROTATION_SOURCE")` instead. Existing max-10, change 1H/4H, room and read-only rotation source assertions remain.
4. `test_fui2a_assets_are_versioned` and 5. `test_fui2c_assets_versioned`: obsolete 10a40/10a41/10a35 asset cache tokens replaced with **exact P2 source** `spot-live-ui-p2-20261009` for both root JS and CSS. No production cache change. P3 downstream has its own independent `spot-live-ui-p3-s14-20261010` tokens which **MUST be preserved upon integrating P2 into P3**.

The two P2 pytest files were aligned with the existing separately accepted P3 V4 assertion shape, then adjusted *only* for P2's specific exact asset tokens. P2 source and other tests remain unchanged. No legacy test was removed, xfailed, skipped or marked as a waiver.

## Verification evidence

- Before repair (S24 original P2 and inherited-main P2): FUI2A/FUI2C **11 PASS / 5 FAIL**, same five exact failed node IDs, zero newly failed after main integration.
- Post repair P2 exact current-source five-file matrix: `test_spot_v4_final_live_ui_fui2a_one_screen_layout_v1.py`, `test_spot_v4_final_live_ui_fui2c_rotation_source_v1.py`, `test_spot_v4_live_ui_p1_v4_ops_trio_market_movers_v1.py`, `test_spot_v4_live_ui_p2_canonical_lane_v1.py`, `test_spot_v4_custom_plan_lane_stage_v2.py`: **57/57 PASS**.
- Existing negative controls for invalid rotation source scope, non-READY producer, preserved source order, invalid/unknown lane fail closed and Custom Plan V2 boundaries remain in their original suites. No exchange calls or Telegram sends in this source QA.
- Important: **focused QA PASS does not imply full P2 repository PASS**, safe merged P3 state or P8 release. P3 must inherit this exact P2 SHA and retain its own later app cache token assertions. A separate full P3 suite still requires historical S7 strict immutable source-hash gate to be satisfied by separately approved evidence; it must never be bypassed.

## Release gates and successor scope

P8-S24 restored `main → P1 → P2 → P3` ancestry, but this P2 branch movement requires re-inheriting the exact new P2 SHA into P3 with a reviewed merge, retaining P3's later asset revision and test semantics. Release is still **BLOCKED** on frozen S7 exact provenance, independent holdout/successor authorization, natural executable READY from fresh ask/size/depth with exact identity and geometry, approved browser verification and controlled Web-only deployment receipt. No merge to main without operator approval.

## Change control

```text
CHANGE_ID=SPOT_V4_LIVE_UI_P8_S25_P2_FUI_HISTORICAL_TEST_REPAIR_20261010
PLAN=P8_STACKED_DRAFT_TEST_QA_HISTORICAL_RECONCILIATION
SECTOR_OWNER=EXISTING_SPOT_V4_WEB_PRESENTATION_P2
CHANGE_TYPE=PATCH_PYTEST_ONLY_BRANCH_SCOPED_UI_EXPECTATIONS
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=2_HISTORICAL_FUI_PYTEST_FILES_AND_1_RELEASE_DOC
INDIRECTLY_AFFECTED=P2_TEST_BASELINE_AND_P3_INHERITANCE
EXPLICITLY_UNCHANGED=BS_READY,BE,PAPER,TELEGRAM,SCHEDULERS,STRATEGY,PROFILE,S7_FROZEN_FIXTURE,SPOT_WEB_APPLICATION_FILES,LIVE_ORDER
INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=NO
SCHEMA_VERSION_BEFORE=UNCHANGED
SCHEMA_VERSION_AFTER=UNCHANGED
RESEARCH_EVIDENCE=TEST_ONLY_DOM_AND_JS_CONTRACT_PARITY
HOLDOUT=NOT_GENERATED
FORWARD_VALIDATION=NOT_STARTED
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=e8745458550ba8676625bcd3a7c45ebf77df3a94
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

**Final P2 fixture repair: focused PASS, global P8 release NOT APPROVED.**
