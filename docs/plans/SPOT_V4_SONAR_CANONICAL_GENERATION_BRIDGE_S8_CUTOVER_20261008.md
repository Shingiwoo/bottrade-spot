# SPOT V4 Sonar Canonical Generation Bridge — S8 Cutover Checkpoint

**Date:** 2026-10-08  
**PR:** #942 — merged  
**Reviewed PR head:** `a7191edfe3f488a561d53458fe0e3698a735f4a4`  
**Merge SHA:** `0e964f822a0e43780b243b5b06d51778a0139f5d`  
**Runtime deployment:** NOT YET COMPLETE

## Predeploy evidence

Exact merge-SHA regression was rerun before cutover:

~~~text
affected S2-S6        = 192 PASS
broad cross-contract  = 69 PASS
Telegram BF style     = 10 PASS
Signal Dev manual     = 24 PASS
total                 = 295 PASS / 0 FAIL
new dependency install = NO
~~~

Runtime safety boundary before cutover:

~~~text
Unified BS timer              = active
Signal Dev PAPER timer        = active
BE EXECUTION_ENV              = demo
SPOT_LIVE_ENABLED             = false
FUTURES_LIVE_ENABLED          = false
BLOCK_SPOT_LIVE_ORDER         = true
BLOCK_FUTURES_LIVE_ORDER      = true
PrivateNetwork                = yes
RestrictAddressFamilies       = AF_UNIX
~~~

## First cutover attempt

The first root cutover attempt correctly failed closed before any runtime
overlay because `origin/main` advanced after PR #942 was merged.

Observed:

~~~text
DEPLOY_SHA  = 0e964f822a0e43780b243b5b06d51778a0139f5d
REMOTE_MAIN = b2188051eb50a0dccb12a764954abcf79de158ac
FINAL_STATUS = FAIL_S8_AUTO_ROLLED_BACK
~~~

Post-abort verification:

~~~text
Unified BS timer       = active
Signal Dev PAPER timer = active
SOURCE_GIT_SHA          = unchanged legacy value
Sonar bridge state root = absent
runtime overlay         = NO
~~~

Therefore the abort did not partially activate PR #942.

## Main advancement analysis

The two commits after the PR #942 merge modify only:

~~~text
CHANGELOG.md
Capital Rotation / Major Mover documentation
DATA_CONTRACTS.md
spot_v4_major_mover_context_v1.py
test_spot_v4_major_mover_context_v1.py
~~~

None of the ten PR #942 runtime cutover components changed.

Git blob comparison between the PR #942 merge SHA and current main:

~~~text
target component parity = 10 / 10 identical
~~~

Current-main integration regression was also rerun:

~~~text
295 PASS / 0 FAIL
~~~

## Corrected cutover guard

The original cutover guard required:

~~~text
origin/main == DEPLOY_SHA
~~~

That condition was stricter than necessary for an immutable reviewed merge
commit and caused the safe abort when unrelated main commits landed.

The corrected guard keeps `DEPLOY_SHA` fixed at the reviewed PR #942 merge
SHA and requires:

~~~text
merge SHA is an ancestor of current origin/main
AND
every runtime target blob at current main
    == the same target blob at DEPLOY_SHA
~~~

Acceptance:

~~~text
CURRENT_MAIN_TARGET_COMPONENT_PARITY = 10/10 PASS
~~~

If any target component changes in later main, the cutover fails closed.

This preserves exact-SHA Git-first provenance while allowing unrelated
documentation or non-target components to advance independently.

## Cutover script

Prepared on the control plane:

~~~text
/mnt/spot/ext/tmp/spot_v4_sonar_bridge_s8_cutover_0e964f82.sh
~~~

The script:

1. verifies exact reviewed merge SHA provenance;
2. verifies current-main target-component compatibility;
3. stages exact Git blobs;
4. checks PAPER/LIVE safety boundary;
5. backs up active source/state;
6. quiesces Unified BS and Signal Dev PAPER timers;
7. atomically overlays the ten exact-SHA runtime files;
8. compiles and verifies runtime component hashes;
9. runs controlled natural Unified BS / Signal Dev cycles;
10. validates duplicate, retroactive, lifecycle and LIVE-order invariants;
11. restores schedulers;
12. writes a deployment receipt.

Root is intentionally required because systemd quiesce/restart is part of the
cutover safety contract.

## Current status

