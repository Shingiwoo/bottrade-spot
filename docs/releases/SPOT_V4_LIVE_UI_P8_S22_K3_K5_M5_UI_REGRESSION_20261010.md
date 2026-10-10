# BOTTRADE-SPOT P8-S22 — K3/K4/K5/M5 UI Historical Test Contract Reconciliation

Date: 2026-10-10 WIB, one bounded repair session (maximum 20 minutes).

**Disposition: P8 global release remains BLOCKED; QA-only historical test updates; no production deployment or code changes.**

## Source of truth and operator safety

- GitHub: `Shingiwoo/bottrade-spot`, Draft PR #1060, starting SHA `0e4a0b10a96a04eff62253a3f8b4c3438c0aeba5`; base Draft P2 #1058, behind that P1 #1057. Read-only `main` at session start: `1b589bf4b06f613958e9875bc47627138b9cc4e6`.
- Canonical rules: `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`, `docs/canonical/CHANGE_CONTROL.md` and previous P8-S21 receipts. BS decides tradable candidates and immutable READY plan; BE executes; Web, Custom Signal, macro, Market Movers and Quick Lens have **no execution/READY authority**.
- VPS current Web endpoint `/api/v3/live-root` HTTP **200** at start. Runtime untouched. All changes confined to **seven pytest files** and this Git release note, using an isolated QA clone. No LIVE orders, Telegram sends, production restart, source-code mutation, new services, scheduler, or schema migration.
- S21 QA cleanup completed before starting: verified archived exact SHA `0e4a0b10a96a04eff62253a3f8b4c3438c0aeba5`, clean checkout and saved logs; removed old checkout. QA-only Python dependencies transferred to a fresh isolated S22 QA directory and checked before use. S21 log files retained. A dedicated QA `venv` with `.pth` pointing **only to isolated dependencies, not the repo root**, was added later to make subprocess tests reproducible even when they intentionally remove `PYTHONPATH`. No global Python packages or production environment were mutated.

## Nine initial failing assertions and exact reasons

Initial selected six test modules: **34 PASS, 9 FAIL**. All nine were stale assumptions about V4 Web/archival cutover presentation (no application logic change):

1. **K3 Quick Lens:** function now `quickLensMatches(row, payload)` so presentation-only near-entry checks can consume the authoritative read-only payload. Test asserts `verifiedNearForPresentation(...)` is required and preserves `Primary-4 dimmed, not removed`; never adds a second decision owner.
2. **K3 Workspace URL:** historical unconditional `params.set("opportunity_id",...)` was replaced by selection-source-aware, **all-fields-complete** tuple handling. Tests explicitly assert `opportunity_id/generation_id/signal_id/plan_hash` tuple completeness, forwarding only for exact READY/PAPER or decision source, plus strict `require_exact_identity=1` for READY/PAPER. Discovery rows must not generate fake immutable-plan identity.
3. **K4 reconciliation schema:** producer `spot_v4_web/candidate_reconciliation.py` is already `1.2.1`, not old `1.2.0`. Every protected row retains WHY/BLOCKER/NEXT, `decision_authority=NONE` and `execution_effect=NONE` assertions.
4. **K5 tracker snapshot:** old raw substring `"&reconciliation_only=true"` replaced by the existing encoded query construction. Test **calls** `_reconciliation_snapshot("NILUSDT", "UO-A/B")` with `_api_json` mocked, checks `opportunity_id=UO-A%2FB&reconciliation_only=true` and timeout 20s. No real network call; stale/identity fail-closed tests preserved.
5. **K5 triggered alert:** alert header now explicitly `CUSTOM ALERT · REQUALIFICATION · NON-CANONICAL` plus `BUKAN CANONICAL SIGNAL · NO EXECUTION AUTHORITY`; test checks that explicit warning, previous/current blockers, trigger, source, and `Decision Authority: NONE` / `Execution Effect: NONE`, `Canonical READY: NO`. No Telegram sent or authority promoted.
6. **M5 weekly macro UI:** root Web JS asset version now paired `spot-live-ui-p3-s14-20261010` rather than `glossary2a1`. The Quick Lens signature now takes `payload`; the test continues asserting macro is absent from Quick Lens / blocker / alert code paths, no browser macro market fetch, and explicit presentation-only context.
7. **Market Movers historical exact-SHA cutover:** archived `deploy/market_mover_top10_height_v1/cutover.sh` **actually pins** `/static/app.css?v=10a34` in both source and HTTP acceptance, not the stale test assertion `10a35`. Test now checks **its own historic bundle version**, with root-only, atomic rollback, `BE_TIMERS_ENABLED=0`, 10 gainers/losers, and fixed-string preflight retained. No modification of the historical deployment script and **no attempt to deploy it on current P3**.
8. **Performance cache:** current standalone Performance page uses JS `v=10b5`, not test's `10b4`. Refresh idempotence, retained filters and selected-detail state, no overlapping requests, and atomic table updates still tested.

