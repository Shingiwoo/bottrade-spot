# Spot V4 — Early Setup/Profile Forward V1.1 Deployment Closeout

Date: 2026-09-20

Final status: **DEPLOYED / RUNTIME PARITY PASS / FORWARD FEATURE-FREEZE ACTIVE**

## Final deployment provenance

```text
DEPLOY_SHA=23a53f514e3b3ab6b29fa97e422b8c08fb042fa5
PR_CAUSAL_REPAIR=#158
PR_ARTIFACT_READABILITY=#159
SERVICE_RESTART=NO
NEW_SERVICE=NO
NEW_TIMER=NO
```

Runtime files were copied only from the detached exact-SHA worktree.

## Runtime hash parity

```text
early_setup_profile_forward_v1.py
sha256=23b0dd29b5f4eba4cee39f3911025f5593d561cb9d1845cccaac53c819bdcb6c
PARITY=PASS

spot_v4_mtf_early_w3_telegram_cadence_v1.py
sha256=81c7f62096333b2ac26582d738c5d97eca48c76fa960ac4829e5c25c58b6b3e3
PARITY=PASS

spot_v4_paper_rearm_rc1_1.py
sha256=f47acc563ee2da726098fda7b72b86b11bcfcac7a537a3f4bd6bf14afe147a47
PARITY=PASS

spot_v4_paper_rearm_rc1_1_canary_v1.py
sha256=eee2754616db063e6156ade65d477efc0abfc246edb364a9631af5a555940c01
PARITY=PASS
```

Runtime compile:

```text
COMPILE=PASS
```

## Final runtime contract

```text
MODEL=SPOT_V4_EARLY_SETUP_PROFILE_FORWARD_V1_1
SCHEMA_VERSION=1.1.0
OUTPUT=spot_v4_early_setup_profile_forward_v1_1
CADENCE_SECONDS=60
MAX_SYMBOLS_PER_CYCLE=3
MAX_ENTRY_OPEN_LATENCY_SECONDS=90
```

Candidate search:

```text
15M = primary structure
5M  = execution refinement

for each candidate break:
  rebuild 5M alternating swing chain on prefix ending at break
  require latest HH + HL
  require break close > HH
  rebuild 15M chain using only candles closed by same break
  require 15M HH + HL
  reject stale next-open entry >90 seconds
```

## Runtime integration

The observer is **not** in the synchronous paper-owner critical path.

It is hosted by the existing detached one-minute MTF lifecycle cadence:

```text
spot_v4_mtf_early_w3_telegram_cadence_v1.py
```

The direct observer calls were removed from:

```text
spot_v4_paper_rearm_rc1_1.py
spot_v4_paper_rearm_rc1_1_canary_v1.py
```

Therefore:

```text
OWNER_CRITICAL_PATH_OBSERVER=ABSENT_PASS
```

An existing paper-owner cycle after decoupling still took 359 seconds and
caused the following five-minute launch to lock-skip. This confirms that the
pre-existing long-owner-cycle condition is separate from the new early-setup
observer. No owner-performance policy was changed in this work.

## V1 supersession

V1 was superseded before any candidate registration:

```text
SPOT_V4_EARLY_SETUP_PROFILE_FORWARD_V1
registration_count=0
```

Reason:

```text
candidate structure could be selected from an earlier break while the
alternating chain had been built from a later observed frame
```

V1.1 uses a clean namespace and does not reuse V1 cohort state.

## Natural forward activation evidence

V1.1 was naturally activated by the existing detached MTF cadence.

```text
cutover_at=2026-09-20T04:20:34.880887Z
forward_only=true
historical_backfill=false
selection_uses_outcome=false
```

A later natural cycle produced:

```text
observed_at=2026-09-20T04:30:21.061547Z
status=PASS_FORWARD_FEATURE_FREEZE
error_count=0
registration_count=0
new_registration_count=0
scanned_this_cycle=0
```

The zero registration/scanned count is not a failure. It means no eligible
post-cutover initial-detection episode was available in that cycle.

Current cohort state:

```text
ACTIVE
WAIT_NEW_POST_CUTOVER_EPISODES
```

## Artifact observability

The first activation exposed that atomic root-created research files inherited
mode `0600`. This was repaired before closeout.

Final natural runtime write:

```text
state.json          mode=0644
latest_summary.json mode=0644
```

SentinelX can read the artifacts without root.

## Mutation contract

Natural runtime summary confirms:

```text
authority=RESEARCH_ONLY
ready_mutation=false
strategy_mutation=false
profile_authority_mutation=false
target_authority_mutation=false
telegram_mutation=false
be_mutation=false
live_order_change=false
```

No canonical promotion occurred.

## Closeout verdict

```text
FINAL_STATUS=DEPLOYED_FORWARD_ACTIVE
DEPLOY_SHA=23a53f514e3b3ab6b29fa97e422b8c08fb042fa5
RUNTIME_HASH_PARITY=PASS
COMPILE=PASS
STRICT_CAUSAL_PREFIX=PASS
STALE_ENTRY_REJECTION=PASS
OWNER_CRITICAL_PATH_DECOUPLING=PASS
NATURAL_ACTIVATION=PASS
NATURAL_POST_ACTIVATION_CYCLE=PASS
FORWARD_ONLY=PASS
NO_BACKFILL=PASS
ARTIFACT_READABILITY=PASS
ERROR_COUNT=0
REGISTRATION_COUNT=0
NEXT_STATE=WAIT_NEW_POST_CUTOVER_EPISODES
READY_MUTATION=NO
STRATEGY_MUTATION=NO
PROFILE_AUTHORITY_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
SERVICE_RESTART=NO
NEW_SERVICE=NO
NEW_TIMER=NO
```

No additional implementation change is required before natural V1.1 forward
registrations begin to accumulate.
