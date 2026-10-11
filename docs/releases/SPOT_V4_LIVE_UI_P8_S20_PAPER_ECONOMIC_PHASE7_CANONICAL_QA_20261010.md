# BOTTRADE-SPOT — P8-S20 PAPER Economic Causality and Phase 7 Canonical Admission QA

**Date:** 2026-10-10 WIB, bounded repair session began 06:39 WIB, maximum 20 minutes.

**Status: TEST-FIXTURE REPAIR VERIFIED / FULL REPO 4983 PASS, 25 FAIL / NO RELEASE OR PRODUCTION DEPLOY.**

## Scope and frozen boundaries

- Repo: `Shingiwoo/bottrade-spot`. Baseline Draft PR #1060: `44686f8375a903ebb69ea2dbbad0e296e09bfdcf`; P3 remains stacked on P2 #1058 / P1 #1057. Main read-only baseline at session start `1b589bf4b06f613958e9875bc47627138b9cc4e6`.
- Sources: `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`, `docs/canonical/CHANGE_CONTROL.md`, S19 full-repo receipt. **BS alone decides exact READY + immutable plan; BE alone executes; Web is observational.** PAPER_TRADING=true, LIVE=false, BLOCK_LIVE_ORDER=true in QA. No Binance order/API mutation; no LIVE enable; production Web GET returned HTTP 200.
- All changes confined to **three existing `tests/` Python files plus this Git release document**. No application implementation code, scheduler, source authority, BE, research fixtures, or deployment artifacts changed. Isolated QA clone and Python dependencies on VPS only.

## A. PAPER delayed fill: preserve anti-chase and causal time

`tests/test_spot_v4_canonical_signal_dev_paper_v1.py::test_delayed_admission_never_backfills_fill_before_admission` was assuming an OPEN fill at **1.02**, using an immutable plan entry of 1.00 / TP1 1.05 / structural invalidation 0.975. At 1.02 the executable TP1 edge is only `(1.05/1.02 − 1) ≈ 2.94%` (below 4%). Current PAPER `evaluate_execution_geometry()` correctly rejects the fill. The old expectation was unsafe: it treated the reference TP1 as necessarily executable despite adverse price movement.

The test now uses an explicitly acceptable **1.00** first-forward bar at `2026-09-23T04:31:00Z`, following admission at `04:30:30Z`; the `04:30:00Z` pre-admission bar must stay unfilled. The real execution geometry remains ≥4% edge and ≥2R at the entry. Existing execution-rejection tests are retained; no price-adjustment, anti-chase removal, or retroactive backfill is introduced.

## B. PAPER trigger evaluation: require an economic event, not status text

`test_trigger_evaluation_counts_pre_tp1_failure_as_economic_failure` marked a manually built owner `position_state=CLOSED_PRE_TP1_FAILURE` but lacked the producer's causal `pre_tp1_failure_exit_at`. `position_state()` correctly recomputes the economic state from event timestamps and declined to count a fabricated close.

The test fixture now supplies `pre_tp1_failure_exit_at=2026-09-23T00:32:00Z` in addition to consistent `position_closed_at`. The test asserts computed `mod.position_state(owner) == CLOSED_PRE_TP1_FAILURE`, then confirms economic decisive/failure counters. The PAPER producer's true first-close-event algorithm is untouched.

## C. Phase9D: synthetic PAPER history must agree with first close

- `test_open_positions_are_distinct_from_observation_active`: first verifies an OPEN exposure based on `fill_at`; then provides a real `pre_tp1_failure_exit_at` at the matching persisted closed timestamp to test that the position leaves Open Positions while remaining an Observation history row.
- `test_closed_is_terminal_and_history_survives`: a synthetic terminal record now includes `state=CLOSED`, `position_state=CLOSED`, explicit `position_closed_at`, and fill provenance. Previously `state=CLOSED` was set while persisted `position_state` remained `READY` — the Web adapter correctly refused `PAPER_ECONOMIC_STATE_MISMATCH`.
- **Added fail-closed negative control:** `test_persisted_pre_tp1_close_without_causal_event_fails_closed`. It deliberately injects `CLOSED_PRE_TP1_FAILURE` status/closed time **without** an economic exit event and requires the `PAPER_ECONOMIC_STATE_MISMATCH` exception. This ensures the positive fixture correction cannot weaken the persisted-vs-derived economic ownership check.

No adaptation of `spot_v4_web/adapter.py` or Signal Dev PAPER calculation; only consistent fixture states and stronger negative coverage.

## D. Phase7: authentic Parent Thesis/Lane Timing admission

Seven tests in `tests/test_spot_v4_phase7_default_lane_target_ladder_v1.py` were expecting target ladders from MEDIUM/SWING *without* exact admitted Parent Thesis/Lane Timing, or expecting null/unknown lane to produce executable targets just because capacity policy falls back to FAST. Current `canonical_medium_swing_admission_v1.py` requires both producers and their exact joint identity before allowing target generation; `WAIT_CANONICAL_ADMISSION_DEPENDENCY` was **correct**.

The test now constructs realistic canonical synthetic producer **fixtures only within pytest**, with `decision_authority`, `canonical_dependency`, `canonical_consumer_gate`, `shadow_only=False`, exact `opportunity_id`, `generation_id`, `market_context_id`, symbol/side/lane, parent `thesis_id`, timing ID, matched `canonical_identity`, active parent and open timing. This checks the actual gate, rather than mocking its `eligible` output.

