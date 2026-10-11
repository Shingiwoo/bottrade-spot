# S8 P0.12A — Operator root audit receipt and recovery scope

Date: 2026-10-11 UTC. Existing owner: Spot V4 / S8 PAPER recovery. No runtime mutation in this follow-up.

## Exact operator-provided evidence

- Script SHA256: 5c7085ad895f0f0b1458d4421e0d0687dd5776db27b9b87f07046bc0e4fb6a4d; root-private audit.py verified OK. Executed source from commit 05e769467a8441ef7c64060d973dfa641352d2f8, matching merged source 3566299c23932cae7338dec62c8fdb327624cb29.
- AUDIT_EXIT=4 expected NO-GO; AUDIT_ERROR=NONE; no privileged execution error.
- ROOTS=46 source candidate names, not 46 proven writer processes and not 46 mandatory backup roots.
- Cron: 20 configured executable entries, 5 files, zero direct sensitive-root references, indirection_not_resolved=true.
- Writable FDs: 3 across 2 processes; domain focused_position_intelligence_v1: 1; multi_horizon_outcome_dataset_v1: 2; pids_checked=174; scan_errors=1.
- WRITER_COVERAGE=false and S8_CUTOVER=false are correct, not evidence of corrupted data.
- Root-private report SHA256: fe0d9d89cb949c9e04c68ee86060f268ff3fdf2743636f75ff8419054217d883.

## Direct runtime/source correlation on control-plane

- A subsequent nonroot live check captured a writable dataset descriptor from PID 1822495 (UID994, systemd cgroup spot-v4-a2-incremental-refresh-v1.service). The A2 timer remains active/enabled. The running A2 research scripts write their own dataset.jsonl, latest_summary.json, manifest.json, cursor and cached bars within the multi-horizon dataset subtree.
- Deployed presentation/current/spot_v4_web/focused_position_store.py implements writes of Focused Positions state; deployed focused_position_adapter.py points to research/spot_v4_focused_position_intelligence_v1. fresh-rotation-web.service is active. FPI writer PID was not reobserved in subsequent nonroot sample; web attribution is likely but not verified at precise process level.
- Neither running legacy Unified BS strategy_matrix_shadow_v1.py nor canonical_signal_dev_paper_v1.py directly references the two FPI/A2 directory identifiers. This does not rule out transitive or indirect dependencies.
- Three core timers (Unified BS, Signal Dev PAPER and Storage Housekeeping) remain active/enabled. Web and A2 were not stopped.

## Snapshot boundary decision and next specific action

1. S8 migration needs coherent preservation of canonical READY and its source inputs, Signal Dev signal/trigger/evaluation/event journals and Telegram delivery/dedup/route states, PAPER lifecycle and migration mapping, and protected UID980 Micro pair latest.json+state.json. Final allowlist must come from actual read/write dependencies, not regex name count.
2. Do not stop the Web UI or A2 research timer merely because those files were open for writing. Treat those as separate candidate domains until actual dependencies show that they mutate the S8 recovery set.
3. Before the real snapshot, close the remaining hard gaps: cron wrapper indirection, one proc scan error, trusted protected Micro producer/drain, and exact nested writer paths. Three-timer natural-drain+resume previously PASS but did not freeze all possible writers.
4. Next bounded P0.12B work must be an operator-controlled real backup and isolated restore of the exact S8 recovery set: capture original timer states, arm independent auto-resume, pause only confirmed owners, naturally drain, verify quiescence of scoped paths, snapshot with SHA manifest, perform real restore to separate protected directory, reconcile Telegram dedup/PAPER ledger, and restore all timer states. No temp deletion or Binance LIVE changes.

FINAL_STATUS=ROOT_READONLY_AUDIT_PASS__A2_WRITER_CONFIRMED__FPI_WEB_SOURCE_IDENTIFIED_PID_UNCONFIRMED__GLOBAL_WRITER_COVERAGE_INCOMPLETE__NO_BACKUP__NO_CUTOVER__PRODUCTION_MUTATION_NONE
