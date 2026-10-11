# S8 P0.4 — Unified Attention Sonar sidecar timeout observability

Date: 2026-10-11
Status: **SOURCE-ONLY DIAGNOSTIC REPAIR; NOT DEPLOYED; S8 PAPER NO-GO**.
Change ID: SPOT_V4_S8_P04_UNIFIED_ATTENTION_SONAR_TIMEOUT_EVIDENCE_V1
Sector owner: existing Unified BS orchestration + Unified Attention Sonar observer. This change does not add an observer, process, signal, strategy or scheduler.

## Baseline and root-cause evidence

- Verified latest Git main at session start: `503d7bd915e9cd34436789be31577356ad47a4db`, which includes merged P0.1, P0.2 and P0.3b documentation.
- Actual legacy production `scripts/spot_v4_strategy_matrix_shadow_v1.py::_run_unified_attention_sonar_sidecar` launches the Sonar subprocess via `subprocess.run(..., timeout=15, capture_output=True, text=True)`. A `TimeoutExpired` is currently caught as a generic exception and returns only `FAIL_OPEN` plus `error_type`, without elapsed time or fixed budget. No change to this 15-second deadline is justified by the available observations.
- Legacy Sonar writer uses `.<name>.json.<pid>.tmp`, `write_text` and `os.replace` without cleanup. P0.1 cleanup is in Git but not installed in immutable root release `044de338988050e0f7628f5c7be5e564e1ae98b1` or legacy writer runtime.
- At 2026-10-11 09:45 UTC, **202** historical `.tmp` files were present in the Sonar research root, up from **201** in previous read-only snapshots. Only metadata was read, with no deletes/moves/quarantine.
- As of 09:42 UTC, `forward_state.json` was **211,198,436** bytes and `forward_latest.json` **209,407,039** bytes. This makes serialization and writes potentially significant relative to the 15-second subprocess deadline; file size alone does not prove it timed out.
- Limited inspected journal query did not provide a confirming `TimeoutExpired` event; therefore **PRODUCTION_TIMEOUT_CAUSALITY=UNCONFIRMED**. A private synthetic subprocess test demonstrates that a parent-side Python `subprocess.run(..., timeout=...)` can terminate its child while leaving a partially/fully written `.tmp` in an isolated fixture. That establishes a possible mechanism, not root cause attribution for all old files.

## Minimal code change

File `scripts/spot_v4_strategy_matrix_shadow_v1.py` only:

1. Keep timeout exactly **15 seconds**. Preserve subprocess command, S8 inherited child environment boundary, payload, legacy flags and existing PASS/FAIL_OPEN behavior.
2. Observe wall-clock duration with monotonic timer around the real subprocess call. Add bounded nonnegative integer `elapsed_ms` and constant `timeout_seconds=15` plus `timed_out` to the sidecar result. Actual `TimeoutExpired` yields `timed_out=true` and original `error_type=TimeoutExpired`, without copying the exception payload, stdout or stderr.
3. On any other Python exception: preserve `FAIL_OPEN`, original error class and add `timed_out=false`. Nonzero child exits remain `FAIL_OPEN`. Successful child returns remain `PASS`. Missing source short-circuit returns the existing unchanged skip contract.
4. Import `TimeoutExpired` from the standard-library `subprocess` module separately, not via the local `subprocess` reference; in S8 candidate mode that reference is replaced by a credential-restricted `subprocess.run` wrapper without attributes for exception classes.
5. No new ledger/writer, persistent state schema, retry, forced promotion, timeout extension or interrupt policy. Diagnostic fields appear only when the modified source is deployed under a future gated exact-SHA release.

## Tests and required governance

New tests: `tests/test_spot_v4_s8_p04_sonar_sidecar_timeout_evidence_v1.py` cover successful subprocess with exact output parity and 15-second deadline, failed return code, TimeoutExpired without leaking subprocess output, generic OSError, missing input skip with no subprocess, monotonic clamp and genuine synthetic process timeout leaving a fixture temp. All tests are isolated and do not touch live Sonar files or services.

Run targeted regressions and local canonical governance with actual PR change manifest plus documentation sync against exact Git base/head, without invoking any paid GitHub Actions. Document postmerge SHA and tests after merging.

## Safety gates / next session

