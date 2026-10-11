# BOTTRADE-SPOT — P8-S21 High Mover Telegram Route Retirement and Multi-Strategy PAPER QA

**Date:** 2026-10-10 WIB; one bounded repair session, maximum 20 minutes.

**Final outcome: targeted QA PASS; full-repository regression 4,995 PASS / 15 FAIL / 0 ERROR; P8 release BLOCKED. No merge, production deploy, runtime restart, Telegram send, order submission or LIVE activation.**

## Versioned sources / change governance

- `Shingiwoo/bottrade-spot` Draft P3 PR #1060 baseline SHA `d5a7fe12a15db0716fd0c910b97929c7ba77e0f6`; Git `main` read-only baseline `1b589bf4b06f613958e9875bc47627138b9cc4e6`. P1 #1057 and P2 #1058 remain stacked Draft.
- Read: `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`, `docs/canonical/CHANGE_CONTROL.md`, previous S20 receipt, and **`docs/releases/SPOT_V4_PHASE9E0_TELEGRAM_LEGACY_CLEANUP_V1.md`**. The Phase9E.0 final production cleanup is explicitly **`PASS_PHASE9E0_TELEGRAM_LEGACY_CLEANUP`**; it retired **HM_EARLY_WATCH / PEMANTAUAN AWAL**, the historic early-detection route, and old Signal Dev topic, with only explicit canonical Signal Dev retained. Never recreate a legacy Telegram owner, fallback, or topic to make old tests pass.
- All edits only in five historical pytest files plus this Git release note. Source, deploy, producer, owner, BE, research fixtures and production Telegram configuration remain untouched. QA in isolated VPS clone `/mnt/spot/ext/tmp/spot-live-ui-p8-s21-20261010/repo` and isolated Python dependencies; `LIVE=false`, `PAPER_TRADING=true`, `BLOCK_LIVE_ORDER=true` for test runs. Production Web loopback GET returned HTTP 200 at session start.

## A. Eight High Mover legacy Telegram test failures

**Root cause:** retired Phase9E.0 routing is enforced by `screener_v33/high_mover_telegram.py` flag `LEGACY_EARLY_WATCH_TOPIC_RETIRED=True` with `route_for_family("HM_EARLY_WATCH")==("","",None)`. Tests written before that retire expected the old configured 282 topic to send, edit and close messages, and expected `rename_topics()` to rename three topics. Production correctly returns no route; this is not a production sending defect.

- `tests/test_high_mover_telegram_message_compaction_v2.py`: retain five historical message compaction proofs (initial delivery ID, deduplication, material edit, new episode, two-run miss/close) under an explicit **test-only** temporary `patch("...LEGACY_EARLY_WATCH_TOPIC_RETIRED", False)` in `Fixture.cycle()`. The scoped opt-in is **not deployed**, not written to environment/config, and all external send/edit paths are mocked in these tests. This archived V2 QA simulation must never be invoked by operational schedulers.
- Add a current-policy negative assertion that the active legacy HM early route is always `("","",None)` while the SMC confirmed topic can remain configured. Add a separate full-cycle negative test using **unmodified current** `process_cycle()` that proves an otherwise eligible early candidate triggers **zero sends, zero edits, zero active delivery messages**, with transport functions patched to mocks.
- `tests/test_high_mover_telegram_presentation_v4.py`: old `rename_topics` test expected three attempted/renamed topics including retired 282; require **two attempts/renames (SMC and SYSTEM only)**, exact existing error `HM_EARLY_WATCH: ROUTE_NOT_CONFIGURED`, and no attempt to edit retired forum thread.
- `tests/test_high_mover_telegram_sidecar_v1.py` and `tests/test_high_mover_telegram_simple_v3.py`: assert hard-retired early route despite a formerly valid environment thread ID; keep SMC/SYSTEM and unknown-family-to-SYSTEM routing assertions intact.
- Existing `tests/test_spot_v4_phase9e0_telegram_route_retirement_v1.py` is part of the selected safety suite and is not modified. No test suppresses the retirement policy or authorizes operational Telegram sends.

## B. Two Multi-Strategy PAPER OHLC errors

Current `screener_v33/spot_v4/multi_strategy_paper.py::apply_1m_bar` requires **valid open_time, low, high, close, fill_price and invalid_below** for post-fill causally settled candles, and rejects incomplete rows as `BAR_OR_SIGNAL_GEOMETRY_INVALID`. The two historical fixtures omitted `close`, although they expected MFE/MAE, TP hits, and invalidation outcomes.

`tests/test_spot_v4_multi_strategy_paper_lifecycle_v1.py` adds close=111 and close=125 for the two sequential TP candles, and close=100 for the same-bar TP + invalid candle. All prices remain inside their stated high/low ranges; the expected **`CONSERVATIVE_INVALID_FIRST`**, untouched TP timestamps on ambiguous bars, and immutable target geometry remain asserted. No changes to PAPER implementation, fill logic, or economic calculations.

