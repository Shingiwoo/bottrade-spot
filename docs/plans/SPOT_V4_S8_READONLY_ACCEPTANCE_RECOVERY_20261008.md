# S8 — Isolated Read-Only Acceptance Recovery (2026-10-08)

Status: **BLOCKED_PENDING_SAFE_ACCEPTANCE**  
Project: `Shingiwoo/bottrade-spot`  
Related merged PR: #942  
Reviewed merge SHA: `0e964f822a0e43780b243b5b06d51778a0139f5d`

## Authority and deployment status

- BS remains the source of canonical READY and complete plan.
- Signal Dev owns PAPER admission, not Sonar.
- BE and LIVE exchange order controls are unchanged.
- The runtime is rolled back; source parity against the last cutover backup is **10/10**.
- Unified BS and Signal Dev timers remain active. Do **not** resume the S8 cutover script.
- The old cutover script at `/mnt/spot/ext/tmp/spot_v4_sonar_bridge_s8_cutover_0e964f82.sh` is blocked early with `S8_CUTOVER_BLOCKED` (root invocation exits 88).
- The runtime's global `SOURCE_GIT_SHA` was not rewritten. Do not misinterpret the component exact-SHA parity from a transient overlay as a completed deployment.

## Fourth cutover failure / root cause

The controlled Signal Dev call bypassed the systemd service environment:

~~~text
SPOT_V4_FAST_STRENGTH_FIRST_MODE defaulted to OFF
A_GATE_ADMITTED=1644
A_GATE_SUPPRESSED=0
FAST_STRENGTH_MINUTE_SIDECAR=FAIL_OPEN
SONAR_GENERATION_REQUEST_SIDECAR=FAIL_OPEN
ModuleNotFoundError: No module named 'screener_v33'
~~~

The direct runner lacked `PYTHONPATH=/home/coin_screener_v4_0_0_rc1_1/app`
and the production `PAPER_ENFORCE` environment from the unit.

The missing request-bridge `latest.json` was a consequence. Its absence in
the controlled run **does not prove** the merged PR #942 source is defective.

A safe isolated sidecar dry-run from exact Git source succeeded:

~~~text
Fast Strength pure/script dry-run          = PASS
Sonar Generation Request dry-run          = PASS
request latest.json in TEMP sandbox       = CREATED
config mode                               = PAPER_ENFORCE
require_sonar_actionable                  = true
decision_max_age_seconds                  = 120
fail_closed_on_decision_missing           = true
~~~

No request or PAPER artifact was written to the active runtime by that dry-run.

## Event ledger remediation

The erroneous controlled run created PAPER-local events with `FAST mode OFF`,
even though Telegram delivery was disabled. These were not valid PAPER
performance evidence.

Exactly four invalid timestamps from the cutover were quarantined and removed
from the active event ledgers under the Signal Dev runner lock:

| Ledger | Invalid rows removed |
|---|---:|
| admission.jsonl | 695 |
| execution_geometry_gate.jsonl | 2243 |
| fast_strength_first.jsonl | 6143 |
| lifecycle.jsonl | 78 |
| fast_admission_forward_quality.jsonl | 4 |
| **Total** | **9163** |

Original full ledgers and removed-row copies are preserved under:

`/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_SONAR_CANONICAL_GENERATION_BRIDGE_V1-0e964f82-20261008T013337Z/invalid-controlled-run-events/`

Manifest: `cleanup-manifest.json`.

Verification: residual rows at the four invalid timestamps **0**; remaining
JSONL rows parse; Telegram message hash preserved.

Later 01:54Z+ FAST gate events were **not removed**. Separate evidence confirmed
they have `mode=PAPER_ENFORCE` and `gate_admitted=false`, consistent with
normal scheduler execution.

## New read-only probe

Files in the recovery branch:

- `scripts/spot_v4_s8_readonly_fast_admission_probe_v1.py`
- `tests/test_spot_v4_s8_readonly_fast_admission_probe_v1.py`

