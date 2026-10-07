# Spot V4 P0 Entry Quality — S8 Production Readiness Closeout

**Date:** 2026-10-06  
**PR:** #865  
**Assessed head:** `d6078f5b973de6ad2938e0a74d40d7ba9d9272bb`  
**Current main:** `2e6124ca895cfecdd05fd8029d28528562cfd299`  
**Current runtime source SHA:** `851e6ed825f59e2dd470e81956a220a84fe9269d`

## Final S8 decision

```text
PR_REVIEW_MERGE          = READY
RUNTIME_CUTOVER          = BLOCKED
PRODUCTION_PROFITABILITY = UNPROVEN
```

PR #865 is code-review/merge ready after S2-S7 implementation, causal replay, differential regression, and safety review.

Runtime activation is intentionally **not authorized in S8**. Canonical runtime cutover still requires a reviewed merged exact SHA, forward validation, exact-SHA staging, runtime parity, deployment receipt, and the existing Spot V4 cutover gates.

This distinction is mandatory under `docs/canonical/SYSTEM_CONTRACT.md`: software PASS is not evidence of trading profitability.

## Source scope

Exactly eight production source modules differ from current main:

1. `screener_v33/spot_v4/causal_market_context_v1.py`
2. `screener_v33/spot_v4/unified_market_context_v1.py`
3. `screener_v33/spot_v4/unified_invalidation_research_v1.py`
4. `screener_v33/spot_v4/unified_generation_requalification_v1.py`
5. `screener_v33/spot_v4/final_entry_policy_research_v1.py`
6. `screener_v33/spot_v4/final_qualification_research_v1.py`
7. `screener_v33/spot_v4/final_target_exit_plan_research_v1.py`
8. `screener_v33/spot_v4/canonical_bs_plan_ready_v1.py`

No systemd unit, deploy script, Telegram delivery implementation, PAPER settlement implementation, BE handoff implementation, or live-order implementation is changed by this P0.

Static diff scan found no newly added order/network action token such as `create_order`, `new_order`, `send_order`, `requests.*`, `httpx`, `subprocess`, or Telegram send action in the eight changed source diffs.

All eight modules import successfully using the current runtime Python environment.

## Regression result

### Clean PR-owned / compatibility gate

```text
pytest clean suite                         = 324 PASS
known exact-main baseline failures        = 13 DESELECTED
PR-unique failures                        = 0

Signal Dev self-runner                    = 24/24 PASS
Phase9C consumer self-runner              = 4/4 PASS

effective clean assertions                = 352 PASS
```

The clean suite covers:

- Unified Market Context;
- invalidation;
- generation requalification;
- entry policy;
- qualification;
- target/exit;
- canonical READY;
- READY runner;
- Phase9D presentation compatibility excluding exact-main baseline failures;
- Telegram route retirement/cleanup;
- FAST admission lifecycle;
- FAST forward quality;
- FAST-strength admission/minute refresh;
- multi-strategy PAPER lifecycle excluding exact-main baseline failures;
- execution failure taxonomy;
- entry-quality forensic fixtures;
- S7 replay fixtures;
- RC1 discovery/cutover hard blocks;
- documentation policy;
- READY direction-quality forensic;
- final Telegram dry-run;
- crypto-only READY Telegram contract.

### Exact-main differential baseline

The following 13 tests fail on **both** PR #865 and exact current main `2e6124ca...` with the same failure class. They are therefore existing repository debt, not PR #865 regressions:

1. `test_research_structural_targets_are_annotation_only`
2. `test_research_structural_target_spacing_does_not_change_plan`
3. `test_stale_or_mismatched_evidence_is_ignored_not_symbol_joined`
4. `test_runner_writes_pending_state_without_ready_effect`
5. `test_fresh_projection_is_read_only_and_keeps_null_sectors`
6. `test_open_positions_are_distinct_from_observation_active`
7. `test_closed_is_terminal_and_history_survives`
8. `test_api_retries_only_transient_snapshot_commit_window`
9. `test_health_reports_updating_for_transient_snapshot_commit_window`
10. `test_api_failure_and_legacy_route_are_closed`
11. `test_active_signal_web_surface_contains_trigger_and_lane_badges`
12. `test_tp_first_hit_times_highest_tp_and_mfe_mae`
13. `test_same_bar_target_and_invalid_resolves_conservatively`

These failures include stale Target/Exit expectations already present on main, a READY-runner test fixture missing the newer `consumer_state` argument, existing presentation fixture/cache-version drift, missing FastAPI in this runtime test environment, and two existing PAPER lifecycle fixtures missing required close geometry.

S8 does **not** repair this unrelated baseline debt inside PR #865.

### Self-runner invocation correction

`test_spot_v4_canonical_signal_dev_paper_v1.py` and `test_spot_v4_phase9c_consumer_connection_v1.py` are self-running test files rather than normal pytest-fixture modules. Invoking them through pytest creates false fixture errors. Their supported direct invocation passes:

```text
PHASE9_SIGNAL_DEV_TARGETED_TESTS = 24/24 PASS
PHASE9C_CONSUMER_CONNECTION_TESTS = 4/4 PASS
```

## S7 causal behavior evidence carried into S8

```text
signals replayed                         = 23/23
future leakage                           = 0
source feature parity                    = PASS

old READY                                = 23
new admission READY                      = 5
new admission WAIT                       = 18

likely historical false-positive blocked = 16
potential false-negative review          = 1
```

Mandatory controls remain:

