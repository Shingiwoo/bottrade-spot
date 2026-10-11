# S8 P0.12B — Other Spot schedulers mapped and exact-main non-stateful QA

Date: 2026-10-11. Project: Shingiwoo/bottrade-spot. Existing owner: S8 operational recovery / Spot V4 scheduler and PAPER cutover. CHANGE_ID=S8_P012B_WRITER_DEPENDENCY_SCOPE_AND_EXACT_MAIN_QA_V1.

**Scope: live-source read-only inspection + isolated synthetic QA + documentation. No production services/timers modified, no root execution, no state/ledger/Telegram read or write, no S8 cutover or Binance order.**

## Verified inherited completion

- S8 P0.12A PR #1122 **merged** into main at exact SHA `3566299c23932cae7338dec62c8fdb327624cb29` (head was cbbd868fb972784d3dba59a70d8174b7fb527b8c). Its three-timer operator-approved pause/drain/resume rehearsal took 36 seconds and returned all timers to active. Subsequent Unified BS and Signal Dev PAPER cycles resumed successfully.
- The P0.12A root-only writer census source exists in main and root operator packet is already documented in `SPOT_V4_S8_P012A_ACTIVE_WRITER_CLOSURE_AND_OPERATOR_ROOT_STEP_20261011.md`. Its exact upstream Git object at 05e769467a8441ef7c64060d973dfa641352d2f8 has SHA256 `5c7085ad895f0f0b1458d4421e0d0687dd5776db27b9b87f07046bc0e4fb6a4d`, independently rechecked from the current on-host Git object DB. **Do not ask the operator to repeat P0.6/P0.10/P0.11.**

## Secondary Spot timer mapping (read-only source evidence)

The active systemd timer list has eleven Spot-related timer entries, not only the three core timers originally paused in P0.12A. Metadata from unit `ExecStart` and bounded reads of the named **actual runtime source**, not the future Git S8 code, give these specific direct dependencies:

| Timer family | Source-declared paths | Direction grounded in source, NOT full transitive writer proof |
|---|---|---|
| A2 incremental refresh | `spot_v4_canonical_bs_plan_ready_v1/ready_feed.json`; `spot_v4_multi_horizon_outcome_dataset_v1` | Canonical READY is a **default input feed** at source line 29; dataset is a separate state/output root. Do not call A2 a canonical READY writer based on a regex path match. |
| Taker-flow forward cycle | `spot_v4_multi_horizon_outcome_dataset_v1/dataset.jsonl`; `spot_v4_taker_flow_forward_cohort_v1`, `spot_v4_taker_flow_forward_evaluator_v1`, `spot_v4_causal_feature_snapshot_v1` | Passes A2 dataset as an evaluator input; writes/reads its own forward evidence domains. No direct Signal Dev ledger path observed in bounded source scan. |
| Custom Signal | `spot_v4_unified_market_context_v1/latest.json`; `spot_v4_custom_signal_v1` | Market context is a **default input** (source line 22); custom-signal persistent output is separate. This is not proof of all nested imports. |
| Binance account-performance & reconcile | `spot_v4_binance_account_current_snapshot_v1`, `spot_v4_binance_account_performance_v2` | Separate account-reporting roots; do not attribute exchange trading order authority to these jobs. |
| FRED daily | `spot_v4_fred_daily_history_v1` | Separate macro history refresh. |
| Storage housekeeping | `spot_v4_research_storage_retention_v1` | Mutating retention helper; was successfully paused and resumed in P0.12A, not executed manually. |
| **Two transient Macro W42 units** | `spot_v4_weekly_macro_context_v1` | Scheduled rollover and official-adapter updates at **2026-10-11 17:02 and 17:08 UTC** (2026-10-12 00:02 and 00:08 WIB). Their staged shell wrappers use a pinned Git blob self-check, but their source files are presently UID994-writable under `/mnt/spot/ext/tmp`, and the transient systemd units expose no User override. They are **not** appropriate to ignore in a maintenance window crossing these times. Do not stop/cancel unrelated W42 automation without a separate scoped decision; stage reviewed root-trusted executable bytes before root execution when administering it. |

Other cron/indirect owners remain unverified. A positive source scan proves **path references**, not the absence of write access. The actual legacy Unified BS and Signal Dev code had already yielded 34 candidate research-domain names (33 directories present) in P0.12A. No additional automated source or runtime deployment authority has been introduced.

## Exact-source isolated tests (no production input)

The on-host Git object for exact main `3566299c23932cae7338dec62c8fdb327624cb29` was checked out into a **temporary detached worktree** with a bounded lifetime, removed afterward. No test was run inside the active legacy application checkout or against PAPER state. The active app Python environment does not have pytest installed: an initial standard pytest invocation exited immediately with `No module named pytest` — do not mark a full pytest suite PASS.

Available offline stdlib tests were instead run directly:

- `python -m unittest discover -s tests/ops -p 'test_spot_v4_s8_p012*.py' -v`: **25/25 PASS**.
- **37/37 PASS** additional unparametrized test functions in `tests/test_spot_v4_sonar_bridge_s8_readonly_acceptance_v1.py`, `tests/test_spot_v4_s8_exact_sha_preflight_readonly_v1.py`, and `tests/test_spot_v4_s8_root_env_attestation_readonly_v1.py`, invoked offline against synthetic fixtures. `pytest` functions depending on the `tmp_path` fixture were explicitly **not executed** and are not claimed green.
- **Total scoped offline QA: 62 PASS / 0 FAIL**. The isolated worktree was removed successfully; source/runtime not changed.

Tests are evidence of implementation behavior only; they do **not** prove natural actionable request consumption, correct live runtime environment, root-owned disk backup, nonduplicative PAPER events or safe S8 cutover.

## Remaining single next operator step and no-loop decision

The exact SHA-pinned P0.12A root census must be run once from a private root-owned copy (command already in the P0.12A documentation). SentinelX unprivileged UID994 cannot read all /proc FDs, protected UID980 pair nor root cron, and unrestricted sudo is blocked by host policy; do not bypass that policy. That census intentionally returns exit 4/NO-GO, even with complete read-only counts: it **does not** itself authorize snapshot.

After operator census, choose the minimal actual writer/timer coverage, execute a separately reviewed bounded consistent snapshot + real protected isolated restore, then decide S8 PAPER cutover from evidence, including natural request→Generation→READY→PAPER acceptance. Do not repeat disk sizing, re-run already completed P0.10/P0.11 or confuse manual LIVE orders with PAPER acceptance. Never relaunch the old S8 cutover script from 2026-10-08.

**STATUS: EXACT_MAIN_OFFLINE_QA_62_PASS; SECONDARY_TIMER_DEPENDENCIES_CLASSIFIED_AS_SOURCE_REFERENCES; ROOT_CENSUS_PENDING; REAL_BACKUP/RESTORE_PENDING; S8_RUNTIME_UNCHANGED; S8_PAPER_CUTOVER_NO_GO.**