The CLI imports only canonical *pure* evaluators. It reads current READY,
activation, already-admitted identities, Fast Strength, and Sonar snapshots.
It never calls `run_cycle`, any sidecar runner, `requests`, Telegram, or
order placement, and never opens production state for writing.

The gate is constructed explicitly:

~~~text
mode=PAPER_ENFORCE
require_sonar_actionable=true
decision_max_age_seconds=120
fail_closed_on_decision_missing=true
~~~

It labels its result carefully:

- `FAIL_CONTRACT`: invalid READY authority/contract
- `FAIL_ACTIVE_DECISION_COVERAGE`: active missing > 0 **or** covered != denominator
- `INCONCLUSIVE_STALE_INPUT`: Sonar/Strength snapshot outside freshness
- `INCONCLUSIVE_NO_ACTIVE_FAST_READY`: no active evaluable denominator
- `PASS_COVERAGE_ONLY`: valid fresh read-only coverage, **not deploy acceptance**

It always reports `deployment_acceptance=NOT_EVALUATED`.

### Validation

~~~text
unit tests                          = 3/3 PASS
Python compile                      = PASS
probe execution                     = PASS (valid fail-closed result)
Telegram messages hash parity       = PASS
admission ledger hash parity        = PASS
~~~

The first real read-only snapshot revealed:

~~~text
denominator=10, covered=7, active_decision_missing=0
uncovered=CRVUSDT,LDOUSDT,RLCUSDT
verdict=FAIL_ACTIVE_DECISION_COVERAGE
~~~

This exposes a gap missed by the previous `missing == 0` check: the
`active_decision_missing` metric counts only `SONAR_DECISION_MISSING` reasons,
whereas uncovered candidates may also have stale or identity-pending decisions.

The next snapshot confirmed an actual unresolved dynamic deficit:

~~~text
denominator=13, covered=10, active_decision_missing=3
uncovered=ACEUSDT,LDOUSDT,WINUSDT
reason=SONAR_DECISION_MISSING
verdict=FAIL_ACTIVE_DECISION_COVERAGE
~~~

This is not a claim that #942 is defective: the real-time Sonar pending-decision
allocation is bounded, so positive natural admission/consumption remains
unproven. Do not claim full acceptance from a zero denominator or zero missing
counter.

## What remains

1. Design sandboxed, no-PAPER-writer natural convergence validation, including
   Sonar pending-queue routing; never call the stateful Signal Dev runner against
   the active PAPER state solely for cutover validation.
2. Separate `source_hash_parity`, `S8 coverage`, and
   `natural actionable request consumed` as independent gates.
3. Test the sandbox against frozen real snapshots and negative fixtures:
   absent request, stale Sonar, mismatch episode, duplicate IDs, and blocked WAIT.
4. Only then create a **new** exact-SHA cutover artifact with explicit
   environment and rollback coverage; keep the previous cutover script blocked.
5. Require an operator root command for service quiesce and deploy, followed
   by runtime receipt and Git documentation of actual (not inferred) acceptance.

## Session outcome

~~~text
FINAL_STATUS=S8_SAFE_BLOCK_READONLY_PROBE_PREPARED
RUNTIME_DEPLOYED=NO
ROOT_ACTION=NONE
LIVE_ORDER_CHANGE=NO
TELEGRAM_MUTATION_BY_PROBE=NO
PAPER_ADMISSION_MUTATION_BY_PROBE=NO
~~~

## Pull-request governance checkpoint

The change is submitted as draft PR #988. Its change manifest explicitly
records `CANONICAL_BEHAVIOR_CHANGE=NO`, the read-only research scope,
unchanged execution ownership, and `DEPLOY_SHA=PENDING_NOT_DEPLOYED`.
The PR must remain draft until no-writer natural convergence and the required
regression/forward evidence can be reviewed; do not equate a green CI check
with approval to run the legacy S8 cutover.