- **RLC #806:** WAIT at S2 invalidation authority; old SWING 5M stop cannot survive.
- **NOM #812:** READY at original healthy decision; later admission revalidation waits after actual resistance rejection.
- **WIN #809:** execution validator remains unchanged; new entry policy preempts earlier.
- **ATOM #807:** remains READY at decision and admission, preserving anti-overfilter behavior.

The 16 blocked historical INVALID/no-TP cases are retrospective forensic evidence only. They are not a forward win-rate claim.

## Binance compatibility check

Latest Binance Developer documentation was checked again on 2026-10-06.

Relevant public market-data endpoints remain available, including:

- `GET /api/v3/klines`;
- `GET /api/v3/exchangeInfo`.

Documented Spot trading filters still include exchange/symbol constraints such as:

- `PRICE_FILTER`;
- `LOT_SIZE`;
- `MIN_NOTIONAL`;
- `NOTIONAL`.

PR #865 does not move those exchange constraints into BS or modify BE execution. BS remains responsible for opportunity/trading-plan authority; execution-boundary exchange normalization remains downstream.

## Risk assessment

| Risk | Rating | S8 assessment |
|---|---|---|
| Code correctness | LOW | targeted + differential regression clean; no PR-unique failures |
| Future leakage | LOW | S7 23/23 replay is future-leak free |
| Over-filtering | MEDIUM | cohort moves 18/23 to WAIT; ATOM control survives, but forward validation is still required |
| False-negative risk | MEDIUM | NOM admission revalidation is one bounded review case |
| Runtime integration | MEDIUM | runtime still on old SHA; no parity/cutover has been attempted |
| Telegram duplication | LOW | Signal Dev/consumer regression passes; Telegram code unchanged |
| PAPER settlement | LOW/MEDIUM | PR does not modify settlement; existing main has unrelated stale PAPER fixture debt |
| BE/live order | LOW | BE/live order code unchanged; hard-block tests remain PASS |
| Profitability | UNKNOWN | software/replay PASS cannot establish forward profitability |

## Rollback target

Before any future cutover, preserve:

```text
CURRENT_RUNTIME_SOURCE_SHA
= 851e6ed825f59e2dd470e81956a220a84fe9269d
```

Rollback must restore the exact pre-cutover runtime blobs/manifest and source provenance for the eight source modules if any activation gate fails.

No rollback action is needed in S8 because runtime has not been modified.

## Controlled cutover checklist

### A. Review / merge gate

- [x] PR head clean and mergeable at S8 assessment.
- [x] Current main rechecked and unchanged at `2e6124ca...`.
- [x] S7 causal replay PASS.
- [x] S8 differential regression PASS.
- [x] Canonical behavior/contracts documented.
- [x] Known main-baseline failures explicitly separated.
- [ ] Human review / merge completed.

### B. Forward validation gate — required before canonical runtime activation

- [ ] Run natural forward cohort with the merged implementation in non-live validation mode.
- [ ] Confirm no systematic all-WAIT collapse.
- [ ] Confirm healthy FAST/MEDIUM controls continue to progress.
- [ ] Confirm SWING opportunities fail closed when structural 1H/4H invalidation evidence is genuinely absent.
- [ ] Review NOM-style current revalidation WAIT cases for false-negative concentration.
- [ ] Confirm no identity drift, future leakage, or causal-cut mismatch.
- [ ] Record forward-validation artifact and explicit promotion decision.

No profitability threshold is invented in S8. Promotion must use the repository's current approved forward-validation criteria.

### C. Exact-SHA PAPER cutover preflight

After review/merge and forward-validation approval:

1. freeze the reviewed **merged exact SHA**;
2. create a clean Git worktree from that SHA;
3. rerun S8 regression from that exact SHA;
4. verify S7 evidence/checksum artifacts;
5. retain a backup of current runtime blobs and provenance;
6. stage source from the exact reviewed SHA only;
7. import/probe all changed modules with runtime Python;
8. verify no systemd/deploy-script drift;
9. run application/runtime integrity verifier;
10. verify `BLOCK_LIVE_ORDER=true` and live execution remains hard-blocked;
11. activate only the intended PAPER/canonical BS path;
12. verify exact source/blob hash parity;
13. record runtime `SOURCE_GIT_SHA`;
14. run first natural scheduler cycle;
15. verify no retroactive historical READY promotion;
16. verify no duplicate/replayed Telegram episode;
17. verify Signal Dev/PAPER consumers remain canonical owners;
18. create deployment receipt containing exact SHA, hashes, activation time, backup/rollback target, and validation results.

### D. Abort / rollback criteria

Abort activation immediately if any of the following occurs:

- source/hash parity mismatch;
- current or future candle leakage;
- missing lane-aware invalidation evidence is silently downgraded to 5M;
- support-safe stop rule is bypassed;
- healthy control cohort collapses unexpectedly;
- historical READY is re-emitted as a new signal;
- Telegram duplicate episode appears;
- PAPER owner duplication appears;
- live-order hard block changes;
- verifier/snapshot integrity fails.

Rollback to the pre-cutover runtime backup and `851e6ed8...` provenance before further diagnosis.

## S8 conclusion

```text
PR #865:
  READY FOR REVIEW / MERGE

Canonical runtime:
  NOT YET AUTHORIZED FOR CUTOVER

Reason:
  merged exact SHA + forward validation + exact-SHA parity/receipt still required
```

The P0 implementation work is complete through S8. The next activity is not another rule-design session; it is review/merge followed by controlled forward validation and, only if that passes, a Git-first exact-SHA PAPER cutover.
