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

---

## S8R-1 Checkpoint — 2026-10-08 03:13–03:16 UTC

**Mode:** READ_ONLY FORENSIC / NO runtime mutation. **Operator timebox:** <=20m.
**Source:** SentinelX `vmi3305168`; Git main observed `33217d71418d5c8d132482d3b6778091894868da` (other-sector #989); PR #988 remains a separate review branch. Runtime global `SOURCE_GIT_SHA=851e6ed825f59e2dd470e81956a220a84fe9269d`, NOT exact component parity with PR #942. Git preparation checkout `19428752c9bc23ba4de57a9330b7a57b1c46fa4e` clean, NOT the frozen runtime. No deploy.

### Immutable historic vs dynamic current denominator

- Canonical READY feed: 2,485 immutable historical signal rows; ~47.9 MB, last recorded mtime `03:05:56Z`. Signal Dev activation `2026-09-22T18:53:19Z`.
- Natural Signal Dev lifecycle @ `03:13:54Z`: 1,646 post-activation FAST candidate rows / 279 unique symbols; **active latest-generation denominator 7, covered 3, missing 4**. Missing rows: BAT, LPT, MOVR, 牛来, each `SONAR_DECISION_MISSING`; *not* proof of actionable candidates.
- Subsequent natural cycle @ `03:14:47Z`: denominator **6**, covered **6**, missing **0**, all six `TEMPORARY_WAIT`, `gate_admitted=0`, `mode=PAPER_ENFORCE`. Current six: ACE, CVX, BAT, 牛来, WIN, MOVR. `fast_ready_pending_decision.json`: pending=0, bounded allocation contract max_symbols_per_cycle=6 / strength_hot_slots=3 / pending_slots=2 / fairness_slots=1.
- This is **inter-cycle convergence**, NOT proof of synchronous atomic coverage, natural actionable conversion or deploy acceptance. The Sonar latest/fresh_registry and Strength update on different scheduler timestamps (sample `03:14:47Z` vs `03:14:59Z`); a join from different clock cuts MUST carry the timestamps and be INCONCLUSIVE for ambiguous episode membership.
- Sonar cycle @ `03:14:08Z` contained `WAIT_RECLAIM=4`, `WAIT_RETEST=2`, zero actionable. No valid Sonar entry action or request consumption observed. `spot_v4_sonar_generation_request_v1/latest.json` absent in rolled-back runtime.

### Cause attribution for the four missing rows at 03:13:54Z

| FAST row | Follow-up evidence | Attribution |
|---|---|---|
| BATUSDT | Sonar exact `FSI-5fd2...` arrived @ 03:14:08Z, `WAIT_RETEST` | **PENDING_OR_ALLOCATION_GAP** at prior cycle; later valid WAIT |
| MOVRUSDT | Sonar exact `FSI-95ac...` arrived @ 03:14:08Z, `WAIT_RECLAIM` | **PENDING_OR_ALLOCATION_GAP** at prior cycle; later valid WAIT |
| 牛来USDT | Sonar exact `FSI-aa3f...` arrived @ 03:14:08Z, `WAIT_RECLAIM` | **PENDING_OR_ALLOCATION_GAP** at prior cycle; later valid WAIT |
| LPTUSDT | Prior Sonar `FSI-971ae...` `WAIT_RETEST` @ 03:11:08Z; strength by 03:14:59Z advanced to **new** `FSI-a3b898...`, different episode | **EXACT_LINEAGE_MISMATCH / EPISODE_TURNOVER**, no retroactive join |

**Historical missing triad:** ACE has current Sonar `WAIT_RETEST` (re-evaluated at 03:15:12Z); WIN `WAIT_PULLBACK` (03:13:11Z); LDO Strength state `active=false` at 03:15:40Z, and historical Sonar `FSI-b5c928...` differs from current state episode `FSI-b46635...`. No one of these authorizes PAPER entry.

### Critical invariant from six covered rows

Each of the six READY `ready_decision_at` timestamps is **earlier** than its current Fast Strength episode started 2026-10-08: ACE (Oct 1), CVX (Oct 4), BAT (Oct 5), 牛来 (Oct 5), WIN (Oct 6), MOVR (Oct 7). The lifecycle correctly contains `FAST_READY_PRECEDES_CURRENT_STRENGTH_EPISODE_REQUIRE_FRESH_PLAN` for each. Thus **decision_covered=TRUE does not mean fresh plan eligible**, and all six must remain suppressed until a **new exact-lineage Generation + qualification**. Three earlier `WAIT` rows also had valid technical reasons, including resistance, weak immediate flow and TP1 already passed. No admission threshold was loosened.

Fresh-registry decisions can also persist longer than the **120s** decision_age contract (sampled ACE ~231s, CVX ~829s at 03:14:59Z); `evaluated_at` of registry does not refresh `decision_at` without a new decision. These are distinct from missing rows.

### S8R-1 receipt and limitation

```text
SESSION_ID=S8R-1
SESSION_START_UTC=2026-10-08T03:13:40Z
LAST_SAMPLED_UTC=2026-10-08T03:16:27Z
MODE=READ_ONLY
RUNTIME_SOURCE_SHA_OBSERVED=851e6ed825f59e2dd470e81956a220a84fe9269d
GIT_MAIN_OBSERVED=33217d71418d5c8d132482d3b6778091894868da
FAST_CYCLE_A=3/7; UNCOVERED=BAT,LPT,MOVR,牛来
FAST_CYCLE_B=6/6; GATE_ADMITTED=0
UNEXPLAINED_OBSERVED_CYCLE_A_MISSING=0 (subsequent lineage classified)
NATURAL_ACTIONABLE_CONSUMPTION=NOT_PROVEN
PR942_RUNTIME_PARITY=NOT_PROVEN
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
ROOT_ACTION=NO
TESTS_EXECUTED=NONE_READ_ONLY
STATUS=PASS_OBSERVED_S8R1_FORENSIC; S8_CUTOVER_STILL_BLOCKED
NEXT_SESSION=S8R-2_ISOLATED_SANDBOX
```

Observed natural timers `spot-v4-unified-bs-v1.timer` and `spot-v4-canonical-signal-dev-paper-v1.timer` remain active; the obsolete cutover file still contains `S8_CUTOVER_BLOCKED`. The actual systemd service environment includes `EnvironmentFiles`; no root-owned secret env file was read or altered. **PAPER_TRADING/LIVE_TRADING/BLOCK_LIVE_ORDER** exact effective env must be verified at S8R-4; current Signal Dev evidence confirms `PAPER_ENFORCE` but does not replace future deploy safety checks.

**Next safe step:** S8R-2 only; isolate exact source + frozen genuine snapshots into a **temp sandbox** and verify request creation/Phase4 consumption with negative fixtures. Do not call the active Signal Dev `run_cycle`. If no natural actionable event, report `WAIT_NATURAL_ACTIONABLE_EVIDENCE`. Maintain PR #988 DRAFT; no merge/deploy now.


### S8R-2 checkpoint (2026-10-08 03:29 UTC)

**Scope:** One isolated S8R-2 session, Git-first and read-only production. Exact source Git merge #942 `0e964f822a0e43780b243b5b06d51778a0139f5d` was archived into disposable `/tmp/spot_s8r2_*`, never overlaid onto live runtime. Natural timers remained enabled. Old cutover `S8_CUTOVER_BLOCKED` retained.

**Tests:** Default Python lacks `pytest` and `pandas`; no dependencies installed. Direct execution of the unchanged archived S2 and S6 test functions under isolated Python package namespace gave **20 PASS, 0 FAIL**. This is explicitly **not** a full pytest run. Synthetic closed-fixture S6 chain generated a deterministic Sonar request, Phase4 `GENERATION_REQUEST_CONSUMED`, fresh Generation `UG-71a1995893b62bb7e2f4`, P5 `ENTRYABLE_RESEARCH_CANDIDATE`, P6 `QUALIFIED_RESEARCH_CANDIDATE`, P7 Target/Exit, one in-memory `CANONICAL_READY`, and pure FAST gate `PAPER_ELIGIBLE`. **No active PAPER writer, no actual order, no Telegram, no LIVE**. Positive evidence is **SYNTHETIC ONLY**.

**Frozen real snapshot:** Read-only local copies analyzed with the same exact-source pure Sonar request evaluator. Sonar evaluated 03:32:09Z (SHA256 prefix `1d27672b02ba44ca5ff941`, 6 rows); Strength 03:32:00Z (`5b126e275c1830a970cf88`, 8 rows); Unified Opportunity 03:30:32Z (`3eef57d1cd2153a5d9b1ca`, 72 rows). Result `generation_requests_ready=0`, all six real Sonar rows `WAIT_NOT_ACTIONABLE` (AUDIO, CHIP, CVX, GMX, LISTA, SC). Timestamps are not atomic; use only as labeled read-only negative cohort. No real actionable consumption proven.

```text
SESSION_ID=S8R-2
SESSION_START_UTC=2026-10-08T03:29:12Z
LAST_EVIDENCE_UTC=2026-10-08T03:32:12Z
SOURCE_SHA=0e964f822a0e43780b243b5b06d51778a0139f5d
TESTS_DIRECT_S2_S6=20_PASS_0_FAIL
STANDARD_PYTEST=UNAVAILABLE_NO_DEP_INSTALL
SYNTHETIC_REQUEST_TO_GENERATION_TO_READY_TO_PURE_PAPER_GATE=PASS
REAL_FROZEN_REQUEST_READY=0_OF_6
NATURAL_ACTIONABLE_CONSUMPTION=NOT_PROVEN
RUNTIME_DEPLOY=NO
PAPER_TELEGRAM_BE_LIVE_MUTATION_BY_TEST=NO
ROOT_ACTION=NO
FINAL_STATUS=PASS_ISOLATED_SYNTHETIC_CHAIN_WAIT_NATURAL_EVENT
NEXT_SESSION=S8R-3_VALIDATOR_HARDENING_AND_REGRESSION
```

PR #988 stays DRAFT, runtime rollback unchanged; merged code is not runtime acceptance. No technical WAIT/anti-chase/room gate changes. **S8R-3 next**, still no controlled cutover until natural exact-lineage actionable and forward acceptance proven.


### S8R-3 checkpoint (2026-10-08 03:37 UTC)

**Mode:** read-only production inspection + isolated temporary sandbox tests. Started `2026-10-08T03:37:28Z`; no root, no deploy, no live PAPER writer. Git main last observed `fbc7ad568c065b2fa869fa0f43c063835661fcd3`; runtime `SOURCE_GIT_SHA=851e6ed825f59e2dd470e81956a220a84fe9269d` unchanged. Both natural timers active. Prior cutover script remains `S8_CUTOVER_BLOCKED`.

**Verified defects (pre-fix read-only validator only):**

1. Probe formerly tested `missing > 0` or `covered != denominator` **before** evaluating Sonar/Strength source age. Stale/future mixed snapshots could produce a confident current-coverage FAIL when the only defensible result is `INCONCLUSIVE_STALE_INPUT`.
2. CLI formerly returned exit `0` for `INCONCLUSIVE_STALE_INPUT` and `INCONCLUSIVE_NO_ACTIVE_FAST_READY`, exposing automation to false success.
3. Uncovered rows had raw reason codes but no separate primary attribution, making true missing decisions indistinguishable from stale/pending/mismatch/old-READY/new-episode. The previous probe already handled `covered != denominator` and zero denominator in non-stale cases; these protections were preserved, not reimplemented as new behavior.

**Narrow code change, PR #988 only:** `scripts/spot_v4_s8_readonly_fast_admission_probe_v1.py` now returns source-stale/future `INCONCLUSIVE` before interpreting dynamic denominator, disallows zero-denominator PASS, rejects impossible negative/excess coverage counts, and adds `uncovered_cause_counts` and per-row `primary_cause` using explicit reason-code taxonomy: `TRUE_MISSING_DECISION`, `STALE_DECISION_OR_SNAPSHOT`, `EXACT_LINEAGE_MISMATCH`, `OLD_READY_NEW_EPISODE_FRESH_PLAN_REQUIRED`, `PENDING_OR_ALLOCATION_GAP`, `UNCLASSIFIED_UNCOVERED`. Unknown causes stay unclassified; no WAIT is promoted. Added `natural_request_consumption=NOT_EVALUATED` and `production_acceptance=BLOCKED_NOT_EVALUATED` to prevent coverage-only success being read as deploy approval.

**CLI exit contract:** `PASS_COVERAGE_ONLY → 0` (**read-only coverage success only, NOT deployment acceptance**), `INCONCLUSIVE_* → 3`, `FAIL_* → 2`. No new runner, sidecar writer, Telegram, exchange, or BE action.

**Validation:** On SentinelX host, fetched exact GitHub blobs of modified probe/tests into an isolated `/tmp` fixture using default Python, after default runtime had no `pytest`/ `pandas`. Compiled both modules; directly executed 3 original and 7 newly added test functions with isolated mock `tmp_path`/`monkeypatch`: **10 PASS / 0 FAIL**. Tests cover no-writer invariant, 0 missing with uncovered gap, stale/future source precedence, empty denominator, inconsistent counts, uncovered cause taxonomy, output authority markers and CLI exit codes. Separately `git archive` exact merged #942 source and direct-executed unchanged S2/S6 no-fixture functions: **20 PASS / 0 FAIL**. These are direct function suites, **not full pytest nor all S2–S7 regression**. No dependencies installed and no runtime Python packages altered.

**Remaining limitations:** A Sonar natural actionable event was NOT demonstrated in this session; frozen latest real evidence from S8R-2 remains 0/6 actionable. A direct test-function success cannot establish independent coverage of #865/#916 or all live environment/sidecar imports. Runtime exact-component SHA parity and service environment need independent preflight. Do not repeat the obsolete S8 cutover.

```text
SESSION_ID=S8R-3
SESSION_START_UTC=2026-10-08T03:37:28Z
MODE=GIT_BRANCH_VALIDATOR_HARDENING_ISOLATED_TEST
PROBE_REGRESSION=10_PASS_0_FAIL
CORE_942_S2_S6_REGRESSION=20_PASS_0_FAIL
STANDARD_PYTEST_AND_FULL_S2_S7=NOT_EXECUTED
PYTHON_COMPILE=PASS
LIVE_RUNTIME_MUTATION=NO
PAPER_TELEGRAM_BE_LIVE_MUTATION=NO
ROOT_ACTION=NO
DEPLOY=NO
NATURAL_ACTIONABLE_CONSUMPTION=NOT_PROVEN
CUTOVER_BLOCKED=YES
RESULT=PASS_S8R3_READONLY_VALIDATOR_HARDENING
NEXT_SESSION=S8R-4_SAFE_CUTOVER_PREFLIGHT_ONLY
```

**Gate to next session:** S8R-4 cannot authorize production cutover without actual merge/review, full relevant regression, source/env parity, and natural actionable request→Generation evidence. If these remain unavailable, S8R-4 should end as `BLOCKED_NO_DEPLOY` with a safe documented artifact, not execute a root cutover.


### S8R-4 verified checkpoint — 2026-10-08T03:49Z

**Outcome: `PASS_READONLY_PREFLIGHT_IMPLEMENTED__BLOCKED_NO_DEPLOY`.** One session, limited to Git branch and ephemeral SentinelX forensic probes. No service stop/restart, module overlay, backup rewrite, Signal Dev `run_cycle`, PAPER mutation, Telegram, BE or LIVE order activity. This checkpoint is **not** cutover acceptance or a rollback exercise.

#### Verified read-only host evidence (UTC 03:49–03:52)

- Control plane `vmi3305168` via SentinelX (non-root `uid=994`). Preparation checkout `19428752c9bc23ba4de57a9330b7a57b1c46fa4e` clean; exact merged #942 source Git object exists. Active runtime `SOURCE_GIT_SHA=851e6ed825f59e2dd470e81956a220a84fe9269d`; must not call it a deployed #942 SHA.
- Ten S8 controlled overlay component paths were recovered from the still-blocked historical cutover script. **Runtime exact blob parity: 0/10 match** against #942; **8 different, 2 missing or inaccessible**. These are not the same cohort as S8R-4 initial eight exploratory Python-module checks, which had 1/8 match (fast admission lifecycle was not among the controlled ten). This mismatch is expected on the intentionally rolled-back runtime but fails the deployment acceptance gate.
- Both Unified BS and Signal Dev systemd services are `loaded`, `static`, last `Result=success`, scheduled through **active enabled timers** (Unified BS about every 5 min; Signal Dev every minute at second :45). `inactive` between oneshot timer runs is not a service failure. Both WorkingDirectory paths point to active `/home/coin_screener_v4_0_0_rc1_1/app`; service user `root`.
- Unit EnvironmentFiles: Unified BS `/etc/bottrade-spot/spot-v4-unified-bs.env` **ACCESS_DENIED** for SentinelX account (do not mislabel as missing); Signal Dev `app/.env` readable, plus `/etc/spot-v4-major-mover-telegram-v1.env` root-owned unreadable. The readable app environment confirms `SPOT_V4_FAST_STRENGTH_FIRST_MODE=PAPER_ENFORCE`, fail-closed and Sonar-actionable flags `true`, age `120`, `PYTHONPATH` equal app root. **PAPER_TRADING=true / LIVE_TRADING=false / BLOCK_LIVE_ORDER=true are UNVERIFIED**, not presumed from absence or previous reports. Never log secrets or infer effective environment from one file.
- Obsolete cutover script still starts with `S8_CUTOVER_BLOCKED` guard. Existing backup/staging mount free space about **199.5 GiB**, but **no fresh backup, restore simulation, or quiesce** was performed; free space is not backup validity.
- Runtime `research/spot_v4_sonar_generation_request_v1/latest.json` **not present** on the rolled-back runtime; cannot establish a natural request from absence. Natural actionable request consumed → fresh Generation → PAPER remains **NOT PROVEN**; do not fabricate it.
- Binance official Spot REST API documentation reviewed for API/security boundary (https://developers.binance.com/en/docs/products/spot/rest-api); S8R-4 adds **no exchange HTTP/API calls or order permissions**.

#### New safely reviewable Git artifacts in DRAFT PR #988

- `scripts/spot_v4_s8_exact_sha_preflight_readonly_v1.py` — **new read-only NO-DEPLOY preflight**, not the old S8 cutover. It validates the ten exact SHA blobs, systemd metadata, named effective PAPER/LIVE env **without emitting secret values**, old-cutover guard, backup free space and bridge input presence, while keeping merge/review, regression, natural event and operator/root approval as independent blockers. Its CLI **always returns exit 4** / `BLOCKED_NO_DEPLOY`; never stop/start services, place orders, mutate files, or interpret a successful check as deploy authorization. Source labels `MATCH`, `MISMATCH_OR_UNVERIFIABLE`, `RUNTIME_NOT_PRESENT_OR_INACCESSIBLE` without asserting which missing/inaccessible cause applies.
- `tests/test_spot_v4_s8_exact_sha_preflight_readonly_v1.py` — nine standard-library isolated tests for ten-member manifest, source mismatch, root env unreadable, unsafe LIVE flags, secret redaction, in-memory simulated all-good still blocked, nonzero CLI exit and no stateful entrypoint.
- SentinelX isolated test: **9/9 PASS, 0 FAIL**, compiled from exact GitHub PR #988 contents into `/tmp`, then **ran preflight inspect read-only** against real host. Output `BLOCKED_NO_DEPLOY`, source parity 0/10, secret env unresolved, bridge absent, safety and acceptance `NOT_AUTHORIZED`. Full pytest / complete #942 S2–S7 / #865 / #916 regression **not performed** in this session. All temp test files deleted after execution.

```text
SESSION_ID=S8R-4
SESSION_START_UTC=2026-10-08T03:49:31Z
MODE=READONLY_PREFLIGHT_GIT_BRANCH_AND_SENTINELX_SANDBOX
MERGED_942_SHA=0e964f822a0e43780b243b5b06d51778a0139f5d
RUNTIME_GLOBAL_SHA=851e6ed825f59e2dd470e81956a220a84fe9269d
SOURCE_PARITY_CONTROLLED_10=0_MATCH_8_DIFF_2_UNAVAILABLE
ENV_PAPER_ENFORCE=CONFIGURED_IN_READABLE_APP_ENV
ENV_PAPER_TRADING_LIVE_TRADING_BLOCK_LIVE_ORDER=UNVERIFIED_ROOT_ENV
OLD_CUTOVER_BLOCKED=YES
S8_REQUEST_LATEST_PRESENT=NO
NATURAL_ACTIONABLE_CONSUMPTION=NOT_PROVEN
S8R4_PREFLIGHT_TESTS=9_PASS_0_FAIL
RUNTIME_DEPLOY=NO
BACKUP_RESTORE=NOT_EXECUTED
ROOT_ACTION=NO
PAPER_TELEGRAM_BE_LIVE_MUTATION=NO
S8_CUTOVER_ALLOWED=NO
FINAL_STATUS=PASS_READONLY_PREFLIGHT_IMPLEMENTED_BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R4B_ROOT_ENV_ATTESTATION_AND_FULL_REGRESSION_NOT_CUTOVER
```

**Required before ANY deployment:** PR #988 reviewed/merged, effective root-owned environment attested safely without disclosing secrets, full relevant S2–S7 plus #865/#916 regressions, reviewed new exact-SHA controlled-cutover/restore artifact and verified backups, independent natural actionable request consumption evidence, and operator-approved root execution. Until then **do not proceed to S8R-5 PAPER activation**. Keep existing two timers and rollback untouched. No automatic services or cron changes. Root-controlled steps must be given to the operator as explicit commands for approval, never implicitly executed via shell with guessed environment.


### S8R-4B checkpoint — 2026-10-08T04:17Z

**Mode:** 1 isolated session (max 20m) using SentinelX + exact-source GitHub. No root execution, runtime overlay, service stop/restart, state write, real PAPER action, Telegram, BE or LIVE exchange call. Source: merged #942 `0e964f822a0e43780b243b5b06d51778a0139f5d`; active rolled-back runtime `851e6ed825f59e2dd470e81956a220a84fe9269d`. PR #988 remains DRAFT and NOT DEPLOYED. Binance Spot API docs (https://developers.binance.com/en/docs/products/spot/rest-api) verified only for exchange-permission boundary; no API calls or LIVE settings changed.

#### Relevant regression broader than S2/S6

Isolated `git archive` of exact merge #942 ran 9 source test modules: Sonar request, Phase4 Generation, Phase5 Entry Policy, Phase6 Qualification, Phase7 Target/Exit, Canonical READY, Sonar full S6 bridge, FAST gate, and PR #916 S6 control replay. Host default Python lacks installed `pytest` and `pandas`; no dependencies installed or production `PYTHONPATH` changed. Direct no-argument test functions ran using in-memory minimal `pytest.raises/approx` compatibility, **not** full `pytest`.

- Initial sandbox omitted runners/frozen fixtures: 167 PASS / 13 error due unavailable paths (NOT a source bug). Exact Git source runners and fixture files were subsequently added to disposable sandbox and retested.
- Improved S2–S7 sandbox: **178 PASS / 2 unavailable**: one Phase6 runner test imports missing `pandas`; one PR #916 replay required an additional frozen input file not yet copied. Eight tests needing pytest fixtures/parameters were not attempted.
- PR #916 S6 replay re-run separately with its complete exact Git frozen fixture and `research_inputs/spot_v4_medium_swing_foundation_s9/frozen_forensic_inputs_v1.json`: **11/11 PASS**, including `test_s6_fast_865_controls_preserve_entry_quality_and_only_bypass_parent_timing`.
- Non-duplicate accounting of the nine source test modules: **179 PASS / 1 unavailable due pandas / 8 not exercised (external pytest fixture/parameter needs) / 0 verified logic failures**. This is valid **partial direct-function evidence** only, NOT `FULL_S2_S7_REGRESSION=PASS`; blocked for signoff until a real dependency-complete suite is run in a reviewed isolated environment. All tmp directories removed.

#### Per-service root-environment gate (root not executed)

The previous S8R-4 preflight's visible `expected_effective_environment` is a **combined read-only hint** that may merge keys from two services; it is NOT authoritative per-service effective runtime proof. It cannot authorize a cutover. This is now explicitly marked and blocked in `scripts/spot_v4_s8_exact_sha_preflight_readonly_v1.py` (`environment_observation_scope=AGGREGATE_READONLY_HINT_NOT_PER_SERVICE_ATTESTATION`, new `PER_SERVICE_ROOT_ENV_ATTESTATION_NOT_PROVEN` blocker). Regression **9/9 PASS**, real preflight `BLOCKED_NO_DEPLOY`, both timers active.

Added `scripts/spot_v4_s8_root_env_attestation_readonly_v1.py` and `tests/test_spot_v4_s8_root_env_attestation_readonly_v1.py`. Root-only helper independently examines both services' declared `Environment`/`EnvironmentFiles`, `UnsetEnvironment` and `PassEnvironment`, whitelists only safety keys and returns **statuses instead of values**. Requires per-service `PAPER_TRADING=true`, `LIVE_TRADING=false`, `BLOCK_LIVE_ORDER=true`, `PYTHONPATH` correct; additional FAST mode, Sonar-actionable, fail-closed and freshness-age contract on Signal Dev. Missing/unreadable files, unknown values, unsafe LIVE, unsupported quoting/paths or nonroot all fail closed. It **always exits 4**, even if declared env matches, and reports `deployment_acceptance=NOT_AUTHORIZED` because running-service provenance is separate. **8/8 isolated tests PASS**, no root files actually read and no service actions performed.

Operator must explicitly authorize and run a pinned reviewed script if this attestation is required. Never ask operator to paste environment file or secrets. Safe read-only root command after Git auth/fetch:

```bash
set -o pipefail
git -C /home/bottrade-spot-sync fetch origin fix/spot-v4-s8-readonly-acceptance-v1
git -C /home/bottrade-spot-sync show 59f784ad4dbb62bcd5653e86ef308fcd7a1e3cf3:scripts/spot_v4_s8_root_env_attestation_readonly_v1.py | sudo /usr/bin/python3 -
```

Expected exit status `4` is intentional, never a cutover permission. Only share the nonsecret JSON statuses (`key_checks`, `verdict`), never actual env values. The command does not deploy, restart or reconfigure anything. The PINNED_SHA above fixes the exact attester+tests commit; later PR commits do not affect the operator-read script.

#### Backup forensic and rollback source parity

Read-only audit of deployment backup `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_SONAR_CANONICAL_GENERATION_BRIDGE_V1-0e964f82-20261008T013337Z`: preserved `app-backup` (eight original files + two `.absent` markers), `state-backup`, `deploy.receipt.txt`, invalid controlled-run event quarantine, and a Signal Dev mutable pre-cutover archive. **SHA256 compare of current runtime to 8 app-backup files + exact absence of 2 absent markers = 10/10 rollback-source parity PASS; 0 mismatches**, consistent with safe rollback. Prior receipt ends `FINAL_STATUS=FAIL_S8_AUTO_ROLLED_BACK`, not deployment success. Backup free disk prior audit ~199.5 GiB. **No backup restoration was executed** and no fresh cutover backup was created.

#### Blocking conclusion

```text
SESSION_ID=S8R-4B
SESSION_START_UTC=2026-10-08T04:17:17Z
MODE=READ_ONLY_GIT_SANDBOX_AND_VPS_ATTESTATION_DESIGN
SOURCE=PR942_MERGED_EXACT_0e964f82
REGRESSION_DIRECT_FUNCTIONS=179_PASS_0_LOGIC_FAIL
REGRESSION_UNAVAILABLE_DEPENDENCY=1_PANDAS
REGRESSION_NOT_RUN_PYTEST_FIXTURES=8
PR916_S6_FULL_FROZEN_REPLAY=11_PASS_0_FAIL
ROOT_ATTESTATION_TESTS=8_PASS_0_FAIL
S8R4_PREFLIGHT_RETEST=9_PASS_0_FAIL
ROOT_PER_SERVICE_ENV=UNATTESTED_REQUIRES_OPERATOR
RUNTIME_ROLLBACK_APP_SOURCE_PARITY=10_OF_10_PASS
RUNTIME_PR942_TARGET_PARITY=0_OF_10_NOT_DEPLOYED
NATURAL_ACTIONABLE_REQUEST_CONSUMED=NOT_PROVEN
PR988_MERGED=NO
DEPLOY=NO
PAPER_TELEGRAM_BE_LIVE_MUTATION=NO
FINAL_STATUS=PASS_S8R4B_RESEARCH_BLOCKED_NO_DEPLOY
NEXT=S8R4C_OPERATOR_ATTESTATION_AND_FULL_PYTEST_ISOLATED
```

**NO S8R-5 cutover** until reviewed PR/merge, root attestation, real `pytest`/relevant dependency-complete regression, natural causal request consumption and fresh exact-SHA backup/rollback deployment contract all PASS. S8R-5 activation remains blocked. Keep both timers active and obsolete cutover guarded. One session limit preserved.


#### S8R-4B frozen current evidence — 04:24 UTC

A **second temporary read-only sandbox** copied real producer snapshots at different timestamps and used the **unchanged exact #942 pure** Sonar→request function; **no active PAPER/READY writer**.

- Sonar evaluated `2026-10-08T04:24:08.420412Z`, 6 decisions, frozen SHA256 prefix `82f1bafec0b271f545`.
- FAST Strength evaluated `04:23:59.594854Z`, 3 rows, SHA256 prefix `afafcd9c43a47c286f`.
- Unified Opportunity evaluated `04:20:16.318016Z`, 68 rows, SHA256 prefix `8bec5b8d56dd0d8d0c`.
- Result: `generation_requests_ready=0`, **6/6 `WAIT_NOT_ACTIONABLE`**. ALLO/JTO/LAZI/PROVE/WLD/W have only WAIT_RECLAIM or WAIT_RETEST. Current input snapshots are **not atomic** and the older Opportunity snapshot may already be stale; this is a **negative observed cohort**, not evidence of missing actionable conversion and not production acceptance. The sandbox computed 6 in-memory diagnostic events but wrote **0 events/requests** to runtime; `creates_generation=false`, `creates_ready=false`, `creates_paper_signal=false`, `live_order_change=false`.
- Newer natural actionable evidence still unavailable; **S8R-5 activation remains BLOCKED**. No new strategy or threshold changes.


### S8R-4C checkpoint — 2026-10-08 05:08Z

**Scope:** Single bounded read-only S8R-4C session, no deployment. Host `vmi3305168` via SentinelX as unprivileged user. At `2026-10-08T05:08:52Z` verified live `SOURCE_GIT_SHA=851e6ed825f59e2dd470e81956a220a84fe9269d`, staging checkout `19428752c9bc23ba4de57a9330b7a57b1c46fa4e` clean, Unified BS and Signal Dev timers `active`, and old S8 cutover `S8_CUTOVER_BLOCKED`. Current main observed `6a2943cfa4c4333d5c67bc370d5ed4c5e88e1c01`, independent of draft PR #988. PR #988 **DRAFT / NOT MERGED**; merged #942 code remains **not runtime-accepted**.

#### Genuine isolated pytest regression resolves S8R-4B gaps

Using the **exact merged #942 git archive** `0e964f822a0e43780b243b5b06d51778a0139f5d`, constructed a fresh ephemeral `/tmp/spot_s8r4c_pytest_*` virtual environment on the host. Installed `pytest==9.1.1`, `pandas==3.0.6`, `requests==2.34.2` **only in that disposable venv**; Python 3.14.4. Included the exact runner scripts and frozen Git fixtures. Invoked genuine `python -m pytest` against **nine selected source test modules**:

- `tests/test_spot_v4_sonar_generation_request_v1.py`
- `tests/test_spot_v4_unified_generation_requalification_v1.py`
- `tests/test_spot_v4_final_entry_policy_v1.py`
- `tests/test_spot_v4_final_qualification_v1.py`
- `tests/test_spot_v4_final_target_exit_plan_v1.py`
- `tests/test_spot_v4_canonical_bs_plan_ready_v1.py`
- `tests/test_spot_v4_sonar_canonical_generation_bridge_s6_replay.py`
- `tests/test_spot_v4_fast_strength_first_admission_v1.py`
- `tests/test_spot_v4_pr916_s6_causal_replay_v1.py`

First attempt intentionally surfaced missing `requests` in the temporary venv (`201 passed / 2 failed` on imports, **not** trading-logic assertion errors). Rebuilt the sandbox with the complete three libraries and reran **all nine suites**: `203 passed in 1.25s`, `PYTEST_EXIT=0`, UTC `05:10:21Z`. This includes real pytest fixture/parameter handling and frozen #916 replay / #865 FAST safeguards; no longer rely on the prior in-process pytest stub. The nine suites form a **targeted relevant regression**, not every test in the repository or runtime acceptance. The venv, cache disabled installation, and archived source were deleted with a trap. No system Python dependencies installed or modified.

Separately fetched **exact current six Git blobs** from draft PR #988 (S8 validator/test, exact-SHA preflight/test, root-env attester/test). Ran **genuine isolated `pytest`** in a second disposable venv: `27 passed in 0.10s`, `PYTEST_EXIT=0`, UTC `05:10:53Z`. The root-attestation tests use mocks; **no root-owned configuration file was read, no actual root attestation performed**. This is 203 + 27 = **230 passing tests across two targeted runs**, not a single monolithic repository suite.

#### Unresolved deployment gates (still block)

1. **Root per-service environment not attested.** Unit-specific declared `PAPER_TRADING=true / LIVE_TRADING=false / BLOCK_LIVE_ORDER=true / PYTHONPATH` and FAST policy flags must be checked with operator-controlled root via reviewed read-only `scripts/spot_v4_s8_root_env_attestation_readonly_v1.py`. It always exits `4` and prints only key-match statuses. The safe pinned command, **not executed here**, is:
   ```bash
   set -o pipefail
   git -C /home/bottrade-spot-sync fetch origin fix/spot-v4-s8-readonly-acceptance-v1
   git -C /home/bottrade-spot-sync show 59f784ad4dbb62bcd5653e86ef308fcd7a1e3cf3:scripts/spot_v4_s8_root_env_attestation_readonly_v1.py | sudo /usr/bin/python3 -
   ```
   This command is **read-only**, does not call Signal Dev `run_cycle`, place orders or change service state; the operator must review/approve it and only return the non-secret summary, not raw env. A `DECLARED_ENV_MATCH_NOT_RUNTIME_ACCEPTANCE` result is **not** approval to deploy.
2. **No natural actionable Sonar request consumed→fresh Generation** evidenced; S8R-4B frozen six Sonar decisions were all `WAIT_NOT_ACTIONABLE`. No current positive acceptance evidence obtained in S8R-4C; do not invent it.
3. **PR #988 remains DRAFT / unmerged**, runtime source is still rolled back; 10/10 prior backup app-source parity is rollback preservation, **not** 10/10 exact #942 deployed parity. No fresh cutover backup/restore test or reviewed new cutover artifact.
4. Binance Spot documentation reference `https://developers.binance.com/en/docs/products/spot/rest-api` confirms trading endpoints are permission-scoped; this work made **zero Binance order API calls**. No change to PAPER admission authority, READY, Telegram, #865 qualification, #916 MEDIUM/SWING, BE or LIVE.

```text
SESSION_ID=S8R-4C
SESSION_START_UTC=2026-10-08T05:08:52Z
SOURCE_PR942=0e964f822a0e43780b243b5b06d51778a0139f5d
PR942_TARGETED_NINE_SUITES_REAL_PYTEST=203_PASS_0_FAIL
PR988_TARGETED_THREE_SUITES_REAL_PYTEST=27_PASS_0_FAIL
FULL_REPOSITORY_SUITE=NOT_RUN
ROOT_PER_SERVICE_ATTESTATION=REQUIRES_OPERATOR
PR988_MERGED=NO
RUNTIME_SOURCE_SHA=851e6ed825f59e2dd470e81956a220a84fe9269d
NATURAL_ACTIONABLE_CONSUMPTION=NOT_PROVEN
OLD_CUTOVER_GUARD=PRESENT
RUNTIME_DEPLOY=NO
ROOT_ACTION=NO
PAPER_TELEGRAM_BE_LIVE_MUTATION=NO
VERDICT=PASS_TARGETED_FULL_PYTEST_BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R4D_OPERATOR_ROOT_ATTESTATION_REVIEW_NEW_CUTOVER_PREFLIGHT_ONLY
```

**S8R-5 deployment is not authorized.** S8R-4D may review/prepare an operator-gated new exact-source cutover checklist, but it MUST NOT start an active cutover while root safety, natural actionable request consumption, PR review/merge, fresh backup and restore are unproven. Old cutover script remains blocked.


#### S8R-4C terminal receipt — 05:12:47Z

At `2026-10-08T05:12:47Z`, SentinelX reconfirmed active runtime `SOURCE_GIT_SHA=851e6ed825f59e2dd470e81956a220a84fe9269d`, both natural systemd timers `active`, and legacy S8 cutover file still present (prior guard confirmed). One-session observed duration **05:08:52–05:12:47Z = 3m55s**, within the operator's 20-minute limit. No deploy/root actions. `S8R4C_COMPLETED=YES`; `LIBRARY_HANDOFF_UPDATE` tracked separately; `S8R4D` is next safe review session, **not** authorized PAPER activation.


### S8R-4D checkpoint — 2026-10-08 05:21 UTC

**Scope:** Root attestation forensic response supplied by operator and read-only S8R-4D code repair, timeboxed <=20m. No root commands invoked by automation, service stop/restart, module overlay, PAPER/Telegram/BE/LIVE order effects. Operative project: `Shingiwoo/bottrade-spot`, PR #988 **DRAFT, unmerged**, source #942 exact SHA `0e964f822a0e43780b243b5b06d51778a0139f5d`. Runtime source `851e6ed825f59e2dd470e81956a220a84fe9269d` unchanged at S8R-4D start.

#### Root evidence received from operator

At `2026-10-08T05:21:30.272355Z`, operator executed pinned old root attester from commit `59f784ad4dbb62bcd5653e86ef308fcd7a1e3cf3`. It reported `root_authorized=true`, two loaded service units with valid metadata, `PYTHONPATH=MATCH` for both, but `PAPER_TRADING`, `LIVE_TRADING`, `BLOCK_LIVE_ORDER` `UNVERIFIED_OR_MISMATCH` for both; Signal Dev also falsely appeared to lack all FAST mode/anti-open safeguards. Verdict `BLOCKED_UNVERIFIED_SERVICE_ENVIRONMENT`, `deployment_acceptance=NOT_AUTHORIZED`; never treat as proof that LIVE is enabled or trading safety is actually off.

#### Confirmed code defect in prior root attestation

The `systemctl show --no-pager -p EnvironmentFiles` response on real VPS contains **multiple lines with the same key** for Signal Dev:
`EnvironmentFiles=.../app/.env (ignore_errors=yes)` and `EnvironmentFiles=/etc/spot-v4-major-mover-telegram-v1.env (ignore_errors=yes)`. The old `_exec_show()` used `dict(line.split("=", 1) ...)`, overwriting the first line and **silently discarding the app/.env declaration**. This is a verified diagnostics parsing bug and explains why known readable FAST flags returned `UNVERIFIED` even with root access. It does **not** establish the root safety flags are correct; they may be missing or overridden.

Root attester on PR #988 changed:
- `_exec_show()` preserves repeated `EnvironmentFiles` entries in the real **systemd declared order**, and repeated inline `Environment`, `UnsetEnvironment`, `PassEnvironment` entries;
- per-service `key_presence` reports `DECLARED` versus `NOT_DECLARED` without exposing values and `declared_environment_file_count` verifies file count;
- override behavior and fail-closed results remain mandatory: a later unsafe `LIVE_TRADING=true` overrides an earlier safe value and **cannot** receive `MATCH`;
- untouched control: script always returns `exit=4`, `deployment_acceptance=NOT_AUTHORIZED`; no trading/READY/Telegram/network writer, no file or service modification.

**Source Git commit:** `17221a7605ca435069ee2aa669c864f83c8ce33d`, tests `dbb73c800f34fa793a2a893023a1633e72df33cd`. Tests from the **exact branch file blobs** were run with genuine isolated pytest on SentinelX `/tmp`, no host Python/production changes: **12/12 PASS**. Four new tests verify repeated property lines, earlier `app/.env` preservation, safe later-file precedence, missing-key status and no secret exposure. On real nonroot systemd metadata, corrected parser now returns `file_count=1` for Unified BS and `file_count=2` for Signal Dev (`app/.env` plus root-owned Telegram env file), `syntax_ok=true` for both. Actual *root* re-attestation with corrected code **still pending**; nonroot result remains `BLOCKED_UNVERIFIED` as designed.

Crosschecked systemd `EnvironmentFile=` precedence and `UnsetEnvironment=` with maintained upstream documentation: https://github.com/systemd/systemd/blob/main/man/systemd.exec.xml (multiple files, later declarations override earlier ones; UnsetEnvironment applied last). **No changes to service environment**. Root-only read-only recheck must be executed explicitly by the operator:

```bash
set -o pipefail
git -C /home/bottrade-spot-sync fetch origin fix/spot-v4-s8-readonly-acceptance-v1
git -C /home/bottrade-spot-sync show dbb73c800f34fa793a2a893023a1633e72df33cd:scripts/spot_v4_s8_root_env_attestation_readonly_v1.py | sudo /usr/bin/python3 -
```

Pinned commit contains the reviewed corrected attester and tests. The intentional `exit=4` is **not** a command failure that authorizes another cutover. Operator should share **only JSON nonsecret key_checks/key_presence/verdict**, never environment values. If keys remain NOT_DECLARED/UNVERIFIED_OR_MISMATCH then classify as actual missing or policy mismatch, but **do not auto-edit root config**.

#### Unchanged deployment blockers and session outcome

Genuine targeted source regressions remain `203/203 PASS` for #942 nine selected suites, `27/27 PASS` for #988 prior suites; this S8R-4D added `12/12 PASS` tests of the corrected root diagnostic, not necessarily additive to prior 27 because earlier eight are included in the 12. Full whole-repository test run remains not performed. No natural actionable Sonar request→fresh Generation consumption was observed in prior frozen cohorts; PR #988 remains DRAFT/unmerged; exact runtime target parity remains blocked; no new cutover, no production acceptance.

```text
SESSION_ID=S8R-4D
SOURCE_OPERATOR_ROOT_RECEIPT_UTC=2026-10-08T05:21:30.272355Z
SESSION_START_UTC=2026-10-08T05:22:17Z
DISCOVERED_BUG=SYSTEMCTL_SHOW_REPEATED_ENVIRONMENTFILES_LOST
SCRIPT_BLOB=dce1a21b7dc76f0a4c28157ba40fba632ba91b2b
TEST_BLOB=04259e39abdb99e93c291fdb1e4f8322cfa6ec77
ROOT_ATTESTATION_REGRESSION=12_PASS_0_FAIL
REAL_NONROOT_SYSTEMD_PATH_COUNTS=UNIFIED_BS_1_SIGNAL_DEV_2
ROOT_RETEST_CORRECTED_ATTESTER=REQUIRES_OPERATOR
RUNTIME_DEPLOY=NO
LIVE_ORDER_CHANGE=NO
PAPER_ADMISSION_MUTATION=NO
NATURAL_ACTIONABLE_CONSUMPTION=NOT_PROVEN
PR988_MERGED=NO
FINAL_STATUS=PASS_DIAGNOSTIC_ROOT_ATTESTATION_PARSER_REPAIR_BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4E_OPERATOR_CORRECTED_ROOT_RECEIPT_AND_PREDEPLOY_REVIEW
```

**S8R-5 remains forbidden** without independent verified safe runtime env, operator approval, reviewed PR/merge, exact-source deployment/backup receipts and natural actionable causality. Prior S8 cutover remains `S8_CUTOVER_BLOCKED`.


### S8R-4E checkpoint — 2026-10-08 05:30 UTC

**Operator root receipt received:** `2026-10-08T05:29:51.232891Z`, corrected S8R-4D attester ran read-only as root. It counted one Unified BS EnvironmentFile and two Signal Dev EnvironmentFiles, all existing files readable; `PYTHONPATH=MATCH` for both. Signal Dev's four actual `SPOT_V4_FAST_*` settings `MATCH`. For both units `PAPER_TRADING`, `LIVE_TRADING`, `BLOCK_LIVE_ORDER` were **`NOT_DECLARED`**, not present with a conflicting unsafe value. `verdict=BLOCKED_UNVERIFIED_SERVICE_ENVIRONMENT` was an appropriate outcome under the old **overbroad** audit contract, NOT evidence that real LIVE orders had become enabled. No secrets were supplied and the user did not request changing root configuration.

**S8R-4E read-only source investigation:** Actual systemd ExecStart:
- `spot-v4-unified-bs-v1.service` → `app/scripts/spot_v4_strategy_matrix_shadow_v1.py --app-root ...`;
- `spot-v4-canonical-signal-dev-paper-v1.service` → `app/scripts/spot_v4_canonical_signal_dev_paper_v1.py --telegram-mode live`.

Neither selected entrypoint's reviewed source reads `PAPER_TRADING`, `LIVE_TRADING`, or `BLOCK_LIVE_ORDER` directly. Controlled source audit using exact merged PR #942 plus readable rolled-back runtime corroborated it. In contrast, `spot_v4_bs_pure_discovery_refresh_v1.py` and `spot_v4_discovery_cycle_rc1.py` explicitly set child-process `LIVE_TRADING=false`, `BLOCK_LIVE_ORDER=true` before discovery subprocess calls. The `--telegram-mode live` flag enables Telegram message send/edit via `https://api.telegram.org`; it is not a Binance LIVE-order switch. This is **limited source-path inspection, NOT exhaustive transitive import/dependency/network/order-capability attestation**. Other Binance account intelligence code paths exist elsewhere in the repository and must be audited independently. Official Spot TRADE new order `POST /api/v3/order` is signed; see https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/trade. No Binance order API requests were made. systemd ordered EnvironmentFile overrides documented at https://github.com/systemd/systemd/blob/main/man/systemd.exec.xml.

**Confirmed false blocking assumption:** The previous root attester imposed generic deployment-wrapper variables on these two selected systemd entrypoints **even though they are not directly consumed here**, causing perpetual FAIL when their actual relevant flags were already matching. **Do not fix this by adding decorative or potentially dangerous root `.env` settings**. Keep LIVE-order safety a separate explicit blocker.

**Narrow Git changes in draft PR #988:**

- `scripts/spot_v4_s8_root_env_attestation_readonly_v1.py`: scope EXPECT to per-service **actually relevant** declared environment: Unified BS `PYTHONPATH`; Signal Dev `PYTHONPATH` plus the four `SPOT_V4_FAST_*` flags. Original `SAFE` and `SIGNAL` legacy strict test fixtures retained. Report includes `legacy_wrapper_flags_not_entrypoint_requirements`, `environment_attestation_scope=SELECTED_SERVICE_ENTRYPOINT_DECLARATIONS_ONLY`, `downstream_subprocess_order_capability=NOT_ATTESTED`, `exchange_live_order_capability=NOT_ATTESTED`; fully matched key declarations result only in `DECLARED_ENTRYPOINT_ENV_MATCH_NOT_RUNTIME_OR_ORDER_ACCEPTANCE`, **NEVER production acceptance**. Always exit code **4**. Script change commit `78d8c6fb37a3d4c0eaeaa5d1fb136b119424bcc8`; new regression tests commit `0cb64f1498a1c84df36ad35b49641a63e918f4a5`.
- `scripts/spot_v4_s8_exact_sha_preflight_readonly_v1.py`: removed three irrelevant legacy flags from the aggregate **non-authoritative** env hint and renamed its corresponding blocker `ENTRYPOINT_ENV_AGGREGATE_HINT_INCOMPLETE`. Explicit `live_order_capability=NOT_ATTESTED`; per-service root attestation remains mandatory. **Always** `BLOCKED_NO_DEPLOY`, independent of environment checks, and cannot authorize a deployment. Commit `2de72269f02efc489a415e431418fad9a46014d2`.
- `tests/test_spot_v4_s8_exact_sha_preflight_readonly_v1.py`: replace obsolete assertions on nonexistent hint keys, add fail-closed non-deploy proof even under simulated all-green hints. Commit `bf080be82ade1ed24d27928e839a63ce024d8169`.

**Regression verification:** exact PR #988 source/test blobs copied into ephemeral `/tmp` on SentinelX and run under genuine isolated `pytest`, no host packages changed. Initial check **23 PASS / 2 FAIL**, both failures obsolete test assertions for removed legacy hint keys; resolved in test update. **Final two suites: 26/26 PASS, 0 FAIL** at `2026-10-08T05:35:25Z`. Real-host read-only preflight still `BLOCKED_NO_DEPLOY`, **0/10** exact #942 controlled-component parity on intentionally rolled-back runtime, no natural bridge request. Default Python/production environment untouched. No root env files written, no service action, no PAPER/Telegram/BE/LIVE behavior changed.

**Next operator-only attestation (read-only, no secrets):** after reviewing the newly scoped source, use this exact pinned Git commit (includes updated script) and share only the output JSON:

```bash
set -o pipefail
git -C /home/bottrade-spot-sync fetch origin fix/spot-v4-s8-readonly-acceptance-v1
git -C /home/bottrade-spot-sync show bf080be82ade1ed24d27928e839a63ce024d8169:scripts/spot_v4_s8_root_env_attestation_readonly_v1.py | sudo /usr/bin/python3 -
```

Expected program **exit code 4** and `deployment_acceptance=NOT_AUTHORIZED` even if all selected unit key checks now `MATCH`; no CLI return may be interpreted as cutover approval.

```text
SESSION_ID=S8R-4E
SESSION_START_UTC=2026-10-08T05:30:40Z
OPERATOR_ROOT_RECEIPT=ACTUAL_FAST_FLAGS_MATCH_LEGACY_GENERIC_FLAGS_NOT_DECLARED
ROOT_CONFIG_MUTATION=NO
ATTTESTATION_CONTRACT=SELECTED_SERVICE_ENTRYPOINT_ONLY
ORDER_CAPABILITY=NOT_ATTESTED
PR988_REGRESSION_ISOLATED_PYTEST=26_PASS_0_FAIL_FINAL
ORIGINAL_942_REGRESSION=203_PASS_0_FAIL_PRIOR_S8R4C
PR988_DRAFT=YES
NATURAL_ACTIONABLE_REQUEST_TO_GENERATION=NOT_PROVEN
RUNTIME_DEPLOY=NO
PAPER_TELEGRAM_BE_LIVE_MUTATION=NO
CUTOVER=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4F_ROOT_RECHECK_AND_TRANSITIVE_ORDER_BOUNDARY_REVIEW
```

**S8R-5 is still BLOCKED** pending review/merge, exact-SHA deployment+rollback plan, operator root config receipt, *transitive* exchange-order capability audit and positive natural request→Generation→PAPER acceptance. This scoped safety classification is a diagnostic correction only and is not a claim of order-path proof.


### S8R-4F checkpoint — 2026-10-08 05:40 UTC

**Operator root attestation accepted as evidence of selected service declarations, NOT execution safety.** At `2026-10-08T05:39:36.502664Z` the user ran the corrected S8R-4E pinned attester as root. Both units report `environment_files_complete=true`, `unit_metadata_verified=true`, and every **relevant** `key_checks=MATCH`; Unified BS `PYTHONPATH` and Signal Dev `PYTHONPATH` plus all four `SPOT_V4_FAST_*` flags. The attester verdict was `DECLARED_ENTRYPOINT_ENV_MATCH_NOT_RUNTIME_OR_ORDER_ACCEPTANCE`, with `deployment_acceptance=NOT_AUTHORIZED`, `downstream_subprocess_order_capability=NOT_ATTESTED`, `exchange_live_order_capability=NOT_ATTESTED`. This **closes the root *declaration* gap only**; it does not justify making environment edits, runtime writer changes, or activating S8R-5.

#### Independent read-only transitive inventory: what was and was not checked

- Git code and service identification: `spot-v4-unified-bs-v1.service` runs `scripts/spot_v4_strategy_matrix_shadow_v1.py`; `spot-v4-canonical-signal-dev-paper-v1.service` runs `scripts/spot_v4_canonical_signal_dev_paper_v1.py --telegram-mode live`. The `telegram-mode live` name is **Telegram presentation delivery**, not Binance order authority.
- New `scripts/spot_v4_s8_exchange_order_boundary_readonly_v1.py` and `tests/test_spot_v4_s8_exchange_order_boundary_readonly_v1.py` on **draft PR #988**, source commit `331bedd811056a359b1c8bbf749578a94f0ac708`, tests commit `a9f5ebbadcb36756734252174760c49bb4acd0aa`. Scanner uses Python stdlib AST and file reads only. It conservatively follows recognized `screener_v33` imports, literal `scripts/*.py`/shell runner names from two service entrypoints, inventories call sites, searches signed-trade endpoint literals and explicit common client order methods, and does **not** execute subprocesses, import the scanned modules, make HTTP requests, read secrets, emit orders or mutate state. `exit=4` always; `verdict=INCONCLUSIVE_STATIC_EVIDENCE_ONLY_NO_DEPLOY`, `transitive_order_capability=NOT_ATTESTED`, `deployment_acceptance=NOT_AUTHORIZED` regardless of zero findings.
- Exact current runtime pinned globally to `851e6ed825f59e2dd470e81956a220a84fe9269d`: static scan **103 Python files, 118 resolved literal/import edges, 44 `subprocess.run` calls, four Telegram HTTP POSTs, zero explicit order-endpoint literals and zero explicitly detected order-method calls** in reached sources; **one shell runner** `scripts/run_spot_v4_discovery_rc1.sh` requires separate examination. Scanner does not resolve every computed target, imports outside declared prefixes, code executed by a shell, third-party SDK behavior, process environment, network routing, or loaded dynamic code; absence of a recognized trade call is NOT proof of impossibility.
- Separately `git archive` exact merged #942 source `0e964f822a0e43780b243b5b06d51778a0139f5d` into disposable temporary sandbox and ran the **same scanner**. **110 Python files, 126 resolved edges, 45 subprocess calls, four Telegram POSTs, zero recognized explicit Spot/Futures order endpoints or order methods, one unresolved shell runner**. Every unknown path remains explicitly `NOT_ATTESTED`. Do not merge this finding with runtime component SHA parity; the live runtime remains rollback configuration and is not #942 cutover.
- Official Binance Spot developer reference checked live: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/trade. `New order (TRADE)` is `POST /api/v3/order` with signature and API-key requirements, but an SDK/dynamic route may construct the endpoint without an easily recognizable static literal. **No exchange HTTP/API calls were made**. Likewise, scanning a few signed/read-only account-intelligence paths elsewhere in the repo does not imply those modules are invoked by these service entrypoints.
- New eight dedicated positive/negative/fail-closed scanner tests using **genuine isolated pytest**: **8/8 PASS, 0 FAIL** on SentinelX temporary sandbox (2026-10-08T05:42:59Z), including malicious-style order literal and `exchange.create_order()` fixtures, dynamic request not mistaken for Telegram, shell uncertainty, nonexistent service source, truncated graph, and unconditional `NO_DEPLOY`. Sandbox disposed. Current source and #942 exact source static scans used the verified same scanner code. Prior S8R-4C 203/203 and S8R-4E 26/26 remain separately valid *targeted* suites; no full repository suite claimed.

#### Safety decision, independent of environment

```text
SESSION_ID=S8R-4F
SESSION_START_UTC=2026-10-08T05:40:22Z
OPERATOR_ROOT_SELECTED_ENTRYPOINT_ENV=DECLARED_MATCH
OPERATOR_ROOT_RUNTIME_ORDER_CAPABILITY=NOT_ATTESTED
STATIC_SCAN_TESTS=8_PASS_0_FAIL
RUNTIME_SCANNED_FILES=103
RUNTIME_SUBPROCESS_SITES=44
PR942_SCANNED_FILES=110
PR942_SUBPROCESS_SITES=45
STATIC_RECOGNIZED_ORDER_ENDPOINTS=0
UNRESOLVED_SHELL_RUNNERS=1
STATIC_SCAN_VERDICT=INCONCLUSIVE_STATIC_EVIDENCE_ONLY_NO_DEPLOY
EXCHANGE_ORDER_BOUNDARY=NOT_ATTESTED
LIVE_EXECUTION_SAFETY=NOT_ATTESTED
PR988_DRAFT=YES
NATURAL_ACTIONABLE_TO_FRESH_GENERATION=NOT_PROVEN
RUNTIME_DEPLOY=NO
ROOT_ENV_MODIFICATION=NO
TELEGRAM_BE_LIVE_MUTATION=NO
S8R5=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4G_UNRESOLVED_DYNAMIC_SHELL_BOUNDARY_AND_REVIEW
```

**Do not assert `NO_LIVE_ORDER_PATH` as a proven property.** Next safe bounded session S8R-4G may inspect the exact shell wrapper, subprocess targets and actual worker's scope, with no state-changing calls. Before any cutover require reviewed/merged PR, controlled exact-SHA deployment/backup/rollback artifact, independent no-LIVE-exchange-authority attestation, natural actionable Sonar request→fresh Generation/PAPER causal evidence, and explicit operator authorization. Keep old `S8_CUTOVER_BLOCKED` in place.


#### S8R-4F terminal receipt — 05:44:57Z

Reviewed the 56-line runtime `scripts/run_spot_v4_discovery_rc1.sh` without executing it: it **sources a configurable ENV_FILE** (dynamic, not attested) and calls `scripts/spot_v4_discovery_cycle_rc1.py` using the configured Python interpreter. An exact #942 Git version of this shell script exists. This reduces the identity ambiguity of one shell edge but does not prove that its sourced environment or nested Python imports are safe. Continue to report `SHELL_RUNTIME_UNRESOLVED` and `exchange_live_order_capability=NOT_ATTESTED`.

Final SentinelX read-only receipt `2026-10-08T05:44:57Z`: runtime `SOURCE_GIT_SHA=851e6ed825f59e2dd470e81956a220a84fe9269d` unchanged; Unified BS and Signal Dev timers both active; old cutover file remains in place and guard last previously confirmed. Session 05:40:22Z to 05:44:57Z = **4m35s**, within 20-minute limit. No root call, env writes, timers changed, PAPER/READY/Telegram/BE/LIVE actions or deployed source changes. Git artifacts are draft-only; **S8R-5 remains BLOCKED**.


### S8R-4G checkpoint — 2026-10-08 05:52 UTC

**Reason for work:** the preceding S8R-4F order-capability AST found one unresolved shell runner. This session traced that wrapper and found a **new confirmed privileged-code trust boundary defect**, substantially more important than absence of generic PAPER/LIVE flags. This is a **read-only audit checkpoint**, not a deployment.

#### Read-only source and shell findings

- `scripts/run_spot_v4_discovery_rc1.sh` is a **56-line exact Git #942 blob match** at live runtime (`e634eb42ceca...`). It sets `ENV_FILE="$RUNTIME_ROOT/.env"`, performs `set -a; source "$ENV_FILE"; set +a` (arbitrary shell expressions in the root-controlled file are executable, not mere passive data), then calls `scripts/spot_v4_discovery_cycle_rc1.py` under the specified Python runtime. It also writes its discovery log/tracker state **when run**, which is why we ONLY READ this script and never execute it as a test.
- The wrapper's caller `scripts/spot_v4_bs_pure_discovery_refresh_v1.py` explicitly inserts `LIVE_TRADING=false` and `BLOCK_LIVE_ORDER=true` into subprocess env, and `spot_v4_discovery_cycle_rc1.py` **reapplies both safe flags** for the legacy scanner process. Yet shell `source` happens between those stages, and could override inherited shell variables or execute statements; therefore `SHELL_RUNTIME_UNRESOLVED` is still a valid constraint. `RUNTIME_ROOT/.env` is stat-observed **root:root mode 0600**, regular file, not a symlink; its contents were NOT printed or executed. The two Python wrappers and scanner itself also match exact merge #942 blobs (4/4 audited discovery subset), **not the ten S8 cutover blobs**, whose target/runtime mismatch is still 0/10.

#### Confirmed new privilege boundary blocker

Systemd metadata: `spot-v4-unified-bs-v1.service` and `spot-v4-canonical-signal-dev-paper-v1.service` run under **User=root**. SentinelX forensic account is **uid=994**, gid=982 (supplementary gid=1001). Runtime project `app/scripts` and `app/screener_v33` paths are **writable to this non-root account**, confirmed by OS `os.access` (potentially ACL-mediated). Code metadata:

- `scripts/spot_v4_strategy_matrix_shadow_v1.py`: **owner UID 994, mode 0660, writable by uid 994**; root Unified BS service runs it.
- `scripts/spot_v4_canonical_signal_dev_paper_v1.py`: owner UID 0, mode 0755, not directly writable by uid 994; **parent directory `app/scripts` writable+searchable by uid 994, nonsticky**, so pathname may be replaceable even though existing file is readonly. Thus both root-run entrypoints have a non-root-controlled source replacement path.
- Within runtime `scripts/**/*.py` + `screener_v33/**/*.py` metadata: **471 files scanned, 219 owned by UID 994, 433 writable by UID 994, 399 with group/other write mode**. These are measured counts, not a statement that each file is currently on the precise live import path; still a substantive transitive source integrity risk.
- The non-root writable root-executed source boundary is **not proof of an exploit or current compromise**. But a source hash match at one point in time does not guarantee integrity when the code can be replaced before root executes it; **independent no-live-order capability attestation cannot close this issue alone**.

#### New Git artifacts / tests

- `scripts/spot_v4_s8_runtime_code_trust_boundary_readonly_v1.py` and `tests/test_spot_v4_s8_runtime_code_trust_boundary_readonly_v1.py` in **DRAFT PR #988**, commits `1ab3e8d15ca4c99f5f2b8829534d863598fef8b9`, `5af1a7b0351c155f4342a5d8d245085339b04b0e`, hardening `a02e4d38b700c2f76167bedb6738afef112a0146`, final tests `b3b34981e11b24c3512f9ad554081b84a33f2e1b`. It audits units' configured root identity, entrypoint ownership and effective write access from unprivileged account, **parent-directory replaceability despite readonly files**, and bounded app source-tree writable counts. Only `stat/os.access/systemctl show` plus passive source iteration; no `chown/chmod` or order endpoint access. Returns `BLOCKED_RUNTIME_CODE_TRUST_BOUNDARY_NO_DEPLOY`, always exit 4, `deployment_acceptance=NOT_AUTHORIZED`.
- Real host verified using exact fetched PR #988 sources in a disposable `/tmp` package: **10/10 genuine isolated pytest PASS, 0 FAIL** for trust auditor; combined with prior S8R-4F static order scanner **18/18 PASS**. Tests include readonly child file replaceable by writable directory, non-writable directory, root-auditor access cannot prove independent safety, unknown service identity, no modification of fixture bytes, and nonzero exit.
- Host read-only auditor reports `ROOT_ENTRYPOINT_WRITABLE_BY_NONROOT_AUDITOR`, `ROOT_ENTRYPOINT_REPLACEABLE_THROUGH_NONROOT_WRITABLE_PARENT`, `TRANSITIVE_SOURCE_TREE_WRITABLE_BY_NONROOT_AUDITOR`, `SCRIPTS_DIRECTORY_WRITABLE_BY_NONROOT_AUDITOR`. **Both root services remain active under their unchanged timer schedules**. Prior static order scanner result `0 recognized order endpoints, 1 unresolved shell` remains `INCONCLUSIVE`, not `NO_LIVE_ORDER_PATH=PROVEN`.

#### Proposed remediation (NOT EXECUTED)

1. **Do not apply broad `chmod -R` or `chown -R` in live runtime.** It could break SentinelX/Git/sidecars and cause service disruption. Do not directly restart either timer or rerun the obsolete cutover.
2. Next `S8R-4H` should audit ACL and directory traversal/ownership with operator-approved read-only root metadata, then design a **Git exact-SHA immutable production code area** (e.g. a root-controlled release/worktree) separated from writable ops staging/data/logs and secret env. Review permissions for the *entire* Python import chain and source directories, and maintain deterministic backup/rollback. An alternative dedicated unprivileged systemd runtime identity with **read-only code access** may reduce the impact, but must be tested for data-write and Telegram side effects before changing `User=root`.
3. Require preflight that both privileged entrypoints and traversed modules **cannot be modified or atomically replaced by the unprivileged tool account**, not just SHA parity and env flags. Freeze source during receipt+activation; only root-authorized exact-SHA deploy can release it.
4. Independent review/merge PR #988, actual source environment/ACL trust boundary, full runtime imports/exchange method reachability, natural actionable Sonar→fresh Generation→PAPER and operator authorization must all remain mandatory. No order endpoints, Telegram, BE, LIVE, strategy thresholds, READY semantics were changed.

```text
SESSION_ID=S8R-4G
SESSION_START_UTC=2026-10-08T05:52:42Z
SHELL_SOURCE_EXECUTED=NO
SHELL_ENV_SOURCE_ROOT_MODE=0600
DISCOVERY_SOURCE_SHA_PARITY=4_OF_4_MATCH_ONLY_SUBSET
ROOT_SYSTEMD_UNITS=2
NONROOT_AUDIT_UID=994
ROOT_UNIFIED_BS_ENTRYPOINT_DIRECT_WRITABLE=YES
ROOT_SIGNAL_DEV_ENTRYPOINT_PARENT_REPLACEABLE=YES
REACHABLE_SOURCE_TREE_FILES=NOT_ENTIRE_FILE_TREE_PROVEN
SOURCE_TREE_PY_FILES_SCANNED=471
NONROOT_WRITABLE_PY_FILES=433
SOURCE_TRUST_AUDITOR_TESTS=10_PASS_0_FAIL
S8R4F_STATIC_AUDITOR_TESTS=8_PASS_0_FAIL
COMBINED_TARGETED_AUDITOR_TESTS=18_PASS_0_FAIL
ROOT_ENV_FILE_MUTATION=NO
RUNTIME_SOURCE_MUTATION=NO
ROOT_SERVICE_RESTART=NO
EXCHANGE_ORDER_CAPABILITY=NOT_ATTESTED
LIVE_ORDER_ACTIVITY=NO
PR988_DRAFT=YES
NATURAL_ACTIONABLE_REQUEST_CONSUMPTION=NOT_PROVEN
FINAL_STATUS=BLOCKED_ROOT_EXECUTED_NONROOT_WRITABLE_SOURCE_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4H_ROOT_ACL_FORENSIC_AND_IMMUTABLE_RELEASE_PLAN
```

**This privilege boundary is now a hard S8R-5 cutover BLOCKER**, independently of Sonar freshness, positive fixtures and env-contract evidence.


#### S8R-4G terminal receipt — 05:59:01Z

Terminal SentinelX receipt `2026-10-08T05:59:01Z`: active runtime source SHA unchanged `851e6ed825f59e2dd470e81956a220a84fe9269d`, both timers `active`, old cutover `S8_CUTOVER_BLOCKED` guard `PRESENT`. Elapsed **05:52:42–05:59:01 UTC = 6m19s**, within user 20-minute session cap including Git checkpoint. All security-source inspection and tests were **read-only to active production**; no mode/owner/ACL change, no Git deployment, no timer/service change and no Binance order call. The new branch-only audit reports **both** root-unit executable entrypoints potentially replaceable via writable parent, even where `stat` mode 0755 prevents directly writing the existing file. Operator authority is required for any future ACL or immutable-code remediation; avoid generic `chmod -R`. **S8R-4H is a separate future bounded session, S8R-5 is BLOCKED.**


### S8R-4H checkpoint — 2026-10-08 06:02 UTC

**Read-only trust boundary session (under 20-minute cap):** At start `06:02:32Z`, VPS source `851e6ed825f59e2dd470e81956a220a84fe9269d`, both Unified BS and Signal Dev timers active, repo preparation `19428752c9bc23ba4de57a9330b7a57b1c46fa4e` clean. Nonroot SentinelX UID 994 performed a native POSIX ACL audit (`getfacl -cp`, `stat`, `os.access`, `systemctl show`) and sampled root/code/data paths. **No root-execution, ACL edits, restart, service env reveal, Telegram or Binance API call.**

**Conclusive results:**
- `/home/coin_screener_v4_0_0_rc1_1/app` root-owned 0775, named SentinelX `rwx` and default inherited `rwx`. `app/scripts` root-owned 0770, explicit `user:sentinelx:rwx` + `user:svpsa-agent:rwx`, both default ACL grants. `app/screener_v33` and `.../spot_v4` root-owned 0775, same two nonroot write grants/default ACLs. ACL effective-mask restrictions properly considered.
- Root Unified BS unit entrypoint `scripts/spot_v4_strategy_matrix_shadow_v1.py` uid 994 mode 0660, directly writable and replaceable; Signal Dev `scripts/spot_v4_canonical_signal_dev_paper_v1.py` root-owned 0755, direct file write denied but **parent pathname replaceable**. Common `screener_v33/client.py` root-owned 0664 yet writable to SentinelX. Thus a point-in-time Git hash does not secure the next root invocation.
- Import source-tree Python file inventory (not a reachability proof): **471 scanned, 219 not root-owned, 433 effectively writable by UID 994**. No current compromise proven.
- Both root systemd units report `ProtectSystem=no`, `ProtectHome=no`, `NoNewPrivileges=yes`; no `ReadOnlyPaths`/`ReadWritePaths` grants. Systemd documented mount namespacing is orthogonal to host ACL: https://github.com/systemd/systemd/blob/main/man/systemd.exec.xml. `NoNewPrivileges` is not immutable source.
- Root code release root candidate `/opt` stat root:root 0755, not SentinelX writable; `/opt/bottrade-spot` **absent**. Current `research` and `/mnt/spot/ext` are mutable state/staging and must never become trusted root import paths.
- Exact #942 source search demonstrates compatibility risk: 10 files explicitly refer to old `.../app` path, 121 to runtime root; counted across `scripts` + `screener_v33` with overlap. A simple systemd ExecStart switch to `/opt` is **NOT** sufficient to prove code/runtime separation.

**Git-only new artifacts in draft PR #988:**
1. `scripts/spot_v4_s8_root_source_acl_readonly_v1.py` (commit `8a286d5565c4f657ebadcc320a1d15b5e1421721`): emit nonsecret selected ACL principal names, mode/UID, effective auditor write and path replacement, systemd hardening and source-tree counts. Fail closed, **exit 4**, `BLOCKED_NO_DEPLOY_ACL_AND_SOURCE_TRUST`.
2. `tests/test_spot_v4_s8_root_source_acl_readonly_v1.py` (commit `d2f15324bfdc961121d81aa005a5d0fa54317c4d`): ACL effective-mask and default ACL safety, unknown identity, root-auditor must not fake independent access proof, no file mutation, unconditional no-deploy.
3. `docs/plans/SPOT_V4_S8_IMMUTABLE_RELEASE_AND_ACL_REMEDIATION_20261008.md` (commit `7d07594b224e1d90779b19f20beb58cd7b47c8ac`): exact-SHA trusted code release under proposed `/opt/bottrade-spot/releases/<SHA>/app`, independent mutable state/data/secrets, import-path compatibility blocker, preflight, backup/rollback and operator safety gates. **DESIGN ONLY — no release path created.**

**Validation:** Genuine isolated `pytest` using exact fetched GitHub branch source files in throwaway `/tmp` venv: **18/18 PASS, 0 FAIL** across new ACL suite (8) and previous trusted-source suite (10); host audit returns `BLOCKED_NO_DEPLOY_ACL_AND_SOURCE_TRUST` as designed. No host packages, permissions, owners, ACLs, unit content, timers or runtime files changed. Old S8 cutover remains guarded.

```text
SESSION_ID=S8R-4H
SESSION_START_UTC=2026-10-08T06:02:32Z
AUDITOR_UID=994
ROOT_UNIFIED_BS_ENTRYPOINT_DIRECT_WRITE=YES
ROOT_SIGNAL_DEV_ENTRYPOINT_REPLACE_VIA_PARENT=YES
SOURCE_PY_COUNT=471
AUDITOR_WRITABLE_SOURCE_PY=433
NAMED_ACL_WRITE_PRINCIPALS=sentinelx,svpsa-agent
BOTH_UNITS_USER=root
BOTH_UNITS_PROTECTSYSTEM=no
S8R4H_ACL_TESTS=8_PASS_0_FAIL
PREVIOUS_TRUST_TESTS=10_PASS_0_FAIL
COMBINED_ISOLATED_PYTEST=18_PASS_0_FAIL
IMMUTABLE_RELEASE=DESIGN_ONLY_NOT_INSTALLED
RUNTIME_MUTATION=NO
RUNTIME_ROOT_SECRET_READ=NO
CUTOVER=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4I_RELEASE_PATH_COMPATIBILITY_AND_OPERATOR_ROOT_ACL_ATTESTATION
```

**Decision:** Do not do blanket root `chown/chmod/setfacl` on the active runtime. Next work must review exact-source release migration and writer paths before root-authorized, reversible change. S8R-5 remains hard BLOCKED regardless of 203/203 S2–S7 tests, 26/26 prior admission tests or matching FAST entrypoint env.


#### S8R-4H terminal receipt — 06:08:29Z

Final VPS read-only SentinelX receipt `2026-10-08T06:08:29Z`: source SHA remains `851e6ed825f59e2dd470e81956a220a84fe9269d`, both systemd timers `active`, and obsolete cutover guard `S8_CUTOVER_BLOCKED` still present. Observed session interval **06:02:32–06:08:29Z = 5m57s**, within 20 minutes. S8R-4H completed only ACL forensic, source-trust read-only auditor (8/8 genuine pytest PASS), prior trust regression (10/10 PASS), and a Git-only immutable release plan. Root `.env` was never read or logged. `/opt/bottrade-spot` was **not** created; no `chmod`, `chown`, `setfacl`, systemd change, restart, PAPER, Telegram, BE or Binance order. **Definitive security status** `BLOCKED_NO_DEPLOY_ACL_AND_SOURCE_TRUST`; **next S8R-4I** only for further read-only release path compatibility/approved root ACL metadata, never automatic S8R-5.


### S8R-4I checkpoint — 2026-10-08 06:19 UTC

**Scope:** one bounded (<=20 min) read-only source compatibility session. Root-code boundary from S8R-4H is still broken; **no immutable release was built** and no production file/service/env/ACL/order action was performed. At `2026-10-08T06:19:53Z`, SentinelX UID 994 saw runtime SHA `851e6ed825f59e2dd470e81956a220a84fe9269d`, two timers active, Git preparation `19428752c9bc23ba4de57a9330b7a57b1c46fa4e` clean and old cutover guard `S8_CUTOVER_BLOCKED` present.

**Source-level discovery:** checking **exact Git merged #942** in a disposable archive shows that simply changing systemd ExecStart to `/opt/bottrade-spot/releases/<SHA>/app` is unsafe: Signal Dev `scripts/spot_v4_canonical_signal_dev_paper_v1.py:18–23` forcibly prepends the mutable old `APP_ROOT` to `sys.path`; Fresh Rotation `spot_v4_bs_fresh_rotation_refresh_v1.py:17–25` pins two code paths and an interpreter under old runtime; Pure Discovery has hardcoded `DEFAULT_APP_ROOT`; several sidecars dynamically resolve subprocess targets and/or external pinned worktrees. These are supported direct source findings, **not** live execution evidence. Legacy `research`, `/mnt/bottrade-data` and root-owned `.env` paths are state/market/credential references requiring separate classification, **not** to be blindly rewritten.

**Git additions in DRAFT PR #988:** `scripts/spot_v4_s8_release_path_compatibility_readonly_v1.py` (new `0eb87e87d8948a6ffeba364303cb82700c441d38`, hotspot repair `5fec95f778ce6c9d900b146f50e551e1efd6ebd2`) and `tests/test_spot_v4_s8_release_path_compatibility_readonly_v1.py` (new `e92a98365ded7c00e2d53aba30a81628afbe5a3d`, hotspot test `fea3234d82dd8200e31abfe373a45969d0d54809`). Scanner uses AST/file reads only, does not import modules/execute subprocesses, always reports `BLOCKED_RELEASE_PATH_COMPATIBILITY_NO_DEPLOY` and returns exit code 4. `hotpath_findings` separates curated active-entrypoint/call-chain references from broad historical/replay counts.

**Verification:** exact branch source/tests fetched from Git and genuine isolated `pytest` executed on SentinelX in automatically removed temporary venv: **9 PASS, 0 FAIL**. Exact #942 source: 500 Python files; 11 legacy mutable-app literals; one old interpreter lookup; 160 runtime-root references; 141 `sys.path` mutation call sites; 69 dynamic subprocess/import sites; 22 writable-staging literal refs. Rolled-back runtime separately: 471 Python files; 12 mutable-app literals; one old interpreter lookup; 161 runtime-root refs; 125 `sys.path` mutation sites; 62 dynamic sites; two writable staging refs. **These are AST occurrences across entire trees, not proven active call frequency.** Documented detailed path inventory and root ACL migration plan in `docs/plans/SPOT_V4_S8_IMMUTABLE_RELEASE_AND_ACL_REMEDIATION_20261008.md` updated in commit `5efd1f4309a154463e58c6fa1050ce71d243444d`.

```text
SESSION_ID=S8R-4I
SESSION_START_UTC=2026-10-08T06:19:53Z
METHOD=READ_ONLY_GIT_EXACT_ARCHIVE_AND_SENTINELX_AST
SOURCE_PR942_EXACT=0e964f822a0e43780b243b5b06d51778a0139f5d
ROLLEDBACK_RUNTIME_SOURCE=851e6ed825f59e2dd470e81956a220a84fe9269d
PYTEST_ISOLATED=9_PASS_0_FAIL
EXACT_942_SOURCE_AST_FILES=500
EXACT_942_LEGACY_MUTABLE_APP_LOOKUPS=11
EXACT_942_LEGACY_INTERPRETER_LOOKUPS=1
OLD_CODE_ROOT_FALLBACK=CONFIRMED_IN_SOURCE
ALL_SUBPROCESS_TARGETS_RELEASE_LOCAL=NOT_PROVEN
ROOT_ACL_TRUST_BOUNDARY=CURRENTLY_FAIL
SERVICE_RUNTIME_SOURCE_MUTATION=NO
CUTOVER=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4J_TRUSTED_CODE_ROOT_RESOLUTION_CONTRACT
```

**Do not merge a purported immutable runtime cutover just by editing systemd paths.** Next bounded work should build/test a pure code-root resolution contract in Git, not activate it, followed by separate root-authorized integration preflight. S8R-5 still blocked on nonroot-writable privileged source, reviewed PR, exact SHA/rollback, natural actionable episode→Generation→PAPER proof and exchange-order boundary.


#### S8R-4I terminal receipt — 06:25:19Z

At `2026-10-08T06:25:19Z`, SentinelX reaffirmed active runtime `SOURCE_GIT_SHA=851e6ed825f59e2dd470e81956a220a84fe9269d`, Unified BS and Signal Dev timers both `active`, and the legacy S8 cutover guard `S8_CUTOVER_BLOCKED` present. Session `06:19:53–06:25:19Z = 5m26s`, within 20-minute cap. Current immutable release `/opt/bottrade-spot` **not installed**; migration notes and static scanner stay confined to draft PR #988. No root command, no permission/ACL/service changes, no source deploy or state mutations, no Telegram/BE/Binance order actions. **S8R-5 remains BLOCKED**; S8R-4J is a separate potential design-only bounded session, not automatic activation.


### S8R-4J checkpoint — 2026-10-08 07:05 UTC

**Single-session scope:** pure Git-branch contract creation and ephemeral SentinelX test, **maximum 20 minutes**. At `2026-10-08T07:05:04Z` nonroot SentinelX UID 994 saw active global SHA `851e6ed825f59e2dd470e81956a220a84fe9269d`, Git preparation checkout `19428752c9bc23ba4de57a9330b7a57b1c46fa4e` clean, two systemd timers `active`, and old cutover guard `S8_CUTOVER_BLOCKED` still present.

Added to draft PR #988 only:
- `scripts/spot_v4_s8_code_root_paths_v1.py`, commit `45144c572f1a16d6eabcb32f313e33c3189acbdc`: a **pure candidate path contract** requiring 40-character lowercase exact SHA and `trusted_code_root=release_base/<SHA>/app`. Explicit `code` namespace restricted to `scripts/` and `screener_v33/`, allowed code extensions `.py/.sh/.so`, and separate `state` namespace limited to `research/`, `state/`, `logs/`. Rejects overlapping declared roots, invalid absolute/relative path syntax, traversal, symlink ancestors for code and lookup escapes. Returns `ready=False` unconditionally.
- `tests/test_spot_v4_s8_code_root_paths_v1.py`, commit `00cb04552bda1b7421ed59db7c8da4aefdd7cd57`: exact SHA, code/state namespace, invalid SHA, root collision, unsafe suffix, existing symlink and fail-closed candidate.
- **Genuine targeted pytest** on exact PR #988 source/test blobs under disposable SentinelX `/tmp` venv: **19 passed / 0 failed** in 0.06s at `2026-10-08T07:07:34Z`; includes S8R-4J new pure contract and unchanged S8R-4I auditor regression. No host package install or runtime writes. A subsequent hardening attempt for state-root alias and inherited Python environment was blocked by the connector tool and **did NOT land**; leave those concerns **NOT_ATTESTED**, not falsely PASS.

**Strict limitations:** No real immutable release created under `/opt`; no branch code imported by active Signal Dev or Unified BS. The merged #942 source still contains hardcoded mutable old `APP_ROOT`, scanner/client and interpreter fallbacks. Candidate lexical path planning does **not** prove root ownership, ACL source trust, namespace/mount behavior, executable interpreter and `site-packages`, dynamic subprocess behavior, inherited `PYTHONPATH` / shell imports, or the lack of physical symlink aliases across roots. **Do not claim code-origin remediation or runtime PAPER success.** Operator approval, reviewed PR/merge, exact-SHA backup/rollback, no-LIVE-order evidence, and natural actionable Sonar request→fresh Generation→READY→PAPER all remain required.

**Detailed design record:** `docs/plans/SPOT_V4_S8_IMMUTABLE_RELEASE_AND_ACL_REMEDIATION_20261008.md` updated with section 6 (commit `447bfac2752ed5dcd40a289c987abdd770a17f36`). Full integrated candidate test should be a separate S8R-4K session, not an automatic cutover.

```text
SESSION_ID=S8R-4J
SESSION_START_UTC=2026-10-08T07:05:04Z
MODE=GIT_BRANCH_ONLY_SANDBOX
NEW_CODE_ROOT_POLICY=CREATED_NOT_WIRED
NEW_CONTRACT_DEPLOYMENT_AUTHORIZED=FALSE
EXACT_SHA_REQUIRED=TRUE
CODE_DATA_NAMESPACES_SEPARATE=TRUE
TESTS_NEW_PLUS_PRIOR_GENUINE_PYTEST=19_PASS_0_FAIL
ROOT_SOURCE_ACL_ATTESTED=NO
EXCHANGE_LIVE_ORDER_CAPABILITY=NOT_ATTESTED
NATURAL_SONAR_ACTIONABLE_CONSUMPTION=NOT_PROVEN
RUNTIME_CHANGE=NO
PR988_MERGED=NO
S8R5_CUTOVER=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4K_ISOLATED_HOTPATH_CODE_ORIGIN_NEGATIVE_FIXTURES
```


#### S8R-4J terminal receipt — 07:10:05 UTC

Read-only SentinelX terminal check at `2026-10-08T07:10:05Z` verified runtime source `851e6ed825f59e2dd470e81956a220a84fe9269d` unchanged, both normal timers active, and old S8 cutover `S8_CUTOVER_BLOCKED`. Session **07:05:04–07:10:05 UTC = 5m01s**, within the user's maximum 20-minute window. Git changes are draft-only; no installation under `/opt`, root operation, permission/ACL/ENV change, service restart, runtime writer, READY/PAPER/Telegram/BE/LIVE action, or Binance order. `S8R4J_COMPLETED=YES`; `S8R4K` potential next design-only session. **S8R-5 remains BLOCKED.**


### S8R-4K checkpoint — 2026-10-08 07:44 UTC

**Session objective:** verify old-runtime import fallback using negative fixtures and exact merged #942 source, not activate S8. SentinelX nonroot read-only start receipt `2026-10-08T07:44:05Z`: active SOURCE_GIT_SHA `851e6ed825f59e2dd470e81956a220a84fe9269d`, Git preparation checkout `19428752c9bc23ba4de57a9330b7a57b1c46fa4e` clean, both timers active, old S8 cutover `S8_CUTOVER_BLOCKED`.

**Git-only implementation:**
- `scripts/spot_v4_s8_candidate_import_origin_probe_v1.py` commit `3868128ced0a29da26c06d8fb8143ceb84e9eb79` plus synthetic negative tests `tests/test_spot_v4_s8_candidate_import_origin_probe_v1.py` commit `26eeff8d56ecae98eb6d39a9cd20b30c42246ed8`. Passive `importlib.machinery.PathFinder.find_spec` inspector for `screener_v33`/client specs only. It never imports/executes target package and **never approves deployment**.
- `tests/test_spot_v4_s8_code_root_paths_v1.py` new symlink-alias and state-link tests `050902cd3bfeebf93a99611150097d5106d3adaa`; `scripts/spot_v4_s8_code_root_paths_v1.py` added resolved code/state root alias block `9e1c9eadd98777420356dcec319258431fb53e0a`.
- Exact merged #942 `screener_v33` archived into disposable `/tmp`, and the unchanged rolled-back runtime app used as an alternate **search path only**, no code import/exec. `[legacy, release]` resolves client to OLD `.../app/screener_v33/client.py` and blocks; `[release, legacy]` finds release client but blocks residual old mutable path; `[release]` resolves release origin but still `deployment_authorized=false` because root ACL, interpreter/dependencies/hooks, downstream subprocess and business-cycle safety are NOT attested. This directly supports the known hardcoded `APP_ROOT` import-priority risk in #942 Signal Dev.
- **Genuine isolated pytest:** six exact branch blobs (three source/test pairs) copied into temporary SentinelX virtual environment. `30 passed, 0 failed` at `07:47:57Z`, including 9 prior S8R-4I compatibility regression cases. Synthetic fixture source never executed actual trading modules. All files cleaned from `/tmp`.
- Detailed root-code design record extended in `docs/plans/SPOT_V4_S8_IMMUTABLE_RELEASE_AND_ACL_REMEDIATION_20261008.md`, section 7 (commit `15844e2a2ee77ae1cddf1838a545ac3cc8a95344`).

**Nonclaims/remaining blockers:** This is not a migration. No `/opt` release installed, no Signal Dev or Unified BS wiring changed, no root env/ACL/unit modification, no PAPER/Telegram/BE/LIVE activity, no Binance order, and no natural actionable Sonar request→fresh Generation consumption proven. `PathFinder` search origins are not full import capability, runtime process state or source ownership proof; interpreter/site-packages/`.pth` hooks and Micro Sonar external worktree not attested. PR #988 remains DRAFT; S8R-5 **hard BLOCKED**. Next bounded session may be **S8R-4L candidate hotpath opt-in design** under exact Git + isolated tests only.

```text
SESSION_ID=S8R-4K
START_UTC=2026-10-08T07:44:05Z
SOURCE_SHA_PR942=0e964f822a0e43780b243b5b06d51778a0139f5d
RUNTIME_SHA=851e6ed825f59e2dd470e81956a220a84fe9269d
LEGACY_FIRST_IMPORT_ORIGIN=OLD_RUNTIME_AND_BLOCKED
RELEASE_FIRST_WITH_LEGACY_PRESENT=BLOCKED
RELEASE_ONLY_IMPORT_ORIGIN=RELEASE_BUT_NO_DEPLOY
CANDIDATE_SYMLINK_CODE_STATE_ALIAS=BLOCKED
REAL_ISOLATED_PYTEST=30_PASS_0_FAIL
RUNTIME_CODE_MUTATION=NO
ROOT_ACTION=NO
SERVICE_RESTART=NO
PAPER_TELEGRAM_BE_LIVE_MUTATION=NO
PR988_MERGED=NO
S8_CUTOVER=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4L_CANDIDATE_HOTPATH_OPT_IN_DESIGN
```


#### S8R-4K terminal receipt — 07:50:10 UTC

Final SentinelX read-only receipt `2026-10-08T07:50:10Z`: SOURCE_GIT_SHA still `851e6ed825f59e2dd470e81956a220a84fe9269d`, both systemd timers `active`, old S8 cutover guard `S8_CUTOVER_BLOCKED`. Observed session **07:44:05–07:50:10 UTC = 6m05s**, within max 20 minutes. All tests under disposable `/tmp`; Git artifacts only in draft PR #988. No actual executable module imported from production, no root/ACL/env change, no service restart, no runtime/source overlay, no PAPER/Telegram/BE/LIVE order, no natural actionable event claim. Immutable `/opt` release not installed, root code integrity still blocked. Next S8R-4L is a separate candidate-only review session, **not an authorized S8R-5**.


### S8R-4L checkpoint — 2026-10-08 08:04 UTC

**One bounded candidate-only session, no runtime mutation.** At 08:04:15Z SentinelX UID 994 observed active rollback `SOURCE_GIT_SHA=851e6ed825f59e2dd470e81956a220a84fe9269d`, prep checkout `19428752c9bc23ba4de57a9330b7a57b1c46fa4e` clean, and Unified BS plus Signal Dev timers both active. Both S8 old cutover and S8R-5 remain **BLOCKED**; no root action/ACL/systemd/restart/PAPER/Telegram/BE/Binance order.

**Git branch-only S8R-4L changes** (all on DRAFT PR #988, not in production):
- New pure opt-in helper `scripts/spot_v4_s8_hotpath_opt_in_v1.py` at `7ec63cf465faabeee208f84e5cdfbfabf1550970`, symlink check `8d96ce9ed04508a5f811e920b3564adcbcf691e8`. Disabled absent `SPOT_V4_S8_TRUSTED_CODE_ROOT`, candidate requires SHA-based release root and rejects old code paths/import caches/scanner overrides/interpreter under mutable runtime.
- Signal Dev `scripts/spot_v4_canonical_signal_dev_paper_v1.py` opt-in source root and separate `MUTABLE_RUNTIME_ROOT`: commit `7c9c76882d4ac218579eee15941a805b84c3a1c2`; avoids sourcing ACL-writable legacy `app/.env` when candidate enabled in `59db9d1940b3178fda171dbd9a3347db4b960c5e`. Legacy path behavior remains default. Five sidecar runtime-root assignments use independent mutable state root, so script paths remain under candidate code root.
- Fresh Rotation `scripts/spot_v4_bs_fresh_rotation_refresh_v1.py` candidate scanner/client/explicit Python source guard and child `PYTHONPATH` `00b94728c0321408e04ca2187b94d43091bddf4f`. A legacy scanner/client passed during opt-in is rejected **before blob read, state writer and runner**.
- Negative tests `tests/test_spot_v4_s8_hotpath_opt_in_v1.py` `026f0ddc75ee39239fbe44044ea1e9bdc609bcac`. No activation wiring in systemd or active VPS; if this branch ever merges, opt-in remains absent unless explicitly controlled and independently approved.

**Evidence and limitations:**
- `27/27` isolated genuine `pytest` PASS across new helper + S8R-4J code root contract; AST parse changed scripts PASS. Exact branch Git blobs in temporary `/tmp`, no host package mutations (08:09:58Z).
- Baseline first test harness incomplete (missing scanner/scheduler fixture files; a manual-driver test treated as ordinary pytest fixtures). Corrected harness copied exact #942 fixtures/source into disposable archive, patched **only its sandbox copy** of `_LEGACY_APP_ROOT` to avoid importing production app: Fresh Rotation `6/6` genuine pytest PASS; Signal Dev manual `run_all()` `24/24` PASS (08:13:29Z). These prove baseline behavior in a path-isolated fixture; not full repository regression and not byte-identical production import environment.
- Candidate-only import fixture built `/tmp/releases/<SHA>/app` from exact #942 `screener_v33` + branch scripts. Signal Dev import (no `main`/cycle) and Fresh Rotation import selected candidate code, independent mutable data, and candidate `PYTHONPATH`. Negative old scanner override blocked with no state write/runner (08:15:14Z). Full transitive imports, Python interpreter/venv permissions/third-party dependencies/implicit hooks, external sidecars, root source ACL, cross-system state and natural admission remain **NOT ATTESTED**.
- No `/opt` release has been installed. No actual root process or S8 code path was restarted or activated. `PAPER`, Telegram, BE and LIVE behavior remains unchanged.

**Detailed design/receipts** appended to `docs/plans/SPOT_V4_S8_IMMUTABLE_RELEASE_AND_ACL_REMEDIATION_20261008.md` section 8 in commit `da73240fa5a96fa7db0e7f9f7e2add6ec8f3599f`.

```text
SESSION_ID=S8R-4L
SESSION_START_UTC=2026-10-08T08:04:15Z
OPERATOR_ROOT_SOURCE_ACL=STILL_BLOCKED_FROM_S8R4H
PR988_CANDIDATE_OPT_IN=GIT_ONLY_UNSET_ON_RUNTIME
SIGNAL_DEV_CODE_STATE_SPLIT=CANDIDATE_ONLY
FRESH_ROTATION_SCANNER_CLIENT_INTERPRETER_GUARD=CANDIDATE_ONLY
NEW_HELPER_PLUS_CONTRACT_TESTS=27_PASS_0_FAIL
LEGACY_FRESH_ROTATION_REGRESSION=6_PASS_0_FAIL
LEGACY_SIGNAL_DEV_MANUAL_DRIVER=24_PASS_0_FAIL
DISPOSABLE_CANDIDATE_IMPORT=PASS_NO_MAIN_NO_CYCLE
NEGATIVE_OLD_SCANNER=BLOCKED_BEFORE_WRITER
FULL_CODE_ORIGIN_ATTESTATION=NOT_DONE
RUNTIME_DEPLOY=NO
PR988_MERGED=NO
NATURAL_ACTIONABLE_ADMISSION=NOT_PROVEN
CUTOVER=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4M_INTERPRETER_DEPENDENCY_AND_IMPORT_HOOK_PROVENANCE
```


#### S8R-4L terminal receipt — 08:18:48 UTC

Final SentinelX read-only evidence `2026-10-08T08:18:48Z`: runtime still `SOURCE_GIT_SHA=851e6ed825f59e2dd470e81956a220a84fe9269d`; Unified BS and Signal Dev timers `active`; legacy S8 cutover guard `S8_CUTOVER_BLOCKED` present. S8R-4L session ran **08:04:15–08:18:48 UTC = 14m33s**, inside strict 20-minute limit including Git tests and checkpoints. **The branch changes are NOT deployed**; no `/opt` release installed, no root privilege actions, ACL/systemd changes, source overlay, restart, PAPER/READY/Telegram/BE/LIVE calls or exchange-order submission. Targeted sandbox regressions and candidate-only startup import were verified as recorded above. **S8R-5 stays BLOCKED**; next S8R-4M must independently attest interpreter/site-packages/import hooks and imported helper origins before root-controlled exact-SHA release review.


### S8R-4M checkpoint — 2026-10-08 08:24 UTC

**Read-only start:** `2026-10-08T08:24:51Z` SentinelX UID 994, Git prep checkout `19428752c9bc23ba4de57a9330b7a57b1c46fa4e` clean, active runtime `SOURCE_GIT_SHA=851e6ed825f59e2dd470e81956a220a84fe9269d`; Unified BS and Signal Dev timers both active. S8R-5 and old blocked cutover were not invoked. Scope Git branch PR #988 and ephemeral `/tmp` tests only.

**Confirmed and patched three opt-in provenance gaps** (DRAFT PR #988, NOT active production):
1. Inherited child `PYTHON*` / `LD_PRELOAD`, `LD_LIBRARY_PATH`, shell-env import injection could persist from parent despite S8R-4L setting `PYTHONPATH`. `candidate_child_environment` strips those risky vars and pins exact release `PYTHONPATH`, user site off, no bytecode. Helper `de86b50e`; Fresh Rotation integration `60b84dcf`; Signal Dev subprocess integrations `a5c94383` + last uncovered child `043b992a`.
2. **Important newly discovered executable old-code fallback:** merged #942 `scripts/spot_v4_bs_fresh_rotation_top10_v1.py` sets legacy `DEFAULT_SPOT_ROOT`, then its `_load_spot_runtime` does `sys.path.insert(0, spot_root)` when importing `screener_v33`. Merely pinning scanner script/client SHA in S8R-4L did not prevent that implicit fallback. Fixed in opt-in Fresh Rotation wrapper `c5c0b5a9`: explicit `--spot-root <exact_release_app>` passed to scanner. Legacy mode argv is unchanged. Test `aeb15f92` checks the mocked invocation arguments + sanitized env.
3. Python interpreter's own `site-packages`/`.pth`, `sitecustomize` and venv path were never audited. Added read-only `scripts/spot_v4_s8_python_startup_audit_readonly_v1.py` `dfd5e1c5`; tests `6971bae3` + `6f34e98b`. The source-only checker does not invoke inspected interpreter/import hooks or reveal env values, and always sets `deployment_authorized=false`. Actual VPS metadata `08:30:43Z`: `.venv/bin/python` symlink → root-owned `/usr/bin/python3.14`, yet logical venv/site-packages reside in mutable runtime, so `INTERPRETER_UNDER_MUTABLE_RUNTIME` and `SITE_PACKAGES_UNDER_MUTABLE_RUNTIME` remain **BLOCKED**. `app/.env` owner UID994 writable, contents **NOT READ**; candidate-only environment bootstrapping already skips this app env, but default runtime remains unchanged.

**Genuine isolated test evidence:** **39/39** targeted pytest on exact new branch source blobs (candidate helper + Python startup scanner + opt-in regression; mock child runner, no live child scanner) at `08:34:46Z`. Existing default path preserved: exact merged #942 source fixtures under `/tmp`, single **sandbox-only** legacy `APP_ROOT` redirect to avoid accidental live-import; Fresh Rotation **6/6** native pytest and Signal Dev **24/24** manual driver PASS at `08:35:41Z`. No full repository test run or runtime deployment claimed.

**Relevant external specs verified:** Python `site` `.pth` executable import behavior https://docs.python.org/3/library/site.html ; Python `-I` isolated mode and Python env semantics https://docs.python.org/3/using/cmdline.html ; Binance Spot order endpoint `POST /api/v3/order` remains BE scope and NO order call was made https://developers.binance.com/en/docs/products/spot/rest-api . `PYTHONNOUSERSITE` does not guarantee absence of interpreter/site-package hooks or mutable shared libraries; root ownership/ACL, external Micro Sonar worktree, root environment provenance and site-package contents still need an independent no-LIVE-order capability audit.

**Git detailed plan and evidence:** `docs/plans/SPOT_V4_S8_IMMUTABLE_RELEASE_AND_ACL_REMEDIATION_20261008.md` section 9, commit `77a06f9011e906bb7a1744fedda837e135b042ef`.

```text
SESSION_ID=S8R-4M
START_UTC=2026-10-08T08:24:51Z
MODE=GIT_BRANCH_ONLY_SENTINELX_NONROOT_ISOLATED_SANDBOX
NEW_REMEDIATION=PYTHON_CHILD_ENV_SCRUB_AND_FRESH_ROTATION_SPOT_ROOT_PIN
EXACT_PR942_SCANNER_OLD_SPOT_ROOT_FALLBACK=CONFIRMED_SOURCE_AND_FIXED_CANDIDATE
TARGETED_REAL_PYTEST=39_PASS_0_FAIL
DEFAULT_FRESH_ROTATION_REAL_PYTEST=6_PASS_0_FAIL
DEFAULT_SIGNAL_DEV_MANUAL_TEST_DRIVER=24_PASS_0_FAIL
ROOT_RUNTIME_CODE_ACL_UNSAFE=STILL_BLOCKED
INTERPRETER_VENV_TRUST=NOT_ATTESTED
MICRO_SONAR_TRANSITIVE_ORIGIN=NOT_ATTESTED
NATURAL_ACTIONABLE_GENERATION_PAPER=NOT_PROVEN
PR988_STATUS=DRAFT
RUNTIME_DEPLOY=NO
ROOT_ENV_OR_ACL_MUTATION=NO
TELEGRAM_BE_LIVE_ORDER=NO
CUTOVER=BLOCKED_NO_DEPLOY
NEXT_SAFE_SESSION=S8R-4N_MICRO_SONAR_AND_INTERPRETER_ORIGIN_TRUST
```

**Decision:** S8R-5 remains blocked. Do not chmod/chown root service source or alter `.env` during an unsupervised phase; require a separate root-controlled reviewed immutable release with rollback and independent causal paper acceptance. No root command was needed for the read-only scope of S8R-4M.


#### S8R-4M terminal receipt — 08:38:26 UTC

Final SentinelX read-only receipt `2026-10-08T08:38:26Z`: global runtime source still `851e6ed825f59e2dd470e81956a220a84fe9269d`, Unified BS timer `active`, Signal Dev timer `active`, legacy `S8_CUTOVER_BLOCKED` present, and `/opt/bottrade-spot` release path absent. Wall-clock **08:24:51–08:38:26 UTC = 13m35s**, under user's 20-minute maximum. No production code or ACL changed, no unit reload/restart, no root or service environment modifications, no PAPER/READY/Telegram/BE/Binance order actions. S8R-4M ended with **39 isolated pytest + 6 baseline Fresh Rotation pytest + 24 manual Signal Dev contract assertions PASS**, rooted sandbox import redirect to prevent active app import; not a full repository test run. **S8R-5 remains BLOCKED**. Next safe bounded stage `S8R-4N` is an external sidecar/interpreter provenance review, with separate operator-approved immutable release planning; do not roll S8R-5 automatically.


### S8R-4N checkpoint — 2026-10-08 08:56 UTC

**Plan 1 provenance/security session** under 20-minute cap; no approval for any paper cutover. At start `2026-10-08T08:56:59Z`, SentinelX UID994 observed active runtime source SHA `851e6ed825f59e2dd470e81956a220a84fe9269d`, Git prep `19428752c9bc23ba4de57a9330b7a57b1c46fa4e` clean, two Spot V4 timers active, old cutover `S8_CUTOVER_BLOCKED`.

**Read-only findings:** Detached Micro Sonar worktree `/home/sentinelx-bot-worktrees/micro-sonar-runtime-v1` HEAD exact `994abf0419d26959135771616f858107d65877b7`, `git status --porcelain` empty; matching expected SHA in candidate Signal Dev. **Nevertheless UID994 can write/replace runner file, `scripts`, `screener_v33`, and ancestor**, while Signal Dev's current service identity is root. Static Git parity cannot secure future imports/execution of that code. This is a **hard privilege boundary risk**; no exploit allegation. Current `.venv` root-owned 0755 and site-packages root-owned 0755; `pyvenv.cfg` root-owned 0644 declares `include-system-site-packages=false`; zero `.pth` in that observed directory. Interpreter/dependency/full dynamic capability **not attested**.

**Branch-only patch:** candidate S8 opt-in `_run_micro_sonar_sidecar()` now emits `SKIP_S8_EXTERNAL_MICRO_SONAR_SOURCE_UNTRUSTED` before any external runner check or subprocess; decision/order/READY/PAPER effects NONE. Commit `c2b17b08dbb5189a43f0b7523ff20e2ce8f76a16`, five genuine AST function checks in `tests/test_spot_v4_s8_micro_sonar_external_trust_gate_v1.py` `d1483e5254012054fb71415e7dbac1473b6d4b17`. Default legacy behavior **unchanged**. Crucial: existing Signal Dev only runs minute FAST-strength ingress on Micro Sonar PASS, so candidate Micro Sonar skip also **skips** that ingress (`SKIP_MICRO_NOT_PASS`). Do **not** deploy candidate Signal Dev and claim natural S8 collection works.

**Test receipts:** exact branch source copied to isolated SentinelX `/tmp`; **44/44 PASS** across four targeted real pytest suites at `2026-10-08T09:02:13Z`. Default-mode safety regressions with test-only Signal Dev APP_ROOT redirect: Fresh Rotation `6/6` real pytest and Signal Dev `24/24` manual driver PASS `2026-10-08T09:03:29Z`. No real order/Telegram/runner call; no full repo regression claimed.

**Plan 2 decision:** S8 shadow should operate as an **independent nonroot, read-only observer** over timely, causally tagged approved production snapshots, with isolated output namespace and explicit `WAIT/NOT_PROVEN` when no actionable natural event. Do not activate root candidate Signal Dev or its dependent minute ingress. No `/opt` release installed; root code ACL remains unsafe, separate immutable release is still mandatory for eventual PAPER production. Nonroot shadow design/tests and real forward observations are separate acceptance gates. Detailed record in `docs/plans/SPOT_V4_S8_IMMUTABLE_RELEASE_AND_ACL_REMEDIATION_20261008.md` section 10, commit `d63ef0c3bad84dea0386f9a06fed40ce8bf68249`.

```text
SESSION_ID=S8R-4N
SESSION_START_UTC=2026-10-08T08:56:59Z
ROLE=PLAN_1_PROVENANCE_FOR_NONROOT_SHADOW
MICRO_SONAR_SHA=994abf0419d26959135771616f858107d65877b7
MICRO_SONAR_WORKTREE_CLEAN=YES
MICRO_SONAR_EXECUTABLE_WRITABLE_BY_UID994=YES
ROOT_SIGNAL_DEV_MICRO_BOUNDARY=FAIL
S8_CANDIDATE_MICRO=SKIP_UNTRUSTED_SOURCE
S8_CANDIDATE_FAST_MINUTE_AFTER_MICRO_SKIP=SKIP_MICRO_NOT_PASS
PYTEST_TARGETED=44_PASS_0_FAIL
PYTEST_LEGACY_FRESH_ROTATION=6_PASS_0_FAIL
MANUAL_LEGACY_SIGNAL_DEV=24_PASS_0_FAIL
ROOTLESS_SHADOW_SAFE_DESIGN=SEPARATE_NONROOT_READONLY
S8_SHADOW_DEPLOYED=NO
ROOT_ACL_MIGRATION=NO
PAPER_PRODUCTION_CUTOVER=BLOCKED
NEXT_SAFE_SESSION=S8R-4O_ROOTLESS_SHADOW_OBSERVER_PACKET
```


### S8R-4N — 2026-10-08 Plan 1 shadow prerequisite

At 09:14 UTC active runtime remains rollback SHA `851e6ed825f59e2dd470e81956a220a84fe9269d`; BS/Signal Dev timers active. S8R-4N **nonroot, no deploy** audited actual external Micro Sonar worktree at `/home/sentinelx-bot-worktrees/micro-sonar-runtime-v1`. Git HEAD `994abf0419d26959135771616f858107d65877b7`, clean worktree and observer blob match PASS. However root service invokes a sidecar source directory, scripts directory and observer file owned by nonroot UID994 and writable or replaceable by that same account. Static SHA parity **cannot establish immutable executable trust**. Current sidecar/worktree also has group/other write permission. Detailed evidence in `docs/plans/SPOT_V4_S8_IMMUTABLE_RELEASE_AND_ACL_REMEDIATION_20261008.md` section 10, Git commit `a5df206ddbd71a7d31e3c0ece1f0cb71c9a3b8bb`.

New Git-only `scripts/spot_v4_s8_micro_sonar_provenance_readonly_v1.py` + six negative tests, commits `5b0f22e3ee4ec61399cfa86873a38799fbf11d24`, `f3034fc36d9d3437e89451444f73c7792e2e976c`. Genuine isolated pytest on SentinelX `/tmp`: **6/6 PASS** at `09:16:25 UTC`. Real passive check: Git SHA, worktree clean, observer blob parity PASS but `BLOCKED_NO_DEPLOY` for nonroot writable observer/parents. No live service, env, ACL, source, order, PAPER, Telegram or BE mutation. **Plan 1 remains IN_PROGRESS**, not fully completed: interpreter/site-packages and transitive observer output boundary remain unverified. Next safe session continue S8R-4N or move to narrowly-scoped Plan 1 continuation; S8 Shadow is NOT deployed, S8R-5 remains blocked.

## 2026-10-10 — Non-duplicate engineering checkpoint: pinned 10-file S8 source package (candidate-only)

**Authority:** Follow the existing four-session scope-lock in Draft PR #988, not a new phase or strategy. This section records *new* release-preparation output only. Historical Oct 1–10 FAST/Sonar/READY/PAPER admission counts, the Oct 6 Qualification cutover, ADX/AI/MEME and BAT/ZK/MAGIC/KAIA cases, and the Oct 8 S8 rollback/ACL forensics are already documented. **Do not run those audits again.** The Oct 6 pre/post causal replay still lacks its complete exact-time Qualification Evidence packet; using Oct 10 market inputs as a substitute would not be valid independent proof. A proposed Oct 10-current-state replay was deliberately **not** executed as Oct 6 evidence.

**NEW PRODUCT:** a static source package of *exactly the 10 existing source targets* listed by the reviewed PR #942 S8 cutover, independently materialized via `git archive` from merged SHA `0e964f822a0e43780b243b5b06d51778a0139f5d`, with a separate 10-row Git-blob + file SHA256 `candidate_manifest.json`. Byte/commit identity of each target matches current main `1b589bf4b06f613958e9875bc47627138b9cc4e6`: **10/10 PASS**. Python syntax compile PASS. No service entrypoint, `.env`, secrets, output state, external Micro Sonar, BE component or executable artifact was added. This is **new staging/package evidence**, not a second code regression or production cutover.

```text
EXISTING_SECTOR                 = SONAR_ACTIONABLE_TO_CANONICAL_GENERATION_S8
EXISTING_PR                     = #988_DRAFT
MERGED_942_SOURCE_SHA           = 0e964f822a0e43780b243b5b06d51778a0139f5d
MAIN_SOURCE_SHA                 = 1b589bf4b06f613958e9875bc47627138b9cc4e6
ALLOWLIST_RUNTIME_FILES         = 10
ALLOWLIST_SOURCE_BLOB_PARITY    = 10_OF_10_PASS
PACKAGE_DIR_ON_VPS             = /mnt/spot/ext/tmp/spot-live-ui-p6-admission-audit-20261010/s8_minimal_candidate_0e964f82/
PACKAGE_FILE                   = ten-component-source.tar
PACKAGE_SHA256                 = 0c3e07280d95929cd204a9b15da0004e899816b8c7b0ebdaa748218674a698cc
MANIFEST_FILE                  = candidate_manifest.json
MANIFEST_SHA256                = 04a71dd50ff771456c1dad3674ad7375f538c3d6879d22b1994e3df3d537dc4b
PRODUCTION_RUNTIME_MUTATION    = NO
SOURCE_DEPLOYED                = NO
ROOT_OPERATIONS                = NO
GITHUB_ACTIONS                 = SKIP_CI_NO_BILLABLE_WORKFLOW_REQUESTED
PR988_55_FILE_DIFF_REDUCED     = NO_NOT_YET
PR988_MERGE                    = NO
FINAL                           = PASS_SOURCE_PACKAGE_ONLY_DEPLOY_BLOCKED
```

The 10-file list in that receipt is **not an assertion that 10 files alone form a complete secure executable release**. The package has no separately root-owned immutable code root, service-equivalent interpreter/ENV/ACL attestation, verified trust of code imports, approved root migration/rollback plan, independent positive Sonar request→Phase4 exact generation→READY→PAPER natural acceptance, or reviewed deploy approval. The current root-run Python under `/home/coin_screener_v4_0_0_rc1_1/app` still has a nonroot-writable code-root boundary; S8 root cutover remains blocked. **Never run** `/mnt/spot/ext/tmp/spot_v4_sonar_bridge_s8_cutover_0e964f82.sh`: it is deliberately guarded with exit 88.

The existing #988 PR still contains 55 changed files / conflict and **must not be merged as-is**. Next actual engineering step is PR #988 Session 1: reduce its candidate **Git diff**, not merely its deployment tar, preserving forensic work in Git history, while retaining any approved security code-root dependency required for a trusted runtime. The following session may then perform targeted exact-lineage positive/negative acceptance without market-history re-audit. Any root action requires a reviewed, narrow command proposal and explicit owner execution. No change to LIVE/BE/PAPER producer/BUY authority or fail-closed gates is authorized.


## 2026-10-10 — Existing #988 scope-lock: main ancestry and 21-file review candidate

**This is a continuation within existing S8 recovery, not a new phase, producer, engine, scheduler or trading strategy.** Previous user-provided audit (1–10 October), the 6 October Final Qualification cutover review, and the #942 rollback/root-ACL forensics remain historical baseline. No market-history replay was repeated here. This session's new engineering output is a **source-branch diff reduction and local QA**, not a claim of natural READY or restored PAPER conversion.

### Git ancestry and exact allowed scope

The existing #988 Draft HEAD before intervention was `fb5087202b64273302bdb81a81af72f4f14b35ba`, while `main` was `1b589bf4b06f613958e9875bc47627138b9cc4e6`. `merge-base=faf5ab4862f1d071eda1a63d587c81d830f2afe6`; the branch had diverged (`main` 268 unique commits, #988 160). Direct tree comparison showed **236 changes** including deletion of unrelated macro/UI/architecture files. A tested, non-force ancestry merge of exact `main` resolves **one** `CHANGELOG.md` conflict by preserving BOTH the S8 legacy notes and main's complete changelog; it causes **no code conflict**. Main ancestry reduces changes **236 → 55**.

The scoped release candidate then removes **34 new S8R archival forensic-only scripts/tests from the candidate Git tree**, leaving all their commits and receipts accessible at the earlier pinned head `fb5087202b64273302bdb81a81af72f4f14b35ba`. This explicitly does **not** certify those excluded proofs as re-run or present in the eventual PR merge; independent root/ACL, package startup/Provenance, isolation, FSYNC, external Micro Sonar and DAC acceptance remain **unfulfilled** for a production release. No historical evidence was overwritten or force-pushed.

**Proposed 21-file compare-to-main scope**: `CHANGELOG.md`, `RELEASE_MANIFEST.md`; the three existing S8 design/ACL/recovery documents; the two unchanged-by-default opt-in wrappers `scripts/spot_v4_bs_fresh_rotation_refresh_v1.py` and `scripts/spot_v4_canonical_signal_dev_paper_v1.py`; seven retained scripts and exact seven tests in the existing S8 QA sector:

```text
scripts/spot_v4_s8_code_root_paths_v1.py
scripts/spot_v4_s8_exact_sha_preflight_readonly_v1.py
scripts/spot_v4_s8_hotpath_opt_in_v1.py
scripts/spot_v4_s8_readonly_fast_admission_probe_v1.py
scripts/spot_v4_s8_root_env_attestation_readonly_v1.py
scripts/spot_v4_s8_root_source_acl_readonly_v1.py
scripts/spot_v4_s8_runtime_code_trust_boundary_readonly_v1.py
```

Each retained QA module's companion is the same name under `tests/test_...`. Import dependency closure for the production opt-in wrapper is retained (`hotpath_opt_in → code_root_paths`). The critical opt-in does not activate in existing runtime unless a reviewed `SPOT_V4_S8_TRUSTED_CODE_ROOT` is supplied; no such runtime change was made. Historical narrow source test **81/81 PASS** on this isolated candidate; this is not a natural actionable exact-lineage admission result. Ten #942 bridge target source blobs **still 10/10 identical to `main`**, not rebuilt or re-deployed. See the previous section's 10-file immutable source tar receipt.

**Release boundary:** Root-run Signal Dev still references untrusted mutable runtime code. The #988 Draft branch remains **UNMERGED**; legacy cutover remains hard blocked exit 88. The retrospective S8R-4X DAC negative proof is preserved in historical Git only; do not interpret trimming out its code as permission to accept a root deployment. Full local regression and documentation/governance checks are separate from production acceptance, with S7 owner-approved successor holdout and causal future PAPER admission still open. GitHub Actions paid workflows are not requested (`[skip ci]`); shell-run source tests and signed/hashed private VPS receipts are the available evidence.

**Final status for this scope-reduction step: `S8_PR988_DRAFT_REVIEW_DIFF_NARROWED_SOURCE_ONLY`; `DEPLOY=NO`; `RELEASE_GATE=BLOCKED`.**


### Matched `main` regression and test-only isolation correction (2026-10-10)

Both isolated checkouts ran the same existing pytest suite with explicit `--ignore=tests/test_spot_v4_seb3_decision_board_bridge_v1.py`, since that Web adapter test fails **at collection** on the exact `main` baseline with `attempted relative import with no known parent package`. **Neither test run qualifies as a full green release gate.**

| Exact checkout | PASS | FAIL | ERROR |
|---|---:|---:|---:|
| `main` `1b589bf4` | 4,831 | 85 | 34 |
| #988 narrowed Draft | **4,912** | **85** | **34** |

**Zero new failing node IDs and zero new error node IDs** versus `main`; the 81 additional PASS are the seven retained S8 QA suites. The initial broad run showed two extra *test-only positive fixture* failures when a prior unrelated test had loaded `screener_v33` outside a fake exact release. The patch isolates and restores `sys.modules` for **only those two positive test cases**; the negative test still **asserts rejection of preloaded legacy modules**. No production code or security gate was weakened. Focused S8 tests rerun **81/81 PASS**. The historical 85 FAIL, 34 ERROR and SEB3 collection defect stay unresolved and **block all broader release claims**. This section is read-only QA, not a new pipeline, cutover or profit test; no paid GitHub Actions were invoked.


### 2026-10-10 — S8 root trust hardening in the existing read-only auditor

**New work, not a rerun of the historical October gate audit.** After narrowing PR #988 to 21 files, existing `scripts/spot_v4_s8_root_source_acl_readonly_v1.py` still scanned 473 `.py` files for owner/auditor write but **did not fully check named ACL, symlink, nonroot replaceability of nested import directories and source files**, and `app.resolve()` could normalize away a declared symlinked root path. These are concrete *assessment completeness gaps* inside the existing root-trust preflight, not evidence of an exploit or a reason to weaken admission.

**Small in-sector repair (source-only Draft #988):**

- Traverse nested `scripts` and `screener_v33` roots with **no symlink-following**. Inspect every nested directory and executable/import target (`.py`, `.pyc`, `.so`, `.pth`, `.sh`) for `root` ownership, symlink, canonical path match, current operator's ability to write or replace through its parent, group/other write, named ACL write and default named ACL. Unavailable metadata remains **UNSAFE/UNKNOWN**, never assumed safe. Bound diagnostics to eight relative paths and aggregated counts; no environment or secrets emitted.
- Preserve declared app path before `resolve()` and explicitly **block** if the app root or any parent is a symlink. Do not accept the resolved target as independent proof of path immutability.
- The report **never** claims interpreter, Python site-packages, `.pth` import paths outside this app tree, external Micro Sonar, unit effective sandbox, root-owned release provenance or live order capability are attested. They remain independent mandatory gates; `inspect()` always returns `deploy_approved=false`, CLI exits **4**, and no shell/deploy functionality was added.

**Observed nonroot VPS receipt:** real `/home/coin_screener_v4_0_0_rc1_1/app` scan: **6 directories**, **1,008 executable/import targets**, **1,014 unsafe/unverified paths** (combined directory/file observation count), **435 of 473 Python files writable to UID 994**; explicit blockers `TRANSITIVE_IMPORT_TREE_ACL_OR_REPLACE_TRUST_NOT_SATISFIED` and `INTERPRETER_SITE_PACKAGES_AND_TRANSITIVE_IMPORTS_NOT_ATTESTED`. Some paths may have several unsafe conditions but are counted once each. This is a read-only risk inventory, **not** 1,014 verified attacks.

**Tests:** all **seven** retained S8 unit suites, **88/88 PASS**; six new fail-closed cases cover nested directory replacement, symlinked nested import directory, named ACL write to a root-owned file, read-only file in replaceable parent, bytecode/extension/.pth/.sh targets, declared app symlink, plus a positive synthetic safe import-tree proof that **still does not attest interpreter or authorize deploy**. Existing ACL tests unchanged, production scripts and frozen S7/PR916 fixtures not touched. Read-only evidence retained at `/mnt/spot/ext/tmp/spot-s8-root-trust-20261010/runtime_transitive_acl_receipt.json` and `all_s8_final.log`.

**Known blocker/next action:** current app root is **mode 0775**, scripts **0770**, screener subdirectories **0775** and writable by the nonroot operational identity; root services cannot safely load newly deployed source from that mutable tree. **Do not run** the old blocked cutover, do not chmod a live tree ad hoc, and do not move a root service into a nonroot-writable Git checkout. A separately reviewed **root-owned immutable exact-SHA release** with trusted interpreter/import dependencies, atomic rollback and correct root/systemd isolation requires operator approval **before** any real cutover. Source-only PASS is not natural Sonar→Generation→READY→PAPER conversion and is not permission to change READY policy.

## 2026-10-10 — Approved S8-1 remediation progression: source-only full Git parity

See existing `docs/plans/SPOT_V4_S8_IMMUTABLE_RELEASE_AND_ACL_REMEDIATION_20261008.md` section **27** for the complete transactional immutable release/interpreter/dependency/Micro Sonar continuity/rollback design. This session DOES NOT repeat the 2026-10-08 root ACL audit. **New evidence:** merged `main` exact SHA `1b589bf4b06f613958e9875bc47627138b9cc4e6`, `git archive` 644 tracked source files, **644/644 Git blobs MATCH**, **542 AST parses PASS**, 98/98 retained S8 scope regression PASS. A safe read-only offline source check was added **inside the existing** `spot_v4_s8_exact_sha_preflight_readonly_v1.py`, with new tests in its existing test file. The candidate is staging-only and permanently fail-closed (CLI exit **4**) even when bytes match. Source hash is not a root-owned release; staging default ACL gives nonroot write access. `SPOT_V4_S8_TRUSTED_CODE_ROOT` was **not set by this session**; legacy Micro Sonar/FAST minute ingress was not modified. No merge/main, no order, no PAPER admission, no root mutation or deploy. S8-2 and P8 remain BLOCKED pending approved root-owned source/wheelchain/sidecar and tested rollback; never execute the obsolete guarded S8 cutover.
