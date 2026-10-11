# BOTTRADE-SPOT — P8-S18 Whole-repository Baseline and S7 Successor Eligibility

Date: 2026-10-10 WIB. Bounded session ≤20 minutes.

**Disposition: QA COLLECTION PASS; P8 RELEASE BLOCKED.**

## Provenance and boundaries

- `Shingiwoo/bottrade-spot` Draft P3 PR #1060, starting SHA `a46316c8713963d28525cc7c8816d668f4f4a8fe`, base P2 Draft; main read-only SHA `1b589bf4b06f613958e9875bc47627138b9cc4e6`.
- QA checkout only: `/mnt/spot/ext/tmp/spot-live-ui-p8-s18-20261010/repo`, Python dependencies only under sibling `deps`; application source/production services/READY owner/BE/Telegram/order system untouched.
- Follow `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`, `docs/canonical/CHANGE_CONTROL.md`, S14–S17 release receipts. Existing S7 owner and research replay only; **no new signal pipeline, producer, scheduler, executable READY path or service**.
- Verified production Web loopback GET HTTP 200 at session start. No deploy, merge, restart, live order, or PAPER state writes.

## Successor frozen S7 artifact eligibility — decision memo, not approval

### What is actually proven

S17 Git forensics already established: frozen historical S7 commit `d6e0a4f2f3f0a0ef6acdaf5a6b8573a73b1ad9d4`; frozen original PR916 `58f94b775178b1a7fedbf086076ce7984363d9d1` hash `e95d01b8ec7a45466debbf5619050c41a18df4762ac3134c3b94574f7792e69e`; later PR #942 source-bridge reconciliation `a7191edfe3f488a561d53458fe0e3698a735f4a4` yields PR916 hash `2ee2b7b4ea2511a0738f0e35fa3edf2be3137402a1eed09a1f627c74496c0b9f`. PR916's only JSON differences are two candidate-source hashes. The S7 full **non-manifest** causal report and all 11 required outcomes remain identical, but three of seven source files changed since S7 freeze; therefore full frozen replay correctly fails on source provenance. This is not an approval of new source semantics or a current holdout.

### Proposed successor boundaries and mandatory gates

The frozen `research/fixtures/spot_v4_ready_starvation_s7_causal_replay_v1.json` and original PR916 Git blob must remain untouched. **No successor fixture was generated, frozen, or promoted during S18.** A future explicitly approved successor within the **same existing S7 research component** should have a separate version/name (example proposal only: `research/fixtures/spot_v4_ready_starvation_s7_causal_replay_v2.json`). It must not shadow or overwrite V1 and must not be made an authority by itself.

Acceptance requirements, all mandatory:

1. **Human-reviewed exact source snapshot:** recorded immutable repository full commit SHA, Git tree/blob content hashes for all seven candidate sources, signed-off explanation of Sonar lineage additions across `canonical_bs_plan_ready_v1.py`, `final_qualification_research_v1.py`, and `final_target_exit_plan_research_v1.py`, and explicit authority assertions (`decision_authority=NONE` for presentation metadata; no Sonar-driven READY approval).
2. **Lineage mapping:** preserve original frozen S7 and PR916 evidence IDs/hash including `e95d01b8...e69e`; record current PR916 SHA `2ee2b7b4...0b9f`, both exact original and proposed filenames, unambiguous schema/model successor version, and human approval reference before generation. Never amend historical fixtures or relax `test_s7_ready_starvation_replay_regenerates_exactly`.
3. **Determinism and causal integrity:** regenerate candidate replay from a pinned exact source SHA and independent read-only frozen inputs; demonstrate all 11 existing S7 required controls and no future outcome reads, no backfill, no stale generation reuse, no contradictory READY ownership. Validate absence of changed decision semantics rather than merely identical snapshot text.
4. **Independent holdout outside reused S7/PR916 controls:** evidence reserved independently of the candidate tuning/reconciliation path and untouched by proposed changes; define sample selection before running; compare valid/blocked/READY reachability by lane, including fail-closed tests for mismatched or stale plan identity. Current 11 frozen controls **are not** independent holdout; no such holdout completed in S18.
5. **Forward validation & promotion governance:** if any trading decision or authority changes, follow qualified-research→independent-holdout→forward-validation→promotion candidacy with owner approval and rollback. Do not deploy a successor just to clear a UI CI check, and do not reinterpret historical manifest difference as acceptable source parity.
6. **Web P8 independence:** Web release remains blocked until approved P1→P2→P3 integration, full repo QA triage, browser exact SHA final acceptance, and a **genuine natural READY executable ask/size/depth/freshness/zone** positive gate. No existing last-price feed can serve as best ask/market depth.

