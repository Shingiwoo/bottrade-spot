# BOTTRADE-SPOT — P0.12C External Futures Source Candidate Reconciliation

2026-10-11 UTC. Read-only bounded source identity investigation;
NO root scanner repetition, scheduler change, new component,
execution logic or production deployment.

## Prior root evidence retained without alteration

Operator P0.12C final source metadata:
17 root-cron jobs; 22 absolute script literal references;
12 unique safe basenames, all classified
OTHER_HOME_UNINSPECTED / NOT_ACCESSIBLE_OR_MISSING;
7 root-cron jobs contain no recognized script literal.
Exit 4 = evidence-only NO_GO.
FULL_WRITER_GRAPH_CLOSED=false;
CRON_INDIRECTION_RESOLVED=false;
S8_CUTOVER_AUTHORIZED=false.

Actual original root cron paths/commands and source contents were
NOT disclosed. 22 references are not 22 jobs or 22 confirmed writers.
NOT_ACCESSIBLE_OR_MISSING cannot distinguish missing vs inaccessible.

## Independent candidate source-family finding

Exactly those 12 safe script basenames from the root metadata
were matched read-only against:

- Existing Futures non-Git runtime:
  /home/ai-binance-futures-paper-trading-v3.1.4_r3.4.1-paper
- Existing tracked Futures source:
  /home/sentinelx-bot-worktrees/R341-BF-BE-FEED-VALIDATE-9c03e75
  origin Shingiwoo/bottradefuture,
  historical Git SHA cf3bd6115d6e22f44e1955e37c8576b1544c9a81.
- Futures latest remote main SHA observed:
  d1fae6e7c4d0fb79385213bf63c817a9b28f9222.
  Historical reviewed worktree is NOT latest main.

ALL 12 basenames have one corresponding tracked file in this
Futures source tree and exist in the non-Git Futures runtime.
Runtime/Git historical SHA parity = 9/12.
Actual runtime SHA differs for deep_scan_v3.py,
scanner_fast.py and swing_scan.py (3/12).
Differences were NOT adopted or changed.

| File basename | Futures source path | Historical Git vs runtime SHA |
|---|---|---|
| daily_report.py | src/daily_report.py | MATCH |
| day_rollover.py | src/day_rollover.py | MATCH |
| deep_scan_v3.py | src/deep_scan_v3.py | DRIFT |
| fast_scan.py | src/fast_scan.py | MATCH |
| monitor_v3.py | src/monitor_v3.py | MATCH |
| outcome_tracker.py | src/outcome_tracker.py | MATCH |
| position_guard_loop.sh | scripts/position_guard_loop.sh | MATCH |
| run_delayed_job.sh | scripts/run_delayed_job.sh | MATCH |
| run_scheduled_job.sh | scripts/run_scheduled_job.sh | MATCH |
| scanner_fast.py | src/scanner_fast.py | DRIFT |
| swing_scan.py | src/swing_scan.py | DRIFT |
| trade_executor.py | src/trade_executor.py | MATCH |

The Futures first-party setup_r341_paper_cron.sh and
verify_r341_paper_cron.sh reference runner names including
run_delayed_job.sh, run_scheduled_job.sh,
outcome_tracker.py and trade_executor.py.
This strengthens FUTURES SOURCE-FAMILY candidate identification;
it is NOT provenance of root cron's current executable paths.

202/202 selected P0.12B/P0.12C/S7/S8/L3 regression tests PASS; no full repository suite or natural production cycle asserted.

Bounded static inspection of these 12 runtime script sources:
- Direct known Spot namespace/state path literal matches = 0/12.
- Direct Python imports of Spot packages = 0/12.
- Static Futures tracked src/scripts grep for known protected
  Spot source/state path literals = 0 file matches.

These negative checks CANNOT prove absence of indirect dynamic
write paths, environment-selected state, subprocesses,
symlinks or imports from other modules. No credentials,
env files, tokens, account information or protected
trading state were read. Futures runtime was NOT modified.

Machine receipt:
docs/operations/data/SPOT_V4_S8_P012C_EXTERNAL_FUTURES_SOURCE_MATCH_RECEIPT_20261011.json

## Remaining exact gate / decision

SOURCE_FAMILY_CANDIDATE=FUTURES.
ROOT_CRON_ORIGINAL_EXECUTABLE_PATH_PROVENANCE=NOT_ATTESTED.
FUTURES_CANDIDATE_MATCHES=12/12 is NOT a root cron linkage.
SEVEN_NO_SCRIPT_CRON_JOBS=UNRESOLVED.