- `CURRENT_RUNTIME_TOUCHED=NO`, `EXISTING_ORPHANS_REMOVED=NO`, `LEGACY_TIMERS_RESTARTED=NO`, `PAPER_READY_BE_LIVE_MUTATION=NO`, `S8_CUTOVER=NO_GO`.
- This change does not cure orphan growth on an ungraceful kill. Revisit whether subprocess deadline needs a separate **performance-evidence-led** repair, using natural postdeployment `timed_out` and `elapsed_ms` cohorts, output state sizes and job scheduling budget; **do not change timeout arbitrarily**.
- Future quarantine still requires complete writer/scheduler mapping, coordinated freeze, verified state/ledger/dedup backup, SHA-manifest and independent restore rehearsal, including the one vanished FD race in the root P0.3b receipt.
- Installed `044de338...` remains immutable and inert; existing services still run legacy code. No root script execution in this session.

## Exact-source local QA and unrelated pre-existing test pin

- During broad verification of the P0.4 branch, an existing static Sonar regression required the literal source text `timeout=15`. P0.4 now preserves this **exact** legacy source contract while reporting `timeout_seconds=15`; no deadline extension.
- A separate `test_spot_v4_bs_fresh_rotation_refresh_v1.py::test_internal_scanner_blob_is_pinned` expects a stale Git client blob hash (`b854d9364525b095bf88fa4557958aec87af88ed`). The exact Git base `503d7bd915e9cd34436789be31577356ad47a4db` and P0.4 branch both have unchanged client blob `acb3eddacfddd979abfa72b2be1c02caa05044d0`. The test was **independently reproduced failing at exact base**: one failure, five deselected. This is a **pre-existing unrelated fixture pin**, not introduced by P0.4; fixing it belongs to a separate reviewed regression-baseline change and must not be silently included in P0.4.
- With ONLY this known pre-existing pinned test deselected, broad local scoped tests: **524 passed, 1 deselected**. New P0.4 + existing Unified Attention Sonar focused suites: **25 passed**. Canonical governance, documentation sync, `git diff --check` all PASS on PR head before this QA note. No paid hosted CI was dispatched.
- The initial broad attempt, before restoring the literal source guard, produced 523 passed and two failures (one new static guard plus the unrelated baseline pin). This was corrected by restoring `timeout=15`; the unrelated stale pin is retained as an explicit known failure. Do not claim 525/525.

## Postmerge audit — 2026-10-11

- PR [#1096](https://github.com/Shingiwoo/bottrade-spot/pull/1096) **MERGED** at source SHA `26f96f9e516ab6bccd34ecad2d25f02ac3553159`, Git tree `d15ce5c2a944d9bed1cb38dffe228e0168b14a0a`. Verified main base SHA was `503d7bd915e9cd34436789be31577356ad47a4db`.
- Before merge, exact revised PR source ran **524 passed, 1 deselected** in selected regression. Only deselected test was `test_spot_v4_bs_fresh_rotation_refresh_v1.py::test_internal_scanner_blob_is_pinned`, independently reproduced as failing on the unchanged base. Do not claim 525/525.
- Exact merged Git checkout ran **25/25 PASS** for Sonar and P0.4 tests, canonical governance with genuine PR body **PASS**, documentation sync **PASS**, and `git diff --check` **PASS**. The zero-paid-GitHub-Actions gate passed; no hosted Actions used.
- Production root installed source remains `044de338988050e0f7628f5c7be5e564e1ae98b1` and legacy service executables use their previous source paths. The P0.4 fields will only be emitted if separately deployed through a reviewed exact-Git-SHA release; no live timeout cohort exists yet.
- The previous P0.3b root receipt recorded a vanished FD race but no writer freeze. At 09:45 UTC the unmodified legacy Sonar directory contained 202 `.tmp` files; no deletion, quarantine, restart, runner change, timer extension or S8 PAPER cutover was performed.

FINAL_STATUS=S8_P04_SOURCE_DIAGNOSTICS_MERGED__QA_524_PASS_1_PREEXISTING_DESELECTED__EXACT_MERGE_25_PASS__NO_DEPLOY__PRODUCTION_TIMEOUT_UNCONFIRMED__QUARANTINE_NO__S8_NO_GO