**Current eligibility verdict: NOT ELIGIBLE FOR SUCCESSOR FREEZE / HOLDOUT AND APPROVAL MISSING.** The appropriate next action is independent source/decision/holdout review, not rewriting any checksum.

## QA suite collection and scoped repairs

- Before environmental correction: **4,831 collected + 21 import errors**. Twenty import errors were missing `tabulate` only in disposable QA site-packages; the 21st was legacy `tests/test_spot_v4_seb3_decision_board_bridge_v1.py` importing `spot_v4_web/adapter.py` as an unrelated top-level module (breaking the adapter's legitimate relative import).
- QA-only pip target installed `tabulate` along with pandas/numpy/FastAPI/requests; production Python environment was not changed.
- Corrected SEB3 test to import the adapter as the actual `spot_v4_web` package. Existing tests then surfaced historical action expectations: a READY row missing exact immutable identity/executable quote was expected `ENTRY NOW`, and a retest candidate lacking current BS generation was expected `NEAR ENTRY`. Updated assertions **only in the test** to enforce current fail-closed `WAIT` and attention-only `WATCH`, with `ENTRY`/`NEAR` filters remaining empty; Candidate Workspace click is observational and no synthetic READY is created.
- Corrected historical K6 test literal asset tokens to current V4 paired `spot-live-ui-p3-s14-20261010` root JS/CSS, and Workspace JS `p3-copy-evidence-v4-20261009`. All K6 UX/alert semantic assertions remain.
- **After corrections: 5,004 tests collected, 0 collection errors; SEB3 + K6 targeted: 15/15 PASS.** No application source changed.

## Whole-repository run and blockers

Two unmodified-source, full-suite pytest invocations (all `tests/`, no ignored or xfailed files, no `--maxfail`):

| Metric | After collection/SEB3+K6 harness repairs | After scoped UI historical-assertion repairs |
|---|---:|---:|
| Collected tests | 5,004 | 5,004 (same selection) |
| Passed | 4,926 | **4,931** |
| Failed | 44 | **39** |
| Error at test setup | 34 | **34** |
| Skipped | 1 | 1 |
| Warnings | 5 | 5 |
| Passed subtests | 41 | 41 |
| Wall time | 79.97 seconds | 77.57 seconds |

The second run removes **exactly five** historical Web UI assertion failures, with **zero newly failing test IDs**. It does not remove the other 39 failed tests or 34 errors. Logs: `/mnt/spot/ext/tmp/spot-live-ui-p8-s18-20261010/full_regression_complete.log` and `full_regression_post_scoped_fix.log`. Both runs exit non-zero: **global regression FAIL**, never a release PASS.

### Safe, narrowly scoped additional test updates

- `tests/test_spot_v4_comparison_no_scroll_equal_movers_v1.py`: checks the actual desktop `.comparison-panel` CSS declaration instead of the earlier width-only selector or a later mobile override; preserves overflow/table width protections and changes only the expected root CSS cache token.
- `tests/test_spot_v4_seb4_candidate_detail_v1.py`: asserts the current observational `openCandidateWorkspace(...,"EARLY_EVIDENCE")` path instead of retired root `selectExternalCandidate`, and the current root JS cache token. No READY handoff or execution authority added.
- `tests/test_spot_v4_market_mover_top10_height_v1.py`: current V4 root CSS cache token instead of historic 10a35; existing top-10, row height, and mobile scroll assertions remain.

Together with SEB3/K6 updates, **five test files** changed; **zero production source files** changed. Direct 5-file targeted suite: **35/35 PASS** after fixes. Focused P1/P2/P3/FUI + Custom Plan suite re-run: **234/234 PASS**. JS syntax and Python web/reconciliation/tracker byte-compilation PASS; Git whitespace PASS. This is a QA regression repair only and does not imply production deployment.

### Failures and errors still open — not silently waived

- **34 setup errors**: 27 from `tests/test_spot_v4_canonical_signal_dev_paper_v1.py` (missing historical `mod`/`runner_mod` fixtures); 7 from Phase 9C tests (`test_spot_v4_phase9c_unified_discovery_runtime_v1.py` six and `test_spot_v4_phase9c_consumer_connection_v1.py` one; missing `mod`/`repo_root` fixtures). These fixture contracts are not automatically recreatable: replay owner/production safety must be reviewed before introducing test harness fixtures. Their source is described as baseline debt in the earlier 2026-10-07 S7 release.
- **39 test failures** across multiple unrelated families; largest groupings include Phase 7 default target ladder (7), Phase 9D presentation (7), High Mover Telegram compaction (5), legacy CLI/replay/bootstrap, and other historical UI contracts. These are **untriaged** as to old expected behavior versus actual product defects; avoid calling them harmless.
- **S7 exact frozen replay FAIL**, independently forensically proven in S17: do not change frozen hash/fixture or mark xfail; successor remains **not approved**.
- Full tests run under Ubuntu host's Python 3.14 with **test-only** pandas 3, numpy 2, FastAPI, requests, and tabulate. Three legacy direct-execution CLI test failures were observed with `pandas` absent in separately launched subprocesses; they must be evaluated in a hermetic subprocess QA environment rather than editing trading code for a missing library. One historical `Patch337` warning-sensitive test is also affected by Python/dependency version drift and needs separate compatibility triage.
- The runtime Web probe remained healthy at the beginning; no runtime deployment or production-hash-parity claim can be made based solely on these tests.

### Next bounded session (suggested P8-S19)

1. Investigate 34 missing fixture errors in isolated test harness, without injecting fake PAPER/READY behavior; preserve existing test assertions.
2. Triage 7 Phase 9D + 7 Phase 7 failures by checking Git contracts and verifying whether each is historical-only or a real canonical regression; repair one bounded group, re-test and document.
3. Separately investigate High Mover Telegram/CLI subprocess environment and the S7 successor approval/independent holdout. Do not merge/deploy before explicit sign-off.


## Remaining action and release boundary

- Full repository results below are a **diagnostic baseline**, not an assertion that unrelated historical tests have passed. Do not reduce coverage, silently ignore failures, alter source contracts merely for old literals, or promote deployment until all genuine production/replay blockers have been reviewed.
- Preserve original frozen S7 exact-match FAIL and all prior S17 forensic evidence. Never use a successor proposal to make a failing test pass by bypass.

```text
CHANGE_ID=SPOT_V4_LIVE_UI_P8_S18_REPO_BASELINE_AND_SUCCESSOR_ELIGIBILITY_20261010
SECTOR_OWNER=WEB_PRESENTATION_QA_PLUS_EXISTING_S7_RESEARCH_REPLAY_REVIEW
CHANGE_TYPE=PATCH_HISTORICAL_TEST_HARNESS_AND_RELEASE_READINESS_DOCUMENTATION
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=SEB3_TEST_IMPORT_AND_FAILCLOSED_ASSERTIONS,K6_ASSET_TEST,RELEASE_GATE_DOC
EXPLICITLY_UNCHANGED=BS_READY,PAPER,BE,TELEGRAM,LIVE_ORDERS,SCHEDULERS,STRATEGY,PROFILE,PR916_FIXTURE,S7_FROZEN_FIXTURE
INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=NO
SCHEMA_VERSION_BEFORE=UNCHANGED
SCHEMA_VERSION_AFTER=UNCHANGED
RESEARCH_EVIDENCE=S17_IMMUTABLE_GIT_LINEAGE_NOT_PROMOTED
HOLDOUT=NOT_COMPLETED
FORWARD_VALIDATION=NOT_COMPLETED
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=a46316c8713963d28525cc7c8816d668f4f4a8fe
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

**Final: COLLECTION_AND_SCOPED_QA_PASS; FULL_P8_RELEASE_NOT_APPROVED.**