Next evidence must be authentic scheduler-owner provenance binding
original root cron entries to actual source project and
effective write targets, OR verified retirement of unavailable
entries, including the seven job entries without script literals.
Do not use another lexical parser or generic VPS audit.
Do not automatically whitelist Futures based on script names.
P0.12B 2715-file backup and isolated restore remains PASS
but does not authorize S8 cutover; S7 exact reviewed
lineage on Spot integrated Draft PR #1131 remains PASS.

No active Spot source/running service/writer/root cron state,
Futures source, LIVE orders, Stage carryover or production
deployment changed in this investigation.

FINAL_STATUS=P012C_FUTURES_CANDIDATE_MATCH__ROOT_WRITESET_UNRESOLVED
SELECTED_REGRESSION=202_PASS
FUTURES_SCRIPT_BASENAME_MATCH=12_OF_12
FUTURES_GIT_TRACKED_MATCH=12_OF_12
FUTURES_RUNTIME_GIT_PARITY=9_OF_12
FUTURES_RUNTIME_GIT_DRIFT=3_OF_12
RUNTIME_DIRECT_SPOT_SOURCE_LITERAL=0_OF_12
ROOT_CRON_EXECUTABLE_OWNER_ATTESTED=NO
ROOT_CRON_NO_SCRIPT_JOBS_CLOSED=NO
FULL_WRITER_GRAPH_CLOSED=FALSE
CRON_INDIRECTION_RESOLVED=FALSE
S8_CUTOVER_AUTHORIZED=FALSE
STAGE_CARRYOVER_AUTHORIZED=FALSE
PRODUCTION_DEPLOYMENT=NONE
LIVE_ORDER_CHANGE=NO
NEXT=ORIGINAL_SCHEDULER_OWNER_WRITESET_ATTESTATION

## 2026-10-12 — Operator clarification: BOTTRADEFUTURE intentionally left off

The user/operator explicitly reports that BOTTRADEFUTURE remains
disabled and should be left that way while BOTTRADE-SPOT progresses.
This is an OPERATOR-REPORTED status, NOT independent attestation
that all root cron, processes and dynamic Futures wrappers are
disabled. No Futures service, script, Git, root cron, secret
or state was read/modified to change its operational mode.

The source and runtime boundaries are distinct:
BOTTRADE-SPOT is the Unified BS decision and immutable plan
producer at /home/coin_screener_v4_0_0_rc1_1, with its own
Unified BS and Canonical Signal Dev PAPER systemd timers.
BOTTRADEFUTURE is a separate Futures PAPER runtime at
/home/ai-binance-futures-paper-trading-v3.1.4_r3.4.1-paper
from Shingiwoo/bottradefuture; it is not automatically
the Spot BS-to-BE Bottrade-execute handoff.

For FULLY ISOLATED READ-ONLY acceptance of integrated
14 SMC Pattern + L3 Movement Lifecycle source, do not
repeat Futures scheduler/crontab parser investigations.
Existing independent Git source worktree, source tests,
closed-candle Native HTF observations and replay can be
used without starting Futures or mutating active Spot.
No additional long-running service, writer or scheduler.

This operator clarification is NOT proof that a root cron
Futures writer cannot touch Spot state, does NOT set
FULL_WRITER_GRAPH_CLOSED, CRON_INDIRECTION_RESOLVED or
S8_CUTOVER_AUTHORIZED to true, and does NOT waive S7/S8,
trusted source, rollback or operator release authorization
for a SHARED production Spot producer/writer deployment.
Existing P0.12B 2715-file checkpoint/restore remains PASS.
Integrated Spot smc.py, Native HTF and Unified Opportunity
source modules still have NO runtime SHA parity.

FUTURES_OPERATOR_STATUS=REPORTED_DISABLED
FUTURES_SHUTDOWN_INDEPENDENTLY_ATTESTED=NO
FUTURES_RESTART_BY_AGENT=NO
FUTURES_CODE_STATE_CRON_MUTATION=NO
SPOT_ISOLATED_READONLY_ACCEPTANCE=IN_SCOPE
SPOT_SHARED_SOURCE_CUTOVER_AUTHORIZED=NO
S8_CUTOVER_AUTHORIZED=FALSE
STAGE_CARRYOVER_AUTHORIZED=FALSE
PRODUCTION_DEPLOYMENT=NONE
LIVE_ORDER_CHANGE=NO
NEXT=FOCUS_SPOT_14_PATTERN_L3_NATURAL_READONLY_ACCEPTANCE