~~~text
PR942_MERGED                         = YES
MERGE_SHA                            = 0e964f822a0e43780b243b5b06d51778a0139f5d
EXACT_SHA_PREDEPLOY_REGRESSION       = 295_PASS_0_FAIL
CURRENT_MAIN_COMPAT_REGRESSION       = 295_PASS_0_FAIL
TARGET_COMPONENT_PARITY              = 10/10_PASS
FIRST_CUTOVER_SAFE_ABORT             = PASS
RUNTIME_DEPLOYED                     = NO
LIVE_ORDER_CHANGE                    = NO
NEXT                                 = rerun corrected root cutover
~~~

## Second cutover attempt — acceptance-validator defect

The second root cutover used the corrected component-compatibility guard and
advanced substantially further:

~~~text
CURRENT_MAIN_TARGET_COMPONENT_PARITY = 10/10 PASS
STAGE_PARITY                         = 10/10 PASS
SAFETY_BOUNDARY                      = PASS
BACKUP                               = PASS
PIPELINE_QUIESCED                    = PASS
APP_OVERLAY                          = PASS
RUNTIME_HASH_PARITY                  = 10/10 PASS
NATURAL_UNIFIED_A                    = PASS
NATURAL_SIGNAL_DEV_A                 = PASS
NATURAL_UNIFIED_B                    = PASS
NATURAL_SIGNAL_DEV_B                 = PASS
~~~

The post-cutover acceptance then stopped on the first Python assertion.

Forensic mapping of the here-doc line number proved the failed assertion was:

~~~python
assert req.get("model") == "SPOT_V4_SONAR_CANONICAL_GENERATION_REQUEST_V1"
~~~

The exact merged source defines:

~~~python
MODEL = "SPOT_V4_SONAR_CANONICAL_GENERATION_BRIDGE_V1"
SCHEMA_VERSION = "1.0.0"
~~~

Therefore the failure was in the **S8 validator expectation**, not in the
runtime bridge or the natural cycles.

Auto-rollback executed immediately.

Post-rollback verification:

~~~text
rollback source parity = 10/10 PASS
Unified BS timer       = active
Signal Dev PAPER timer = active
Sonar bridge root      = absent
partial runtime deploy = NO
~~~

The validator was corrected to use the canonical model name and was strengthened
to validate all deployed model/schema identities before the operational
invariants:

~~~text
Sonar Generation Request = SPOT_V4_SONAR_CANONICAL_GENERATION_BRIDGE_V1@1.0.0
Generation               = SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1@1.5.0
Entry Policy             = SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1@1.6.0
Final Qualification      = SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1@1.11.0
Target / Exit            = SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1@1.5.0
Canonical READY          = SPOT_V4_CANONICAL_BS_PLAN_READY_V1@2.7.0
Signal Dev PAPER         = SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1@1.6.0
~~~

The request WAIT count was also corrected to derive from
`counts.states[WAIT_*]`, which is the actual request snapshot contract.

Corrected validator checks:

~~~text
bash -n                         = PASS
acceptance validator py_compile = PASS
rollback source parity          = 10/10 PASS
~~~

Current corrected script:

~~~text
/mnt/spot/ext/tmp/spot_v4_sonar_bridge_s8_cutover_0e964f82.sh
SHA256=cfa57d973d2f237ed9f6a3ca3a715bcdc12d9d366a37bd22d28492307d3df672
~~~

### Updated S8 status

~~~text
FIRST_CUTOVER_SAFE_ABORT             = PASS_MAIN_ADVANCED
SECOND_CUTOVER_NATURAL_CYCLES        = 4/4_PASS
SECOND_CUTOVER_ACCEPTANCE            = FAIL_VALIDATOR_MODEL_NAME
SECOND_CUTOVER_AUTO_ROLLBACK         = PASS_10_OF_10
VALIDATOR_DEFECT                     = FIXED
RUNTIME_DEPLOYED                     = NO
LIVE_ORDER_CHANGE                    = NO
NEXT                                 = rerun corrected validator cutover
~~~

## Third cutover attempt — READY feed contract validator defect

The third root cutover again passed all source/runtime safety gates and all four
controlled natural cycles:

~~~text
CURRENT_MAIN_TARGET_COMPONENT_PARITY = 10/10 PASS
STAGE_PARITY                         = 10/10 PASS
SAFETY_BOUNDARY                      = PASS
BACKUP                               = PASS
PIPELINE_QUIESCED                    = PASS
APP_OVERLAY                          = PASS
RUNTIME_HASH_PARITY                  = 10/10 PASS
NATURAL_UNIFIED_A                    = PASS
NATURAL_SIGNAL_DEV_A                 = PASS
NATURAL_UNIFIED_B                    = PASS
NATURAL_SIGNAL_DEV_B                 = PASS
~~~

The validator then printed:

