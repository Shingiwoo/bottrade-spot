# BOTTRADE-SPOT — P8-S25: P2 Historical FUI Repair Inherited by P3 Without V4 Regression

Date: **2026-10-10 WIB**; bounded session maximum 20 minutes.

**Disposition: historical FUI test remediation on Draft P2, controlled downstream inheritance to Draft P3, no production deploy and P8 full release still BLOCKED.**

## Source and authority

- Git repo `Shingiwoo/bottrade-spot`; session-start `main` `1b589bf4b06f613958e9875bc47627138b9cc4e6`, P1 Draft PR #1057 `d327930a8894b5c59de05d5d58b21aee4ea2f81b`, P2 Draft PR #1058 `e8745458550ba8676625bcd3a7c45ebf77df3a94`, P3 Draft PR #1060 `65b1eeb8ef0b5ce0873b61efb4a3f71f99c025a0`.
- `docs/canonical/CHANGE_CONTROL.md`, `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md` and P8-S24 release receipt govern changes. There is one BS READY owner/immutable plan; BE alone handles exchange execution. Historical FUI tests have no independent signal authority.
- Source inspected on remote Git and isolated VPS before repair. No production Web service restart, new scheduler, BE change, Telegram send, market order, LIVE enable, PAPER mutation, or canonical schema amendment. Production `GET /api/v3/live-root` was HTTP 200 at session start.

## P2 five historical FUI2A/FUI2C cases

P8-S24 had exactly five pre-existing outdated assertions on intermediate P2: root Candidate Detail modal, retired `data-decision-mode=ROTATION`, old `selectCandidate` UI click API and old JS/CSS asset hashes. These were already failing before P1/main integration, same node IDs afterward.

P8-S25 fixed `tests/test_spot_v4_final_live_ui_fui2a_one_screen_layout_v1.py` and `tests/test_spot_v4_final_live_ui_fui2c_rotation_source_v1.py` only; based on Git-current P3's separately verified V4 semantic assertions with **P2-specific** asset tokens `spot-live-ui-p2-20261009`. Test now verifies one Market Movers in Operational Trio before Primary-4/Board/Rotation/PAPER, detail exclusively in separate Workspace, exact canonical lane buttons, openCandidateWorkspace read-only navigation, and bounded source-identified rotation rows. Negative source admission, no READY/order effect and metadata assertions remain.

- P2 focused test matrix including both FUI, Market Movers P1, Canonical Lane P2 and Custom Plan V2: **57/57 PASS**, previously five failing FUI assertions.
- P2 Draft PR #1058 commit `14471495d91c55b36e201577c5e965bc7f9bde32` pushed non-force. Source files 0 modified. P2 release documentation: `docs/releases/SPOT_V4_LIVE_UI_P8_S25_P2_HISTORICAL_FUI2A_FUI2C_20261010.md`.

## P3 upstream inheritance conflict resolution

- New P2 commit is ahead of P3's previous upstream P2 ancestor by one tested historical-test-only commit.
- Isolated merge `git merge --no-commit --no-ff` of P2 `14471495d91c55b36e201577c5e965bc7f9bde32` into P3 `65b1eeb8ef0b5ce0873b61efb4a3f71f99c025a0` initially presented **two content conflicts**, exactly the two updated tests. Both sides, after normalization of their respective cache versions, were verified **byte-identical** (`P2 spot-live-ui-p2-20261009` versus `P3 spot-live-ui-p3-s14-20261010`); no business logic or assertion semantic conflict.
- Resolution: **keep P3's exact current test files as `ours`**. This preserves later P3 real asset-version acceptance and does not let intermediate P2 cache tags leak downstream. Conflicts zero; merge-stage delta versus old P3 **only adds the P2 historical-release document plus this S25 release note**, no changes to P3 application/test/research/BE/source.
- Twelve critical P3 Git blobs (Web HTML/CSS/JS, app, reconciliation, tracker, canonical READY owner, S7 and PR916 frozen fixtures, FUI2A and FUI2C tests) were checked byte-identical to old P3 SHA. All source identity/READY, anti-chase and fail-closed constraints unchanged.
- Isolated P3 focused P1/P2/P3/FUI/Custom Plan suite: **234/234 PASS**; JS root/Workspace `node --check` and Web/QA Python compile PASS.

## Full-repository regression status

