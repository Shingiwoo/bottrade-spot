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

## S8R Supplemental Plan — Causal Coverage and Safe Cutover

Added: 2026-10-08. STATUS: PLAN ONLY; runtime unchanged.
Related merged PR: #942; draft recovery PR: #988.
Timebox: FIVE recovery sessions, maximum 20 minutes each. This is an effort estimate; it does not promise a natural actionable market event within 100 minutes. Each session must checkpoint and stop at its limit.
No additional BS READY rewrite, policy loosening, LIVE enablement or old S8 cutover reuse.

### Evidence and open questions

- PR #942 is merged at 0e964f822a0e43780b243b5b06d51778a0139f5d; source merge is not a deployed exact-SHA runtime.
- PR #988 documented two S8 frozen snapshots: covered 7/10 with missing-counter 0 (CRV/LDO/RLC), then covered 10/13 with explicit missing 3 (ACE/LDO/WIN).
- The active_decision_missing counter only counts SONAR_DECISION_MISSING; it does not count all uncovered cases such as stale or episode-mismatch.
- A previous direct Signal Dev call inherited incorrect environment: FAST mode OFF and import failures. The old script is blocked and must remain blocked.
- These frozen missing symbols do not prove three currently actionable signals. Determine exact event, timestamp, READY generation and strength episode before repair.

### S8R-1: Time-synchronized FAST coverage forensic (<=20m)

Freeze read-only snapshots of Canonical READY feed, activation, consumed signals, FAST Strength episodes, Sonar fresh_registry and latest, pending Sonar allocation, FAST gate and Signal Dev lifecycle, with source timestamps.

For each latest FAST READY row record opportunity_id, generation_id, ready_at, current strength episode_id, episode_started_at, Sonar decision_id/action/evaluated_at, pending reason, gate reason and source ages.

Classify every row into exactly one primary state:
- SAME_EPISODE_ACTIONABLE_DECISION
- SAME_EPISODE_WAIT_DECISION
- NO_CURRENT_STRENGTH_EPISODE
- OLD_READY_NEW_EPISODE_FRESH_PLAN_REQUIRED
- PENDING_OR_ALLOCATION_GAP
- STALE_DECISION_OR_SNAPSHOT
- EXACT_LINEAGE_MISMATCH
- TRUE_MISSING_DECISION

Report separate counts for immutable READY registry, post-activation eligible FAST latest generations, genuinely current episode-eligible FAST, covered, missing, stale and ineligible. Zero unexplained rows required; never shrink the denominator just to claim 100% coverage.

### S8R-2: Sandbox request-to-Generation consumption (<=20m)

Use exact merged #942 source, a temporary isolated copy of frozen causal market snapshots, and explicit service-equivalent environment. No script may write to active PAPER state or invoke Signal Dev stateful run_cycle for acceptance.

Prove:
  FAST strength exact episode
  -> internal Sonar actionable
  -> Sonar Generation request created
  -> Unified Opportunity exact binding
  -> Phase4 consumes request_id
  -> fresh/rearmed generation_id
  -> Phase5 Entry Policy
  -> Phase6 Qualification and #865
  -> Phase7 Target/Exit
  -> READY
  -> pure FAST admission evaluation

Save request_id, opportunity_id, generation_id, strength_episode_id, decision_id, and timestamps at each step. Replaying the same request must create 0 duplicate Generations. Missing/stale/mismatch/WAIT inputs must not mint a request.

If no natural actionable evidence exists, demonstrate the functional path with a labeled closed-candle fixture and retain NATURAL_ACTIONABLE_CONSUMPTION=WAIT_OBSERVATION; do not invent natural success.

### S8R-3: Probe hardening and regression (<=20m)

Improve validator only where evidence proves a defect:
- compare covered to denominator, not just active_decision_missing;
- separate true missing from stale / pending / episode mismatch / old-READY-new-episode;
- stale-source snapshots must be INCONCLUSIVE, not confident current FAIL/PASS without provenance;
- zero eligible denominator must be INCONCLUSIVE, never PASS;
- CLI exit status must not allow INCONCLUSIVE to be mistaken for deployment approval;
- PASS_COVERAGE_ONLY is never deployment permission.

Regression fixtures: exact current actionable, WAIT_RECLAIM, stale input, future timestamp, missing request, duplicate request, new-episode old READY, identity mismatch, allocation deferred. Preserve #865, #916, original #942 S2-S7 and PAPER/Telegram source authority. No threshold loosening.

### S8R-4: New exact-SHA controlled-cutover preflight (<=20m)

Build a NEW reviewed script; do not unblock the old S8 root cutover.
- backup ten controlled runtime component blobs and relevant state;
- verify executable environment from systemd unit/EnvironmentFile, not shell defaults;
- assert PYTHONPATH imports, PAPER_ENFORCE, PAPER_TRADING=true, LIVE_TRADING=false, BLOCK_LIVE_ORDER=true;
- never run a mutating Signal Dev against active PAPER for validation;
- verify services/timers, source hashes, schema contract, scheduler order, rollback;
- require approved root/operator cutover action only after all preflight gates pass.

Block cutover on source mismatch, uncertain LIVE safety, unproven request consumption, unexplained coverage defect, duplicate, lookahead or regression failure.

### S8R-5: Controlled PAPER activation and natural acceptance (<=20m checkpoint)

After reviewed merge/deploy: verify exact component source parity, service runtime env, two natural timer cycles, request->Generation consumption, READY->Sonar decision->FAST gate->PAPER, and valid non-actionable WAIT suppression.

Recheck event ledger contamination, duplicate Generation/PAPER=0, retroactive admission=0, lifecycle errors=0, Telegram hash/admission parity, safety env and Git deployment receipt.

If no genuinely actionable natural event happens in the observation window, record WAIT_NATURAL_ACTIONABLE_EVIDENCE and schedule another observation checkpoint. Do NOT report natural acceptance PASS from a synthetic fixture or empty denominator.

### Final required evidence

  MERGED_PR942_SOURCE_PARITY = PASS
  PR988_VALIDATOR_MERGED = PASS
  EXACT_ELIGIBLE_DECISION_COVERAGE = 100% ATTRIBUTABLE
  UNEXPLAINED_DECISION_MISSING = 0
  PENDING_STALE_MISMATCH_CLASSIFICATION = PASS
  SONAR_REQUEST_TO_GENERATION_CONSUMED = PASS
  OLD_READY_NEW_EPISODE_REBOUND = 0
  FUTURE_LEAK = 0
  DUPLICATE_GENERATION = 0
  DUPLICATE_PAPER = 0
  INVALID_PAPER_CONTROLLED_EVENTS = 0
  PAPER_ENFORCE = TRUE
  PAPER_TRADING = TRUE
  LIVE_TRADING = FALSE
  BLOCK_LIVE_ORDER = TRUE
  HASH_PARITY_AND_RECEIPT = PASS
  NATURAL_PAPER_ACCEPTANCE = PASS or WAIT_NATURAL_EVENT (not PASS)

This is a deterministic conversion/observability recovery, not an authorization to promote WAIT, bypass Sonar, or fabricate READY/PAPER.