~~~text
REQUEST_MODEL       = SPOT_V4_SONAR_CANONICAL_GENERATION_BRIDGE_V1
REQUEST_SCHEMA      = 1.0.0
GENERATION_MODEL    = SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1
GENERATION_SCHEMA   = 1.5.0
ENTRY_POLICY_MODEL  = SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1
ENTRY_POLICY_SCHEMA = 1.6.0
QUALIFICATION_MODEL = SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1
QUALIFICATION_SCHEMA= 1.11.0
TARGET_EXIT_MODEL   = SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1
TARGET_EXIT_SCHEMA  = 1.5.0
READY_MODEL         = SPOT_V4_CANONICAL_READY_FEED_V1
READY_SCHEMA        = 1.1.0
SIGNAL_DEV_MODEL    = SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1
SIGNAL_DEV_SCHEMA   = 1.6.0
~~~

The failed assertion expected the internal registry identity
`SPOT_V4_CANONICAL_BS_PLAN_READY_V1@2.7.0` on the consumer feed.

The actual consumer contract is intentionally:

~~~text
SPOT_V4_CANONICAL_READY_FEED_V1@1.1.0
ready_owner    = SPOT_V4_CANONICAL_BS_PLAN_READY_V1
authority_mode = CANONICAL_ACTIVE
live_order_change = false
~~~

This matches both `build_ready_feed()` and Signal Dev's own
`validate_ready_feed()` contract.

Auto-rollback again restored source parity 10/10 and both timers.

## Natural coverage reconstruction after rollback

A read-only replay using the exact PR #942 admission module against current
READY/Sonar/FAST snapshots found one transient snapshot:

~~~text
active FAST READY denominator = 7
decision covered              = 5
decision missing              = 2
coverage                      = 71.43%
missing symbols               = EIGENUSDT, GTCUSDT
~~~

The existing pending-decision allocation then demonstrated the intended
convergence behavior. EIGEN was inserted into the pending queue, selected by
Sonar qualification, and received an exact same-episode decision:

~~~text
EIGENUSDT
pending selected = YES
decision         = WAIT_RETEST
decision id      = SD-a1d98270d4679710e2ce
episode          = FSI-4c80434b1a0c9cbc95e9
~~~

GTC left the active FAST Strength set before the next evaluation and therefore
no longer belonged to the active coverage denominator.

A later read-only exact-#942 replay returned:

~~~text
active denominator = 0
covered            = 0
missing            = 0
~~~

This proves the pending-decision mechanism can converge, but also exposed a
problem in the controlled cutover sequencing: Signal Dev refreshes
Micro/Fast/Sonar sidecars after the primary PAPER gate. Running a long Unified
cycle between refresh and the next PAPER gate can make the 120-second Sonar
snapshot stale again.

## Corrected controlled acceptance sequencing

The cutover script now uses:

~~~text
Unified A
-> Signal Dev A with Telegram disabled
   - gate current state
   - refresh Micro/Fast/Sonar
   - build request-only bridge
-> Unified B
   - consume exact Generation request
-> Signal Dev convergence loop (max 3)
   - Telegram disabled
   - pending FAST READY -> Sonar priority
   - immediate next gate sees refreshed decision
   - require active_decision_missing = 0
-> post-cutover acceptance
~~~

The convergence loop does not relax any Sonar/FAST gate. It only allows the
existing bounded pending-decision queue to perform its designed current-state
refresh.

Additional fail-closed acceptance:

~~~text
active_decision_missing = 0
if active_coverage_denominator > 0:
    active_decision_covered == active_coverage_denominator
if generation_requests_ready > 0:
    sonar_generation_requests_consumed > 0
~~~

## Rollback / Telegram hardening

The next cutover also changes controlled PAPER acceptance to
`--telegram-mode disabled`.

Before overlay it snapshots the complete non-event Signal Dev mutable state.
On rollback that state is restored in addition to source and canonical phase
snapshots.

During controlled acceptance:

~~~text
Telegram messages hash before == Telegram messages hash after
~~~

The failed third cutover was audited:

~~~text
telegram/messages.json mtime = unchanged from 2026-10-07
admission.jsonl mtime         = unchanged from 2026-10-06
new Telegram delivery         = 0 observed
new admission event           = 0 observed
~~~

Append-only FAST gate telemetry from failed attempts is retained deliberately
as an audit trail. One existing PAPER observation row was naturally updated;
no new PAPER admission was created.

## Corrected cutover artifact

~~~text
script =
/mnt/spot/ext/tmp/spot_v4_sonar_bridge_s8_cutover_0e964f82.sh

