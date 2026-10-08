# BOTTRADE Spot V4 — DQ1B Capacity Evidence Audit V1

Date: 2026-10-08 (WIB). One bounded research-only PR. This is **not**
a D1 producer change, an adjustment to load guard 1.5, or a deployment.

## Current gate and decision scope

Canonical bounded D1 wrapper:
`scripts/spot_v4_capital_rotation_dq1b_bounded_resume_v1.py` retains
`MAX_LOAD1=1.5`, available memory >=3 GiB, data free >=120 GiB, max
10 explicit symbols, four-day maximum gap, one D1 worker, exact source SHA,
and operator acknowledgment. PRs #993/#995/#996/#999/#1003 are already merged;
do not repeat or redeploy them as part of this audit.

Owner last blocked preview (2026-10-08 06:01:06 UTC): 4/4
BTC/ETH/ONE/LSK archive eligible; load1=2.3994 versus 1.5;
`FINAL_STATUS=WAIT_RESOURCE`, `ARCHIVE_WRITES=NO`.
The operator's SSH connection then closed; that fact alone is not evidence
the VPS went down.

## Host measurements (SentinelX, read only)

| UTC snapshot | Load1 | CPU PSI some avg60 | CPU idle interval | Other |
| --- | ---: | ---: | ---: | --- |
| 06:04:21 | 1.05 | 28.36% | 75–80% via vmstat | 6 logical CPU; low I/O/memory PSI |
| 06:04:50–53 | 0.96 | 30.13–30.32% | 60–79% across three short vmstat samples | unified BS unit inactive at that instant, Fresh Rotation Web active |
| Later isolated probe | 2.039 | 21.82% | 42.66% during one-second CPU-counter interval | CPU busy 56.66%, low I/O/memory PSI |

The load and idle samples are **point observations**, not the same
time windows; do not infer a CPU utilization percentage by dividing a
load-average by six. A high system CPU PSI `some` means some runnable
tasks waited for CPU, even while others made progress; it does **not**
mean all six CPU cores were saturated for that percentage of time.
System CPU `full` cannot be used as a saturation metric.

The Fresh Rotation Web cgroup had `cpu.max=max 100000` and
`nr_throttled=0` in this snapshot. The Unified BS cgroup was inactive
at the earlier command, yet a later probe saw its cgroup with
`nr_throttled=0`. These are point readings of cgroup-specific
cumulative counters, not proof that ancestor throttling or other
queues never occur, and not proof of end-to-end scheduler health.
The root cgroup `cpu.max` was unavailable to the non-root probe;
unknown is **not** equivalent to unlimited.

Relevant Linux kernel documentation:
- Pressure Stall Information: https://docs.kernel.org/accounting/psi.html
- Cgroup v2 CPU interface: https://www.kernel.org/doc/html/latest/admin-guide/cgroup-v2.html

## Added repeatable evidence probe (not an executor)

`scripts/spot_v4_capital_rotation_dq1b_capacity_audit_v1.py`
reads `/proc/loadavg` through os.getloadavg(), allowed logical CPUs,
1-second `/proc/stat` CPU delta, `/proc/pressure/{cpu,io,memory}`,
`/proc/meminfo`, existing archive filesystem free space, and fixed
systemd service cgroup PSI/quota/cumulative throttling.
It requires no root, network or package installs, and does not write
files, change scheduler/CPU quota, alter trading signals or authorize
producer execution. Missing PSI/quota is null/UNAVAILABLE, **never 0**.
`load1_per_allowed_cpu` is descriptive only; it does **not** change
the 1.5 absolute load gate.

Operator read-only command from **merged source SHA**:
```bash
git -C /home/bottrade-spot-sync fetch --quiet origin main
git -C /home/bottrade-spot-sync show <MERGE_SHA>:scripts/spot_v4_capital_rotation_dq1b_capacity_audit_v1.py | python3 -
```
No sudo is needed for ordinary host metrics. The script reads data
filesystem metadata only; if SentinelX policy blocks archive access,
the archive freshness audit still requires separate operator evidence.

## Scope, tests and decision

Tested source SHA before docs: `2aede5db2e9b0b303652d7aa56437031010dcbe2`.
7/7 new unit tests PASS plus 16/16 existing DQ1B wrapper tests,
Python compile PASS; isolated `/tmp` Git clone on SentinelX.
Actual read-only probe returned a valid JSON snapshot.
Full repository regression: **NOT RUN**.

```text
CHANGE_ID=CAPITAL_ROTATION_V2_DQ1B_CAPACITY_AUDIT_V1
CHANGE_TYPE=RESEARCH_READ_ONLY_EVIDENCE
MAX_LOAD1_CHANGE=NO
RESOURCE_GUARD_AUTHORITY_CHANGE=NO
PRODUCTION_ARCHIVE_WRITE=NO
PRODUCER_RUN=NO
RUNTIME_DEPLOY=NO
CRON_SCHEDULER_SERVICE_MUTATION=NO
READY_PAPER_TELEGRAM_BE_LIVE_CHANGE=NO
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
```

**Verdict:** INSUFFICIENT_EVIDENCE_TO_RELAX_LOAD_GUARD.
System load is bursty; CPU PSI shows periodic contention despite
headroom in several idle samples. Do not equate 6 vCPU with permission
to set load threshold >=6. Before a later separate guard-calibration
PR, gather a longer observation window covering full Unified BS
cycles, service-level latency/missed timers, CPU PSI and scheduler
impact. Keep the current fail-closed 1.5 gate until independently
reviewed. D1 batch recovery is not executed or proven by this PR.

Next distinct session: compare owner-collected host-pressure evidence
against actual Unified BS cycle timing and protected workload SLOs;
decide whether scheduling a bounded recovery during a documented
quiet window is sufficient. Never auto-start producer based on this
probe. Then separately perform owner-authorized D1 repair and
re-measure T10 7D coverage before E4/E5B cutover.


## Bounded Unified BS cycle observer follow-up (2026-10-08)

Follow-up source-only work adds `scripts/spot_v4_capital_rotation_dq1b_quiet_window_observer_v1.py` to obtain up to 15 minutes of **read-only** load, CPU PSI and protected Unified BS service/timer cycle evidence. In a 3-second live functional check, four load samples were all above 1.5 and timer metadata accessible; this is **not** proof of a quiet window or justification to alter the existing resource gate. See `docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_DQ1B_QUIET_WINDOW_EVIDENCE_20261008.md`. No producer run, archive write, scheduler changes or runtime cutover.