## Additional historical test compatibility diagnosis (no runtime code)

The first full test run with the inherited QA interpreter showed **5 further non-S7 failures** after nine UI test fixes: three subprocess bootstrap tests (Patch3323 ×2, Patch3324 ×1) could not import pandas after intentionally removing `PYTHONPATH`, H6 historical parquet could not import `pyarrow`, and Patch337 found a timestamp fixture error under pandas 3.

- These three `python script.py --help` subprocess tests are specifically designed to verify **repo/package bootstrap from an external working directory**. They intentionally strip `PYTHONPATH`. Instead of changing that invariant or modifying production scripts, S22 used a **private QA Python venv** whose vendor `.pth` makes installed pandas available via the interpreter's site-packages, while still keeping the repo root absent until the scripts bootstrap it themselves. **No pytest test assertion is changed** for Patch3323/3324.
- Installed `pyarrow` into the **QA-only** dependency path to reproduce H6 Parquet provider's month-cache behavior. The H6 source/test are unchanged.
- `tests/test_patch_336.py::generic_frame()` constructed `close_time` by adding nanosecond frequency offsets to `DatetimeIndex.asi8` values without first normalizing the index unit. In pandas 3 a `date_range` can have `datetime64[us]` resolution, so its `asi8` produces microseconds, yielding incorrect 1970 timestamps when passed to `pd.to_datetime` as if they were nanoseconds. **Test-only fix** explicitly converts to `times.as_unit("ns").asi8` and passes `unit="ns"` to `pd.to_datetime`; verified last close time `2026-07-20 20:59:59.999+00:00` is after its `2026-07-20 20:00:00+00:00` open time. No trading-source timestamp semantics changed.
- Full compatibility four-test-file subset including 3323, 3324, 337, and H6: **38/38 PASS** under the private QA venv. Previous 5 failures now have defensible isolated-environment and fixture resolutions.

## Test receipt

- Selected 6-file K3/K4/K5/M5/Market Mover/Performance suite after edits: **43/43 PASS**.
- Full project and P3-focused regression results will be recorded below from the exact same isolated checkout (no test skips, no assertion suppressions, historical S7 frozen gate stays strict).

### Full, exhaustive selected-source test pass/fail comparison

Both full runs used **all `tests/`**, no `--maxfail`, no forced skip and no relaxed S7 expected/actual check. Only isolated source checkout and isolated test Python dependencies were used, `BLOCK_LIVE_ORDER=true`, `LIVE=false`, `PAPER_TRADING=true`.

| Metric | P8-S21 inherited | S22 UI-patched ordinary interpreter | **S22 final QA venv** |
|---|---:|---:|---:|
| Passed | 4,995 | 5,004 | **5,009** |
| Failed | 15 | 6 | **1** |
| Setup/errors | 0 | 0 | **0** |
| Warnings | 6 | 6 | 6 |
| Passed subtests | 41 | 41 | 41 |
| Execution time | 89.68s | 86.47s | 79.50s |