bash syntax             = PASS
acceptance pycompile    = PASS
script sha256           = f2fd002640efb97d1dc95159522ebb58b97fd2187c4bae68ce206b0129dd0155
controlled Telegram     = disabled
coverage convergence    = bounded max 3 cycles
runtime deployment      = NO
live order change       = NO
~~~

### Updated stop point

Do not rerun the old command using an earlier script hash.

The next root attempt must use the script hash above and is allowed only while:

~~~text
PR #942 merge SHA is ancestor of current main
AND
all 10 target blobs remain identical to the reviewed merge SHA
~~~

## Fourth cutover attempt — controlled Signal Dev environment mismatch

The fourth cutover attempt again reached exact-source overlay and natural
Unified cycles, but the controlled Signal Dev runner was not equivalent to the
systemd unit environment.

Observed controlled output:

~~~text
NATURAL_UNIFIED_A=PASS
NATURAL_SIGNAL_DEV_A=PASS
A_FAST_DEN=11
A_FAST_COVERED=0
A_FAST_MISSING=0
A_GATE_ADMITTED=1644
A_GATE_SUPPRESSED=0
NATURAL_UNIFIED_B=PASS
~~~

Forensic source review confirmed:

~~~text
FastStrengthFirstConfig default mode = OFF
systemd runtime .env:
SPOT_V4_FAST_STRENGTH_FIRST_MODE=PAPER_ENFORCE
SPOT_V4_FAST_REQUIRE_SONAR_ACTIONABLE=true
SPOT_V4_FAST_DECISION_MAX_AGE_SECONDS=120
SPOT_V4_FAST_FAIL_CLOSED_ON_DECISION_MISSING=true
~~~

The direct validation runner did not inherit the service EnvironmentFile, so
the FAST admission gate ran in OFF/legacy-admit mode.

The same environment mismatch also broke research-only sidecars:

~~~text
FAST_STRENGTH_MINUTE_SIDECAR
  status = FAIL_OPEN
  error  = ModuleNotFoundError: No module named 'screener_v33'

SONAR_GENERATION_REQUEST_SIDECAR
  status = FAIL_OPEN
  error  = ModuleNotFoundError: No module named 'screener_v33'
~~~

The missing request bridge `latest.json` was therefore expected: the request
producer never successfully ran.

A read-only isolated sidecar test with the correct environment proved:

~~~text
PYTHONPATH=<exact SHA staged repo>
FAST_STRENGTH sidecar       = PASS
GENERATION_REQUEST sidecar  = PASS
request latest.json created = YES
request model               = SPOT_V4_SONAR_CANONICAL_GENERATION_BRIDGE_V1@1.0.0

FAST mode                    = PAPER_ENFORCE
require Sonar actionable     = true
decision max age             = 120
fail closed                  = true
~~~

## Invalid controlled-event cleanup

Because the invalid controlled runner admitted PAPER candidates with FAST mode
OFF, append-only PAPER telemetry was contaminated even though mutable state
was rolled back.

Exact invalid timestamps from this attempt:

~~~text
2026-10-08T01:39:26.943733Z
2026-10-08T01:47:55.226797Z
2026-10-08T01:53:11.677098Z
2026-10-08T01:53:52.080864Z
~~~

Operational ledgers were cleaned under an exclusive Signal Dev runner lock.
Only rows carrying those exact timestamps were removed.

~~~text
admission.jsonl                  removed  695
execution_geometry_gate.jsonl    removed 2243
fast_strength_first.jsonl        removed 6143
lifecycle.jsonl                  removed   78
fast_admission_forward_quality   removed    4
------------------------------------------------
total removed                    = 9163
residual invalid rows            = 0
~~~

A complete forensic copy of every removed row and every pre-clean ledger was
preserved at:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_SONAR_CANONICAL_GENERATION_BRIDGE_V1-0e964f82-20261008T013337Z/
invalid-controlled-run-events/
~~~

Cleanup manifest:

~~~text
invalid-controlled-run-events/cleanup-manifest.json
~~~

No Telegram message state was changed by the invalid controlled run.

## Cutover blocked pending validator redesign

The current root cutover script is intentionally fail-closed before any
staging or runtime mutation.

~~~text
S8_CUTOVER_BLOCKED=CONTROLLED_SIGNAL_DEV_VALIDATOR_REDESIGN_REQUIRED
exit code = 88 after root/exact-SHA guards
script =
/mnt/spot/ext/tmp/spot_v4_sonar_bridge_s8_cutover_0e964f82.sh
sha256 =
aaa5111390c1c819f9b3b545400d617e1d29d3df88bdc97caf2fafcddd0bd8ae
~~~

Current runtime after rollback/cleanup:

