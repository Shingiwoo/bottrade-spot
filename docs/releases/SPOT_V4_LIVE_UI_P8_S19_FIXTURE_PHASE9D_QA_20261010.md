# BOTTRADE-SPOT — P8-S19 Fixture Restoration and Phase9D Economic Presentation QA

Date: **2026-10-10 WIB**, bounded session 06:24–06:37 WIB, limit 20 min.

**Final state: SOURCE/TEST-ONLY REPAIR COMPLETE; FULL-REPOSITORY QA STILL FAILS; P8 RELEASE BLOCKED; NO PRODUCTION DEPLOY.**

## Provenance and change boundary

- Repo `Shingiwoo/bottrade-spot`, original Draft P3 #1060 HEAD `1c2813745842c1846448b8e01105720d281bc8c6`, stacked on Draft P2 #1058 / P1 #1057; main observed `1b589bf4b06f613958e9875bc47627138b9cc4e6`. No PR was merged; no force push.
- Work performed in isolated clone `/mnt/spot/ext/tmp/spot-live-ui-p8-s19-20261010/repo`. Only **four historical test files plus this documentation** changed; no source under `spot_v4_web/`, `screener_v33/`, `scripts/`, `research/`, or deploy manifests was edited.
- QA dependencies (`pandas`, `numpy`, `requests`, `fastapi`, `tabulate`, `httpx`, pre-existing pytest) were installed/used **only** in `/mnt/spot/ext/tmp/spot-live-ui-p8-s19-20261010/deps`. Test process was `PAPER_TRADING=true LIVE=false BLOCK_LIVE_ORDER=true`. Production Web GET at start HTTP 200. No runtime restart/order/producer/BE/PAPER state/Telegram/scheduler changes.
- Applicable governance: `docs/canonical/CHANGE_CONTROL.md`, `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`; previous S17 immutable S7 provenance and S18 full-suite baseline retained.

## Root cause and exact changes

### A. 34 missing pytest setup fixtures resolved (not waived)

The S18 full suite had **34 test setup errors**: 27 in `test_spot_v4_canonical_signal_dev_paper_v1.py` (`mod`/`runner_mod`), six in `test_spot_v4_phase9c_unified_discovery_runtime_v1.py` (`mod`/`repo_root`), one in `test_spot_v4_phase9c_consumer_connection_v1.py` (`repo_root`). These modules were originally designed for direct `run_all()` invocations and lacked local pytest fixtures.

- Restored file-local `@pytest.fixture` access to the actual repository's existing Paper module and runner; runner import does not start scheduler, place orders or trigger Telegram. Tests retain every existing economic assertion.
- Restored Phase9C script loader based on the same source path already used by historical `run_all()` and a repository-root fixture. Each test is isolated, with normal original restore/finally behavior preserved.
- Restored Phase9C consumer's root fixture; no owner or handoff checks relaxed.

The combined three-file targeted suite now **35 passed, 2 failed, 0 setup errors**. The two failed tests are genuine assertions that cannot be labeled passed:

1. `test_delayed_admission_never_backfills_fill_before_admission` expects a fill at the next 1m bar opening at 1.02 on a plan with Entry 1.00 and TP1 1.05, but `fill_at` stays `None`. A possible cause is the independent minimum TP1 execution-edge/geometry gate; needs a causal geometry receipt before changing the fixture or implementation. **Do not relax the no-retroactive-fill rule.**
2. `test_trigger_evaluation_counts_pre_tp1_failure_as_economic_failure` expects `pre_tp1_failure_count=1`, but sees 0; its synthetic owner manually sets `position_state=CLOSED_PRE_TP1_FAILURE` with close timestamp but no separately evidenced `pre_tp1_failure_exit_at`. Audit canonical economic event provenance before deciding if test fixture or implementation is defective. **Do not synthesize an economic close from status only.**

### B. Phase9D historical presentation assertions made current

`tests/test_spot_v4_phase9d_presentation_v1.py` retains all safety guards but asserts the present read-only Web projection:

- The PAPER target projection extends original price/label geometry with `plan_return_pct`, `plan_rr`, `execution_return_pct`, `execution_rr`. Test now confirms price/label unchanged and unfilled execution percentages are `None`, not inferred.
- Checks current exact root JS/CSS token `spot-live-ui-p3-s14-20261010`, Performance JS `10b5`, Performance CSS `10a60`, Observation JS `10b4`, Observation CSS `10a50` rather than obsolete legacy tokens.
- Health transient snapshot fault is injected into actual `health()` dependency `_snapshot_cached`, validating `UPDATING` behavior without testing an unrelated non-invoked lower-level function.
- Root now links to the standalone Observation page; no invented second root observation counter. Observation and Performance filters use **server-side read-only query** rather than historical client-side filtering. Asserts query parameters and explicit API paths.
- V4 responsive table ownership is verified with local Focused table width/scroll instead of retired desktop `width:28%` rule; UI still preserves the observation, lane, trigger, Market Movers and read-only navigation evidence.

After isolated QA FastAPI TestClient was supplied `httpx`, Phase9D: **35 passed, 2 failed** (from 7 failures in S18). These two intentionally remain fail-closed due to `PAPER_ECONOMIC_STATE_MISMATCH`:

