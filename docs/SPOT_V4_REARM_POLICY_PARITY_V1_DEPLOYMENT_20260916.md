# SPOT V4 Rearm / Requalification Policy Parity V1 — Deployment Record

Date: 2026-09-16

## Final status

```text
SOURCE_PR=102
SOURCE_MERGE_SHA=ffaa0e6b72c1fe5cf47baa5bab132cc7bc5e6022
FINAL_RUNTIME_STATUS=PASS_DEPLOYED_FAIL_CLOSED
RUNTIME_HASH_PARITY=PASS
AUTONOMOUS_PAPER_LOAD_NEW_SCHEMA=PASS
SERVICE_RESTART=NO
VPS_RESTART=NO
```

## Policy deployed

```text
finite resistance distance  -> observational only
legacy 4% minimum           -> observational reference only
TP1 structural 2R           -> preserved
INSIDE_ACTIVE_RESISTANCE     -> hard structural block
old blocked generation       -> immutable; never revived
fresh generation             -> must independently requalify
```

The repair aligns `generation_rearm_v2` and `mtf_entry_requalification_bridge_v1` with the Planner/Promotion room semantics already in use.

## Source and runtime parity

```text
generation_rearm_v2.py
  GIT_BLOB=ed6aed0f2e21ec880737434453f17e7c300187a6
  RUNTIME_SHA256=dae8f44dcc298f69c07bb077b834372fedf384848a03fda3e17ca12cfbd2e93a

mtf_entry_requalification_bridge_v1.py
  GIT_BLOB=b63319b8de7007736e02f79f08158f8edefaa9d9
  RUNTIME_SHA256=ac5f25b4efe14349d6c85f29cab6f2042f7bb2a1c8ca311560bdf331870df67d

RUNTIME_HASH_PARITY=PASS
```

## Backup and cutover

Backup directory:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_rearm_policy_parity_v1/deploy_backups/20260916T085142Z
```

Before hashes:

```text
GENERATION_BEFORE_SHA256=b93005f1c5cda024b0bea2765f17c66627f5efab747f99a778a363b99eff2871
MTF_BEFORE_SHA256=5840c32300aabf55cd814c62c8467d176fb6338aacb6f50f1a8bbaa877dc57ed
```

The first cutover phase wrote the exact `generation_rearm_v2.py` bytes and then encountered a permission rejection when attempting a redundant `chmod` on the root-owned file. Verification immediately confirmed the file hash was exact and owner/mode remained `root:root 664`; no rollback was needed. The MTF file was then cut over without a chmod step using the same backup set.

```text
ROOT_ESCALATION_USED=NO
SERVICE_RESTART=NO
SYSTEMD_MUTATION=NO
CRON_MUTATION=NO
SCHEDULER_MUTATION=NO
```

## Validation

```text
COMPILE=PASS
RUNTIME_POLICY_PROBE=10_PASS_0_FAIL
FOCUSED_PYTEST=24_PASS_0_FAIL
TRACKED_REARM_MTF_PYTEST=51_PASS_0_FAIL
INCREMENTAL_OWNER_INTEGRATION_PYTEST=78_PASS_0_FAIL
DIRECT_REGRESSION_HARNESS=33_PASS_0_FAIL
```

Pytest was installed only into a writable staging target. The runtime application venv was not modified.

## Autonomous PAPER acceptance

Pre-cutover/current-old-schema evidence:

```text
PRE_PAPER_OBSERVED_AT=2026-09-16T08:45:12.807387Z
PRE_MTF_SCHEMA=1.1.1
```

First natural PAPER cycle after deployment:

```text
POST_PAPER_OBSERVED_AT=2026-09-16T08:55:11.302641Z
POST_MTF_SCHEMA=1.2.0
POST_OWNER_MTF_SCHEMA=1.2.0
AUTONOMOUS_PAPER_LOAD_NEW_SCHEMA=PASS
POST_PAPER_ERRORS=0
POST_PAPER_LIVE_ORDER_CHANGE=NO
POST_OWNER_DIRECT_MTF_TO_READY=false
POST_OWNER_LIVE_ORDER_CHANGE=false
```

Owner-cycle evidence:

```text
AUTONOMOUS_OWNER_ROW_COUNT=60
AUTONOMOUS_NEW_GENERATION_COUNT=0
AUTONOMOUS_GENERATION_MATERIALIZATION_COUNT=0
AUTONOMOUS_CHECKPOINT_ANOMALY_COUNT=0
AUTONOMOUS_INTERCEPTOR_ERROR_COUNT=0
AUTONOMOUS_FULL_REPLAY_FALLBACK_COUNT=0
OLD_GENERATION_REVIVAL_OBSERVED=NO
```

This acceptance cycle did not create a fresh generation. Therefore it proves the new source was loaded autonomously and that no existing blocked generation was revived; it does not manufacture a positive fresh-generation trading sample.

## Downstream fail-closed verification

Postdeploy P4:

```text
INTEGRITY=PASS
READY_ALLOWED=false
ROUTE_STATES={
  P4_SHADOW_INTAKE_REVIEWABLE: 1,
  P4_SHADOW_INTAKE_WAIT_PLANNER_EVIDENCE: 4,
  UPSTREAM_BLOCKED: 6
}
```

Postdeploy P12:

```text
INTEGRITY=PASS
STATUS=WAIT_OR_SOFT_BLOCK
CANONICAL_READY_PAPER_COUNT=0
LIVE_EXECUTION=HARD_BLOCKED
```

Postdeploy P13:

```text
INTEGRITY=PASS
STATUS=WAIT_SAMPLE
CANONICAL_READY_PAPER_COUNT=0
LIVE_EXECUTION=HARD_BLOCKED
BE_AUTHORITY=NO_CHANGE
```

## Deployment receipt

Runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_rearm_policy_parity_v1/deploy.receipt.latest.txt
```

Receipt SHA256:

```text
82e92b099e56ac9d49494730d7ec65ce7f5b7c71fc75c38443525cedd39b7ddd
```

The receipt was rechecked before this documentation change and remained byte-identical.

## Authority boundary

```text
CANONICAL_READY_AUTHORITY_CHANGE=NO
LIVE_ORDER_MUTATION=NO
BE_AUTHORITY_CHANGE=NO
PAPER_OWNER=true
DIRECT_MTF_TO_READY=false
P4_READY_ALLOWED=false
P12_LIVE_EXECUTION=HARD_BLOCKED
P13_LIVE_EXECUTION=HARD_BLOCKED
```

This closes the runtime deployment and documentation phase for `SPOT_V4_REARM_POLICY_PARITY_V1`. The next forward research question is whether a genuinely fresh post-resistance generation is formed and requalifies causally; no such generation was fabricated during deployment acceptance.