## Test evidence and negative controls

- Initial targeted baseline of five files: **47 pass, 10 fail**, exactly eight Telegram and two PAPER, before repairs.
- Updated six-file targeted suite (including Phase9E.0 retirement tests): **62/62 PASS**. Extra actual-route/full-cycle safety subset: **12/12 PASS**.
- External Telegram send/edit calls were mocked in all relevant tests. In particular no sends are made even when the legacy script is invoked with a promising early candidate under its **real** retired routing.
- Retain the archived V2 deduplication/idempotency/edition assertions as a diagnostic of the former algorithm, *not* proof that retired Telegram automation should be reactivated.

## Whole repository regression

Full `pytest -q --tb=line tests` on exactly the isolated S21 source tree, with **no `--maxfail` and no exclusions**, exit code **1 (FAIL)**:

| Evidence | P8-S20 | P8-S21 |
|---|---:|---:|
| Passed | 4,983 | **4,995** |
| Failed | 25 | **15** |
| Errors | 0 | **0** |
| Warnings | 6 | 6 |
| Passed subtests | 41 | 41 |
| Runtime | 89.33s | 89.68s |

Ten and only ten previous failing node IDs are absent after S21, **zero new failures**. Two additional positive/negative transport-policy tests account for +12 overall passes. Remaining 15 failures (not waived): Patch3323 (2), Patch3324 (1), Patch337 (1), H6 historical (1), Market Movers height cutover (1), Performance refresh cache (1), K3 window-aware live funnel (2), K4 blocker (1), K5 one-click blocker alert (2), M5 weekly macro UI (2), and **S7 exact immutable frozen source provenance (1)**.

- Narrowed original five-file Telegram+PAPER suite: **47 passed / 10 failed** before changes; **59 passed / 0 failed** after addition of two retirement-policy controls.
- Independent Phase9E.0 Telegram route retirement suite included in final six-file targeted run: **62/62 PASS**.
- Focused P1/P2/P3/FUI + Custom Plan regressions: **234/234 PASS** on source with these edits. `node --check` Web root/Workspace JS, Python web and tracker compilation, test compilation and `git diff --check`: PASS. **Zero runtime implementation source files changed**.
- QA receipts: `/mnt/spot/ext/tmp/spot-live-ui-p8-s21-20261010/full_regression_s21.log`, `s21_safety_suite.log`, `p3_focused_s21.log`, `hm_route_safety.log`.

**P8 release remains blocked.** These QA fixture repairs do not prove natural executable READY, root deployment hash parity, independent holdout or profit; canonical READY ownership and irreversible retired Telegram route continue to be enforced.


## Release gate / next priorities

- The exact historical S7 frozen replay source checksum remains a **hard blocker**. It was already forensically attributed in S17 to subsequent source modifications and must not be rewritten or xfailed.
- Natural executable READY positive evidence, full passing tests, final SHA browser/UI acceptance, and approved P1/P2/P3 stack merge and Web-only production cutover remain incomplete. No change to production allowed on the basis of these test-only fixes.
- Recommended P8-S22: examine remaining Web K3/K4/K5/M5 UI assertions, distinguish historic DOM tokens from genuine authority regressions, and separately handle old CLI/bootstrap and High Mover presentation sidecars; always retain source gate tests and exact full-suite receipts.

## Change control

```text
CHANGE_ID=SPOT_V4_LIVE_UI_P8_S21_HIGH_MOVER_TELEGRAM_PAPER_QA_20261010
SECTOR_OWNER=EXISTING_WEB_QA_LEGACY_TELEGRAM_AND_MULTI_STRATEGY_PAPER_TESTS
CHANGE_TYPE=HISTORICAL_TEST_FIXTURE_AND_NEGATIVE_CONTROL_ONLY
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=FIVE_PYTEST_FILES_AND_RELEASE_DOC
EXPLICITLY_UNCHANGED=BS_READY,PAPER_RUNTIME,BE,TELEGRAM_ROUTES_AND_TOPICS,STRATEGY,PROFILE,SCHEDULERS,LIVE_ORDER,RESEARCH,S7_FROZEN_FIXTURES
INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=NO
SCHEMA_VERSION_BEFORE=UNCHANGED
SCHEMA_VERSION_AFTER=UNCHANGED
RESEARCH_EVIDENCE=HISTORICAL_MESSAGE_IDENTITY_EMULATION_WITH_NETWORK_MOCKS_ONLY
HOLDOUT=NOT_APPLICABLE_TO_PRESENTATION_FIXTURE_TESTS
FORWARD_VALIDATION=NO_NEW_FORWARD_VALIDATION
REPLACED_RULE=NONE
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=d5a7fe12a15db0716fd0c910b97929c7ba77e0f6
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

**Disposition: targeted QA PASS, global P8 release BLOCKED.**