~~~text
Unified BS timer       = active
Signal Dev PAPER timer = active
Unified service        = inactive
Signal Dev service     = inactive
Sonar bridge state     = absent
runtime PR #942 deploy = NO
~~~

### Required next design

Do not run another root cutover until controlled acceptance is redesigned to
avoid direct mutation of production PAPER state.

Preferred next validation shape:

~~~text
exact source overlay
-> natural Unified cycle
-> explicit research-only Sonar/Fast/request refresh with service-equivalent env
-> optional Unified request consumption when request_ready > 0
-> read-only exact-#942 admission replay against current READY/Sonar/Fast state
-> require no unexplained current decision gap
-> no Telegram mutation
-> no PAPER admission/trigger ledger mutation during validation
-> enable normal scheduler only after acceptance PASS
~~~

No further root cutover should be attempted from the blocked script.



## S8 validator redesign checkpoint — 2026-10-09 (read-only source stage)

**Scope:** replace the unsafe validation action; preserve all trading decisions.
The old root cutover script at /mnt/spot/ext/tmp/spot_v4_sonar_bridge_s8_cutover_0e964f82.sh remains **blocked (exit 88)**. Do not remove its hard stop or run the obsolete controlled Signal Dev PAPER writer.

### Implementation in this branch

- scripts/spot_v4_sonar_bridge_s8_readonly_acceptance_v1.py
- tests/test_spot_v4_sonar_bridge_s8_readonly_acceptance_v1.py

The new tool consumes saved READY, PAPER, Sonar, FAST Strength, and optional request/generation snapshots. It calls pure evaluate_fast_admission with explicitly enforced PAPER_ENFORCE, required Sonar actionability, 120-second freshness and fail-closed missing-decision policy. It does **not** invoke Signal Dev run_cycle, create signals, send Telegram, fetch Binance data, change timers, or write the PAPER/READY ledger. It verifies pre/post SHA-256 for PAPER admission and FAST event logs and Telegram messages; concurrent changes fail acceptance.

Explicit WAIT outcomes include WAIT_BRIDGE_NOT_DEPLOYED, WAIT_FRESH_SONAR_STRENGTH_SNAPSHOT, WAIT_CURRENT_DECISION_COVERAGE, WAIT_NATURAL_GENERATION_CONSUMPTION, and WAIT_NATURAL_ACTIONABLE_EVIDENCE. Quality WAIT does not become an approved PAPER trade. WAIT and FAIL return nonzero.

### Verified stage evidence

- Isolated staging directory: /mnt/spot/ext/tmp/sonar_s8_readonly_acceptance_20261009.
- Python compilation: PASS.
- Eleven isolated test functions with assertions: 11 PASS / 0 FAIL, using the active Python interpreter directly because that Spot venv has no pytest; exact request identity is required for consumption parity.
- Production read-only dry run at 2026-10-09 05:05 WIB: WAIT_BRIDGE_NOT_DEPLOYED (exit 2). Registry contained 2510 READY rows. Of 8 current FAST READY candidates with active strength episodes, 5 had covered decisions and 3 had missing coverage. Pre/post PAPER/Telegram SHA-256 parity was TRUE. No PAPER cycle was invoked.
- Git implementation: BRANCH ONLY, NOT MERGED, NOT DEPLOYED.
- Runtime PR #942 Sonar bridge: NOT DEPLOYED. Active Unified BS/Signal Dev scheduling unchanged.
- No entry threshold/target/Strategy/Profile/BE/LIVE-order change.

### Next bounded session (requires a NEW root cutover procedure)

1. Review/merge validator and recheck exact main and PR #942 blob compatibility.
2. Write and review a new root operator cutover script; never reuse/unblock the old exit-88 script.
3. Under root-owned safety and quiescence gates, stage exact Git SHA, back up affected runtime state, overlay only PR #942 target modules, prove 10/10 SHA parity, then resume the existing natural systemd timers. **Do not manually run the PAPER writer to validate.**
4. Observe natural Unified/Signal Dev cycles. Run the read-only validator on frozen data, verify exact Sonar request-to-generation identity and READY-to-PAPER gate, and confirm no duplicate READY, corrupted PAPER/Telegram, or LIVE mutation.
5. Report WAIT_NATURAL_ACTIONABLE_EVIDENCE when no natural actionable decision exists; do not claim successful PAPER conversion. Roll back upon safety, source parity or owner failure.

Final checkpoint: SOURCE_READONLY_VALIDATOR_IMPLEMENTED_TESTED.
Runtime checkpoint: NOT_DEPLOYED_PR942_S8_BLOCKED.
