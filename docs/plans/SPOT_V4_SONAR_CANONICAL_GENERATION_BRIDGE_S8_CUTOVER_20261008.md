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

