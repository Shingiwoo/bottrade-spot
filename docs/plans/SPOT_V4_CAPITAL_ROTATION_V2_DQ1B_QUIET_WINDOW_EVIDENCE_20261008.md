# DQ1B Unified BS quiet-window observation — controlled research v1

Date: 2026-10-08 (WIB). Research-only one-PR session. The latest canonical
project handoff is Library H12 and SOP ANALISIS CRYPTO v2.1.
Previous completed PRs #993/#995/#996/#999/#1003/#1004 are **not**
reimplemented here. Git base main was `3b573525b05d481caf06454a7ebfb7312125c3b1`.

## Problem and current operator blockers

- The owner-run DQ1B four-symbol preview 2026-10-08T06:01:06Z reported
  BTCUSDT, ETHUSDT, ONEUSDT and LSKUSDT 4/4 eligible with D1 cutoff
  Oct 5, but load1=2.3994 >1.5 -> `FINAL_STATUS=WAIT_RESOURCE`;
  no writes. The `WAIT_RESOURCE` output handler from PR #1003 works.
- PR #1004 capacity probe found bursty load and CPU PSI contention:
  non-saturated CPU samples can coexist with runnable-task waiting.
  The existing absolute load1 <=1.5 resource gate remains untouched.
- SentinelX `systemctl show` at 2026-10-08T06:19:20Z: Unified BS
  timer active; last trigger 08:15:34 CEST (13:15:34 WIB), next trigger
  08:20:03 CEST (13:20:03 WIB); service `Result=success` and exit 0
  on previous cycle; service inactive between cycles is **expected**.
- Later read-only check at 2026-10-08T06:21:42Z: load1 2.85,
  CPU PSI some avg60 ~27.38%, Unified BS service `activating`, timer
  `active`, archive producer not running.
- A timer that can fire every ~5 minutes cannot guarantee a quiet
  uninterrupted 10-minute repair merely because load1 temporarily
  falls below 1.5. Do **not** stop Unified BS or disable its timer
  to create a window without an independently reviewed operational plan.

## Added source-only observer

`scripts/spot_v4_capital_rotation_dq1b_quiet_window_observer_v1.py`

- Zero dependencies beyond Python3 stdlib; fixed allowlist of the
  existing Unified BS .service and .timer (never shell, sudo or SSH).
- Bounded `--duration-seconds` 0–900 (default 900) and
  `--interval-seconds` 1–60 (default 30).
- Samples load1 (existing 1.5 guard observed, **not overridden**),
  `/proc/pressure/cpu` some avg60, systemd timer
  `LastTriggerUSec` and `NextElapseUSecRealtime`, service
  `ActiveState`, `Result` and `ExecMainStatus`.
- Emits short operator progress to stderr each sample; one JSON object
  with all timestamped observations and summary to stdout.
- Missing systemd access, PSI or load is `INCOMPLETE_OBSERVABILITY`;
  values are never assumed zero. Cycle counts are only **changes
  observed between samples**, not full missed-trigger forensic proof.
- Full 15-minute coverage with >=2 observed timer transitions yields
  `OBSERVATION_COMPLETE_REVIEW_REQUIRED`, **not** `READY`.
  Short/incomplete coverage yields `INSUFFICIENT_EVIDENCE` or
  `INCOMPLETE_OBSERVABILITY`.
- All outcomes set `quiet_window_authorized=false`,
  `producer_execution_authorized=false`,
  `archive_writes=false`, `scheduler_mutation=false`,
  `decision_authority=NONE`, `execution_effect=NONE`.
- Low-load observations **do not** prove continuous idle time between
  samples; observed timer cycles do not prove all scheduler
  obligations met. The existing DQ1B wrapper remains the only
  independently authorized execution gate.

## Tests and actual short run

Initial source test branch `d1c161d0d1cb12ae0cfc9fe176c17251af2f6fd7`:
8 new observer unittest PASS + 7 existing capacity unittest PASS;
Python compile PASS. A 3-second read-only SentinelX test generated
4 real samples, all 4 load1 >1.5, timer metadata accessible,
service inactive with `Result=success`, 0 observed timer
transitions, verdict `INSUFFICIENT_EVIDENCE`. This is **not**
a 15-minute observation and cannot identify a quiet window.

The operator can collect the requested 15-minute evidence from an
owner SSH session without root:

```bash
set -o pipefail
git -C /home/bottrade-spot-sync fetch --quiet origin main &&
git -C /home/bottrade-spot-sync show <EXACT_THIS_PR_MERGE_SHA>:scripts/spot_v4_capital_rotation_dq1b_quiet_window_observer_v1.py | \
  python3 - --duration-seconds 900 --interval-seconds 30
```

Expected: 31 approximately 30-second spaced observations, progress on
stderr, JSON at completion on stdout. The script has an explicit
maximum 900s observation budget, **no scheduler or D1 activity**.
If the SSH session aborts early, the complete JSON is not produced;
do not claim 15-minute PASS.

Kernel PSI documentation:
https://docs.kernel.org/accounting/psi.html (CPU some = a runnable
task waiting while work may proceed; CPU full is undefined systemwide).
Systemd timer metadata is observed, not used to infer a protected
SLO or automatically find a safe production change window.

## Decision and next authorized steps

```text
VERDICT=NEED_FULL_CYCLE_OBSERVATIONS
MAX_LOAD1_CHANGE=NO
RUNTIME_DEPLOY=NO
PRODUCTION_ARCHIVE_WRITE=NO
PRODUCER_EXECUTION=NO
SCHEDULER_CHANGE=NO
READY_PAPER_TELEGRAM_BE_LIVE_MUTATION=NO
DQ1B_SAMPLE_4_D1_RECOVERED=NO
T10_7D_RECOVERED=NO
E4_E5B_CUTOVER=NO
```

A separate session should inspect a full observation against actual
5-minute Unified BS cycles and operational latency. With actual
proof of sufficient headroom, consider an owner-approved four-symbol
bounded D1 run only if all **existing** guards pass at launch and
immediately pre-producer, and verify global receipt isolation,
8-bar continuity and 7D source status. No change to thresholds
or direct launch permitted by this PR.

Rollback: revert this single source/test/docs-only audit PR. No
production runtime or data rollback needed.


## Observer evidence span guard follow-up (2026-10-08)

The original V1 observer checked **requested** 900-second duration but did not prove the 900-second span was observed. Follow-up adds actual UTC timestamp coverage validation (31 expected samples at 30s, 892.5s minimum observed span, bounded gaps and timezone-aware timestamps). Source-only 42/42 targeted tests PASS. An incomplete 3-sample input with claimed 900-second duration can no longer be labeled `OBSERVATION_COMPLETE_REVIEW_REQUIRED`; it returns `INSUFFICIENT_EVIDENCE`. The new `actual_time_coverage` JSON object records reason/elapsed/gap/sample expectation. No production recovery, new network collector, scheduler mutation or 1.5 load threshold change. See `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_QUIET_WINDOW_SPAN_INTEGRITY_20261008.md`.