- `test_open_positions_are_distinct_from_observation_active` changes persisted position state to `CLOSED_PRE_TP1_FAILURE` but does not supply a matching causal terminal event.
- `test_closed_is_terminal_and_history_survives` marks `state=CLOSED` without a consistent persisted economic close. Review causal close-time/state setup before adjusting test fixtures. The production adapter's strict economic checks remain unchanged.

### C. Phase7 seven defaults — source contract changed, no bypass

All seven old `test_spot_v4_phase7_default_lane_target_ladder_v1.py` positive ladder fixtures supply insufficient/null canonical admission evidence. Current `final_target_exit_plan_research_v1.py` calls `evaluate_admission` and returns **`WAIT_CANONICAL_ADMISSION_DEPENDENCY`** before target geometry when the requisite Parent Thesis/Lane Timing contract is not verified. This is a correct fail-closed boundary, **not** authorization to auto-create TP ladders from unverified lanes. Neither production behavior nor these seven tests were modified in S19. The modern positive test `test_spot_v4_medium_swing_canonical_admission_s4_v1.py` should be used to construct fully admitted fixtures for later research/QA without skipping the gate.

## Final full-repository evidence (same all-`tests/` selection, ~5k cases)

| Result | S18 final baseline | S19 final (post-repair) |
|---|---:|---:|
| Passed | 4,931 | **4,970** |
| Failed | 39 | **36** |
| Setup/other errors | 34 | **0** |
| Skipped | 1 | 0 |
| Warnings | 5 | 6 |
| Passed subtests | 41 | 41 |

- Full repository S19 run **36 failed, 4970 passed, 6 warnings, 41 subtests passed**; no errors. It completed normally in **74.00s**; exit code 1, **NOT A FULL REGRESSION PASS**. All 696 `tests/test_*.py` files remained eligible; no `--maxfail`, skip, xfail, or exclusion introduced by these edits. The pytest collection in prior S18 yielded 5004 test items before these fixture enhancements; do not confuse counts with production acceptance.
- Comparison by exact failed test node IDs: **five** S18 Phase9D failures no longer fail, and **two** PAPER assertion failures become visible after setup errors are fixed; net three fewer failures, and 34 fewer setup errors. **No production code changed.**
- Focused V4 P1/P2/P3/FUI/Custom Plan selection re-run after repair: **234/234 PASS**. Node syntax for `app.js` / `candidate-workspace.js`, Python compile for Web app/reconciliation/Custom Signal tracker plus changed test files, and Git diff whitespace: PASS.
- QA evidence retained on VPS under `/mnt/spot/ext/tmp/spot-live-ui-p8-s19-20261010/`: `full_regression_s19.log`, `fixtures_targeted_1.log`, `phase7_phase9d_before.log`, `phase9d_post_6.log`, `p3_focused_s19.log`. No experimental order traffic, service restarts or runtime cutover receipts.

## Unresolved release blockers and next session

1. **36 remaining full-suite failures**. Major categories: seven historical Phase7 no-admission ladder tests, five High Mover Telegram compaction, two Paper delayed fill/trigger economics, two Phase9D economic mismatch, two Multi-Strategy PAPER, several old UI/media/replay/bootstrap assertions. Must distinguish true defects from stale fixtures using exact Git docs and immutable causal evidence; do not hide failures.
2. S7 historical frozen exact provenance gate remains intentionally FAILED after documented real source drift. Original snapshot must not be amended, an approved successor/version and independent holdout are absent; no new signal authority is permitted.
3. True positive canonical READY with independent fresh executable Binance Spot ask/size/depth, zone and hash provenance remains **NOT VERIFIED**. Lack of this gate prohibits `ENTRY NOW` approval, PR stack merge and P8 Web-only deployment.
4. P8-S20 recommended scope: (a) prove minimal causal valid economic events for two Phase9D and two PAPER failures without overriding fail-closed; (b) build authentic, exact Parent Thesis/Lane Timing positive fixtures for the old seven Phase7 tests; (c) then re-run full suite. High Mover/CLI old tests later as separate bounded groups.

## Change control receipt

```text
CHANGE_ID=SPOT_V4_LIVE_UI_P8_S19_FIXTURE_PHASE9D_QA_20261010
PLAN=P8_VALIDATION_NO_PRODUCTION_CUTOVER
SECTOR_OWNER=WEB_PRESENTATION_QA_AND_EXISTING_PAPER_PHASE9C_TESTS
CHANGE_TYPE=PATCH_TEST_FIXTURE_IMPORT_AND_HISTORICAL_UI_ASSERTIONS
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=FOUR_HISTORICAL_TEST_FILES,RELEASE_DOC
INDIRECTLY_AFFECTED=P8_FULL_SUITE_BASELINE_ONLY
EXPLICITLY_UNCHANGED=BS_READY,BE,LIVE_ORDERS,TELEGRAM,PAPER_RUNTIME,SCHEDULERS,STRATEGY,PROFILE,PR916_FIXTURE,S7_FROZEN_FIXTURE
INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=NO
SCHEMA_VERSION_BEFORE=UNCHANGED
SCHEMA_VERSION_AFTER=UNCHANGED
RESEARCH_EVIDENCE=NO_NEW_TRADING_EVIDENCE
HOLDOUT=NOT_REGENERATED
FORWARD_VALIDATION=NOT_RESTARTED
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=1c2813745842c1846448b8e01105720d281bc8c6
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

**Final verdict: P8_S19_FIXTURE_AND_WEB_QA_VERIFIED; FULL_REPOSITORY_QA_FAIL; PROD_UNCHANGED.**