**Fresh S25 exhaustive P3 test** on the same isolated P3 source (only upstream P2 release note and this S25 note staged) with QA `pandas 3.0.6` / `pyarrow 24.0.0` / `pytest 9.1.1`, `PAPER_TRADING=true`, `LIVE=false`, `BLOCK_LIVE_ORDER=true`:

| Scope | Result |
|---|---|
| Intermediate P2 post-fix 5-file selected matrix | **57/57 PASS** |
| Downstream P3 P1/P2/P3/FUI/Custom Plan | **234/234 PASS** |
| **P3 full `pytest -q --tb=line tests`** (all test files, no exclusions, no maxfail, no xfail added) | **5,009 PASS / 1 FAIL / 0 ERROR**, 6 warnings and 41 passed subtests, 88.80s |
| P3 root/Workspace JS syntax & Web/tracker Python compile | **PASS** |
| P3 exact critical source+fixture+test SHA against prior P3 | **12/12 PASS** |

**Full-suite exit code 1, NOT A RELEASE PASS.** Only failing node ID: `tests/test_spot_v4_ready_starvation_s7_causal_replay_v1.py::test_s7_ready_starvation_replay_regenerates_exactly`, historical frozen S7 exact source/fixture checksum drift. Previous S24 P3 had the same **5,009 PASS / 1 FAIL** and same ID, so **zero new failures**. No S7 snapshot or strict test was changed.

Retained VPS QA receipts: `/mnt/spot/ext/tmp/spot-live-ui-p8-s25-20261010/p2_corrected_focus.log`, `/mnt/spot/ext/tmp/spot-live-ui-p8-s25-20261010/p3_focused_s25.log`, `/mnt/spot/ext/tmp/spot-live-ui-p8-s25-20261010/p3_full_s25.log` and `/mnt/spot/ext/tmp/spot-live-ui-p8-s25-20261010/p3_merge_preflight.log`.


## Release gates / follow-up

- P8-S24 had **5,009 PASS / 1 FAIL / 0 ERROR** over entire latest P3 repository, with sole blocker **historical frozen S7 exact source-hash provenance**. P8-S25 must retain this exact check; no historical frozen fixture, test expected hash, or research source may be silently rebaselined, skipped, or xfailed.
- An explicitly reviewed current-source S7 successor + independent holdout, forward validation, natural executable READY from Binance Spot fresh ask/size/depth with exact BS identity and TP/SL geometry, final browser SHA acceptance, PR merge review and controlled Web-only deploy/rollback receipt remain **UNVERIFIED**. No release approval or merge to `main`.
- P1/P2/P3 remain Draft. Git-first integration into existing P2/P3 branches is *not* promotion of trading authority.

## Change control

```text
CHANGE_ID=SPOT_V4_LIVE_UI_P8_S25_P2_P3_HISTORICAL_FUI_QA_20261010
PLAN=P8_STACKED_DRAFT_TEST_BASELINE_REPAIR
SECTOR_OWNER=EXISTING_SPOT_V4_WEB_PRESENTATION_P2_P3
CHANGE_TYPE=PATCH_HISTORICAL_PYTEST_EXPECTATIONS_AND_UPSTREAM_INHERITANCE
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=2_P2_HISTORICAL_TESTS,P2_RELEASE_DOC,P3_DOCUMENTATION_INHERITANCE
INDIRECTLY_AFFECTED=P2_AND_P3_DRAFT_ANCESTRY
EXPLICITLY_UNCHANGED=BS_READY,BE,PAPER_RUNTIME,TELEGRAM,STRATEGY,PROFILE,SCHEDULERS,LIVE_ORDER,APPLICATION_SOURCE,S7_FROZEN_FIXTURE
INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=NO
SCHEMA_VERSION_BEFORE=UNCHANGED
SCHEMA_VERSION_AFTER=UNCHANGED
RESEARCH_EVIDENCE=QA_ONLY
HOLDOUT=NOT_CREATED
FORWARD_VALIDATION=NOT_CREATED
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET_P2=e8745458550ba8676625bcd3a7c45ebf77df3a94
ROLLBACK_TARGET_P3=65b1eeb8ef0b5ce0873b61efb4a3f71f99c025a0
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

**Final: P2_FUI_HISTORICAL_TESTS_PASS; P3_SOURCE_PARITY_PRESERVED; FULL_P8_RELEASE_GATE_BLOCKED.**