- Compared by **exact failed pytest node IDs**: 14 of S21's 15 failures resolved, **0 newly failing IDs**. The sole remaining failure is `tests/test_spot_v4_ready_starvation_s7_causal_replay_v1.py::test_s7_ready_starvation_replay_regenerates_exactly`.
- Final run **exit code 1**: `1 failed, 5009 passed, 6 warnings, 41 subtests passed`. The frozen S7 exact manifest/source hash gate **remains FAIL** and **was neither modified nor bypassed**. Independent repo provenance audit in P8-S17 confirmed different historical Git blob generations; no successor evidence/holdout is approved.
- Post-edit focused P1/P2/P3/FUI/Custom Plan: **234/234 PASS**. Selected UI + Patch33xx + H6: **88/88 PASS**. Root JS/Workspace JS Node syntax checks, Web app/reconciliation/Custom Signal tracker Python compilation and Git whitespace checks PASS.
- Archived test traces (isolated VPS): `/mnt/spot/ext/tmp/spot-live-ui-p8-s22-20261010/full_regression_s22.log`, `full_regression_final_venv_s22.log`, `p3_focused_final_venv.log`, `extra_selected_final_venv.log`, `remaining_five_triage.log`, `legacy_compat_after.log`. Test-only 2026-10-10 S21 logs retained separately.

**Decision:** S22 is a reproducible QA remediation, **not** a trading/source deployment approval. There is still an unresolved integrity failure, no natural positive executable READY acceptance, no independent holdout/forward promotion approval, and no exact-SHA Chromium plus Web-only production release receipt. No merge, deployment, Telegram send, order or restart was performed.


## Remaining global gates

- **S7 frozen replay mismatch** retains its unwaived exact provenance assertion. Source/hash drift documented by Git in S17; successor frozen fixture cannot be generated/approved solely to make P8 CI green.
- Full-repo zero-failure suite, natural executable READY with fresh Binance ask/size/depth/zone evidence, approved P1/P2/P3 PR ordering, and browser/runtime exact SHA final acceptance remain pending. No merge or production deploy in S22.
- For P8-S23, prioritize **S7 frozen evidence provenance/governed successor eligibility**, independent holdout, stacked PR review and final Chromium/exact-source acceptance; do not modify trading code or frozen evidence to make suite green. If any new full-regression failures remain in the receipt, audit those independently before any release.

## Change-control receipt

```text
CHANGE_ID=SPOT_V4_LIVE_UI_P8_S22_UI_HISTORICAL_REGRESSION_20261010
SECTOR_OWNER=WEB_PRESENTATION_QA
CHANGE_TYPE=PATCH_HISTORICAL_PYTEST_ASSERTIONS_TIMESTAMP_FIXTURE_AND_MOCKED_K5_TEST
CANONICAL_BEHAVIOR_CHANGE=NO
DIRECTLY_AFFECTED=SEVEN_PYTEST_FILES_AND_ONE_RELEASE_DOC
EXPLICITLY_UNCHANGED=BS_READY,BE,TELEGRAM,PAPER_RUNTIME,STRATEGY,PROFILE,SCHEDULERS,LIVE_ORDER,S7_FROZEN_SNAPSHOT,CANONICAL_EXECUTION
INPUT_CONTRACT_CHANGE=NO
OUTPUT_CONTRACT_CHANGE=NO
SCHEMA_VERSION_BEFORE=UNCHANGED_PRODUCTION
SCHEMA_VERSION_AFTER=UNCHANGED_PRODUCTION
HOLDOUT=NOT_GENERATED
FORWARD_VALIDATION=NO_NEW_FORWARD_VALIDATION
RETIRED_COMPONENTS=NONE
ROLLBACK_TARGET=0e4a0b10a96a04eff62253a3f8b4c3438c0aeba5
DEPLOY_SHA=NOT_DEPLOYED
RUNTIME_PARITY=NOT_CLAIMED
DOCUMENTATION_UPDATED=YES
```

**Final: QA regression reconciliation successful; P8 release BLOCKED.**