- FAST lane bypass correctly remains available without parent/timing. MEDIUM yields five targets, SWING yields ten targets only when both dependencies match.
- Null/unknown lane policy helper still reports **FAST capacity three** as a descriptive policy fallback, but the registry is asserted to **WAIT**, with **no completed target plan**. It can never be promoted merely by fallback policy.
- Strategy/profile nullable remains legal for a **valid FAST lane** only; existing strict monotone target / minimum 4% or 2R floor / FULL_TP1_V1 exit allocation assertions are retained.
- **Added fail-closed negative control:** MEDIUM/SWING supplied with no canonical dependency remain `WAIT_CANONICAL_ADMISSION_DEPENDENCY`, incomplete, and ineligible. The modern admission S4 positive/negative test family was also run in the same matrix.

No fake READY, extra lane, shadow promotion, new order authority, or weakening of room/risk geometry.

## Reproducible test evidence

All runs were made from isolated Git source exact baseline SHA in `/mnt/spot/ext/tmp/spot-live-ui-p8-s20-20261010/repo`, with QA-only `PYTHONPATH` to its sibling dependency directory, `BLOCK_LIVE_ORDER=true`, `LIVE=false`, `PAPER_TRADING=true`:

| Scope | Results |
|---|---|
| Canonical Signal-Dev PAPER + Phase9D focused | **65 passed, 1 environment warning** |
| Phase7 target ladder + existing modern MEDIUM/SWING admission tests | **24 passed** |
| PAPER rearm + Phase7 + modern admission + Signal-Dev PAPER + Phase9D | **101 passed, 1 environment warning** |
| P1/P2/P3/FUI + Custom Plan selected regression | **234 passed** |
| **Full repository `pytest -q --tb=line tests`**, 696 test modules selected, no maxfail | **4,983 passed, 25 failed, 0 errors, 6 warnings, 41 passed subtests** |

Prior S19 full suite: **4,970 passed / 36 failed / 0 errors**, with 5,006 items reported through pass+fail. In S20 **11 of S19's exact failed pytest node IDs no longer fail and 0 new failing node IDs**; two **new positive negative-controls** were added, so 4,983 passed + 25 failed = 5,008 test results. This is **not** a full-repository PASS. Full receipt `full_regression_s20.log` includes the exact remaining failure list. Test-only Node syntax checks (`app.js`, `candidate-workspace.js`), Python compile (Web app/bridge plus changed tests) and Git diff whitespace PASS. No app source changes.

### Unresolved 25 failures

- High Mover Telegram old family / message compaction: **8** failing tests. Requires separate read-only Telegram presentation/identity/contract audit; do not send live Telegram or change canonical signal ownership to satisfy historic copy.
- Legacy bootstrap / compatibility: Patch3323 (2), Patch3324 (1), Patch337 (1), H6 historical (1).
- Multi-Strategy PAPER legacy lifecycle: **2**; separate from canonical Signal-Dev PAPER tests now passing, requires cautious economic-first-close forensics.
- Old UI/market contracts: one Market Mover height cutover, one Performance cache, two K5 alerts, two M5 macro, one K4 blocker, two K3 window-aware funnel: **9**.
- Historical S7 frozen exact source/fixture hash: **1 intentional hard blocker** despite S17 successful archival audit. Never alter historical fixture or mark test xfail to clear P8.

**No assertion of live profitability, natural READY executable quote/depth, release readiness, 696-file zero-failure regression, merge or production hash parity.**

## Bounded next step P8-S21

Read current Git docs and investigate **High Mover Telegram 8 tests** in one controlled QA session, distinguishing obsolete marketing/presentation fixture expectations from signal provenance and idempotent message semantics. Keep canonical Telegram signal owner and API sends immutable. Separately audit 2 Multi-Strategy PAPER failures with first-economic-close rules. Preserve S7 provenance blocker.

## Change control

```text
CHANGE_ID=SPOT_V4_LIVE_UI_P8_S20_PAPER_ECONOMIC_PHASE7_CANONICAL_QA_20261010
SECTOR_OWNER=TEST_QA_FOR_CANONICAL_PAPER_AND_PHASE7_PLUS_PHASE9D_WEB_PRESENTATION
CHANGE_TYPE=PATCH_ONLY_HISTORICAL_TEST_FIXTURES_AND_NEGATIVE_CONTROLS
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=3_PYTEST_FILES_AND_RELEASE_DOCUMENTATION
INDIRECTLY_AFFECTED=REPRODUCIBLE_P8_FULL_REPOSITORY_TEST_BASELINE
EXPLICITLY_UNCHANGED=BS_READY,BE,LIVE_ORDER,PAPER_PRODUCERS,TELEGRAM,STRATEGY,PROFILE,SCHEDULERS,RESEARCH_AND_FROZEN_S7_FIXTURES
INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=NO
SCHEMA_VERSION_BEFORE=UNCHANGED
SCHEMA_VERSION_AFTER=UNCHANGED
RESEARCH_EVIDENCE=ISOLATED_CAUSAL_FIXTURE_POSITIVE_AND_NEGATIVE_QA_ONLY
HOLDOUT=NO_NEW_HOLDOUT
FORWARD_VALIDATION=NO_NEW_FORWARD_VALIDATION
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=44686f8375a903ebb69ea2dbbad0e296e09bfdcf
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

**Final: P8-S20 TEST FIXTURE ECONOMIC CAUSALITY + PHASE7 ADMISSION PASS; FULL GLOBAL RELEASE GATE FAIL.**
