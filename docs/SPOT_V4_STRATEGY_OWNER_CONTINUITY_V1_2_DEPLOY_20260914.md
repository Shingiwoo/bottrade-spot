# Spot V4 Strategy Owner Continuity V1.2 — Deployment Acceptance 2026-09-14

```text
FINAL_RUNTIME_STATUS = PASS_DEPLOYED_FAIL_CLOSED
SOURCE_PR = #79
SOURCE_MERGE_SHA = c624d9075332e2f29bd814d73be1934551f2ba28
OWNER_PERSISTENCE_WATERMARK = 2026-09-14T04:01:16Z
LIVE_EXECUTION = HARD_BLOCKED
BE_AUTHORITY = NO_CHANGE
READY_MUTATION = NO
PAPER_EXECUTION_MUTATION = NO
TELEGRAM_MUTATION = NO
LIVE_ORDER_CHANGE = NO
```

## Source and regression acceptance

The implementation was merged through PR #79 from exact head `54a59ee6c819e25117aa652300a1dc4d08a5becc` into merge SHA `c624d9075332e2f29bd814d73be1934551f2ba28`.

Fresh-clone pre-merge validation reported:

- Python compile: PASS;
- targeted + related regression: `40 passed`;
- Documentation Sync: PASS;
- remote branch-head parity: PASS;
- base native provenance V1 mutation: NO;
- P3 relaxation: NO;
- P4 relaxation: NO.

## Exact runtime source parity

Deployment retained the original V1 producer and installed only the V1.2 continuity layer plus the existing compatibility entrypoint update.

```text
BASE_V1_GIT_BLOB = db188c3dd32e28b850dcef24c0b02f7323483c8c
BASE_V1_RUNTIME_BLOB = db188c3dd32e28b850dcef24c0b02f7323483c8c

WRAPPER_GIT_BLOB = ba6760aef0df6436c83912362ce7e897cb3f3b9b
WRAPPER_RUNTIME_BLOB = ba6760aef0df6436c83912362ce7e897cb3f3b9b

CONTINUITY_GIT_BLOB = 4901a3ad3016e4ee589ec1411b803f6cda644dc4
CONTINUITY_RUNTIME_BLOB = 4901a3ad3016e4ee589ec1411b803f6cda644dc4
```

The runtime parent research directory is root-owned, while the owner-output directory is sentinelx-owned. Therefore the versioned continuity module is installed at:

`research/spot_v4_strategy_owner_native_provenance_v1/continuity_v1_2.py`

The compatibility runner already supports that fallback location. The continuity module requires the unchanged base V1 producer. Runtime packaging binds:

`research/spot_v4_strategy_owner_native_provenance_v1/observer.py -> ../spot_v4_strategy_owner_native_provenance_v1.py`

The symlink target was accepted only after `git hash-object` proved exact parity with base V1 Git blob `db188c3d...`.

No cron line, timer ownership, P3/P4 policy, strategy rule, READY writer, Telegram writer, BE behavior, or exchange-order behavior was changed.

## Activation sequencing

Activation was deliberately fail-closed:

1. stage exact merged Git blobs outside active paths;
2. verify Git blob parity and Python syntax;
3. install wrapper + continuity source under the existing owner scheduler lock;
4. verify runtime blob parity;
5. import-probe the continuity runner and exact base V1 dependency;
6. only then create `FROZEN_OWNER_PERSISTENCE_WATERMARK`;
7. execute a controlled owner cycle under the same scheduler lock;
8. require a later autonomous scheduler cycle and full downstream chain.

The activation watermark is:

`2026-09-14T04:01:16Z`

All 11 registrations that existed before this watermark remain pre-policy and are not eligible for frozen-owner continuation.

## Transient packaging failure during installation

One owner cron invocation at approximately 04:01 UTC encountered `FileNotFoundError` for the owner-directory base fallback while deployment was still in progress. This occurred before the new activation watermark existed, so V1.2 owner persistence was not active and no registration, READY state, paper execution, Telegram output, BE behavior, or LIVE order was mutated.

Root cause: the runtime fallback continuity module was present in the sentinelx-owned owner directory, but its expected `observer.py` base binding had not yet been created.

Remediation was narrow and auditable:

- verify runtime base V1 is byte-identical to Git blob `db188c3d...`;
- create `observer.py` as a symlink to that exact base V1 runtime source;
- repeat import-probe;
- only after the probe passed, create the activation watermark.

No threshold or trading-policy relaxation was used as remediation.

## Controlled real-data acceptance

Controlled owner cycle after activation:

```text
OBSERVED_AT = 2026-09-14T04:01:17.194454Z
RUNNER_MODEL = SPOT_V4_STRATEGY_OWNER_NATIVE_PROVENANCE_RUNNER_V1_2
MODEL = SPOT_V4_STRATEGY_OWNER_NATIVE_PROVENANCE_CONTINUITY_V1_2
STATE_COUNTS = {WAIT_P2_OWNER_RECONFIRMATION: 11}
SIGNAL_COUNT = 0
FETCH_ERROR_COUNT = 0
PRE_POLICY_REGISTRATION_COUNT = 11
POST_POLICY_REGISTRATION_COUNT = 0
PRE_POLICY_MARKER_VIOLATIONS = []
PRE_POLICY_REGISTRATIONS_REVIVED = false
```

Safety invariants remained false for outcome selection, historical backfill, historical structure reconstruction, READY mutation, paper execution mutation, Telegram mutation, production mutation, strategy mutation, and LIVE order change.

## Autonomous owner acceptance

A later scheduler-owned cycle, with no controlled invocation, passed:

```text
P2_OBSERVED_AT = 2026-09-14T04:05:56.479174Z
OWNER_OBSERVED_AT = 2026-09-14T04:06:01.772067Z
RUNNER_MODEL = SPOT_V4_STRATEGY_OWNER_NATIVE_PROVENANCE_RUNNER_V1_2
MODEL = SPOT_V4_STRATEGY_OWNER_NATIVE_PROVENANCE_CONTINUITY_V1_2
STATE_COUNTS = {WAIT_P2_OWNER_RECONFIRMATION: 11}
SIGNAL_COUNT = 0
FETCH_ERROR_COUNT = 0
PRE_POLICY_REGISTRATION_COUNT = 11
POST_POLICY_REGISTRATION_COUNT = 0
PRE_POLICY_MARKER_VIOLATIONS = []
POST_POLICY_MARKER_VIOLATIONS = []
```

This proves the deployed V1.2 runner is now driven by the existing scheduler and that old registrations were not retroactively revived.

## Full autonomous downstream acceptance

The same natural scheduler cycle propagated safely through the existing chain:

```text
P2            2026-09-14T04:05:56.479174Z  route_count=0
OWNER         2026-09-14T04:06:01.772067Z  signal_count=0
P3            2026-09-14T04:06:16.476853Z  route_count=0
P4_INTAKE     2026-09-14T04:06:31.498882Z  integrity=PASS
P4_FUNNEL     2026-09-14T04:06:41.474845Z  integrity=PASS
P4_ACCEPTANCE 2026-09-14T04:06:51.462347Z  status=WAIT_SAMPLE
FSC_V1        2026-09-14T04:07:01.468198Z  status=WAIT_SAMPLE
P12           2026-09-14T04:07:21.484014Z  status=WAIT_SAMPLE, canonical_ready_paper_count=0
P13           2026-09-14T04:07:31.448786Z  status=WAIT_SAMPLE, canonical_ready_paper_count=0
```

P12 retained `LIVE_EXECUTION=HARD_BLOCKED`. P13 retained `LIVE_EXECUTION=HARD_BLOCKED` and `BE_AUTHORITY=NO_CHANGE`.

`canonical_ready_paper_count=0` is expected for this acceptance cycle because Arbitrator V2 had `route_count=0`; it is not a deployment failure.

## Forward interpretation

V1.2 is now active for **new registrations only**. The repair does not manufacture a trade from the old 11 registrations. A future promotable owner first registered at or after `2026-09-14T04:01:16Z` will freeze the V1.2 marker and may continue causal 15M→5M observation after its latest-P2 snapshot disappears. Current P2 routes still have precedence, and any identity/safety drift remains fail-closed.

No claim about WR, PF, expectancy, or entry improvement is made by this deployment. Those metrics require new forward evidence generated after the activation watermark.

Canonical runtime receipt:

`/mnt/spot/ext/tmp/spot_v4_owner_continuity_v1_2_20260914T040116Z/final.deploy.receipt.txt`
