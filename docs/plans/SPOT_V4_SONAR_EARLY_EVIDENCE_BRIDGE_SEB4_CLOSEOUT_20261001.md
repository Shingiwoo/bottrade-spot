# SPOT V4 — SONAR EARLY EVIDENCE BRIDGE SEB-4 CLOSEOUT

Date: 2026-10-01
Status: **SEB-4 SOURCE COMPLETE / MERGED / RUNTIME ACTIVATION DEFERRED**

## 1. Provenance

```text
IMPLEMENTATION_PR=#578
IMPLEMENTATION_MERGE_SHA=f23259eccc3350cba7aadcafc2de83da1bd50a95
IMPLEMENTATION_COMMIT=cb3b071faab148458ea27882f8af28b8fd4612c1
SOURCE_BASE_BEFORE_IMPLEMENTATION=ef9674eaae2c861195e2d2031e3c8a076b5f3ee7

RUNTIME_CUTOVER=NO
SERVICE_RESTART=NO
NEW_SCHEDULER=NO

THRESHOLD_CHANGE=NO
ANTI_CHASE_CHANGE=NO
LANE_CHANGE=NO
STRATEGY_PROFILE_CHANGE=NO
QUALIFICATION_CHANGE=NO
READY_AUTHORITY_CHANGE=NO
PAPER_CHANGE=NO
TELEGRAM_CHANGE=NO
BE_CHANGE=NO
LIVE_ORDER_CHANGE=NO
```

Early Evidence production activation remains deferred to SEB-7.

## 2. Scope completed

SEB-4 extends Candidate Detail with bounded Early Evidence explainability.

The basic detail can now answer:

```text
External Detected
External First Seen
External Peak
External Persistence
External Freshness

Internal Detected
Internal First Seen
Internal Peak
Internal Current

Current BS Candidate
Current Gate

Entry Now
Status
Main Reason
Next Condition
```

The lazy Detection Evidence panel additionally exposes separate source-observed,
runtime-ingested and bridge-observed clocks plus current causal BS join state.

No raw Telegram history was added to the root payload.

## 3. Causal identity

Early-Evidence-only Decision Board rows may now open Candidate Detail while
remaining attention-only.

Candidate selection identity includes:

```text
symbol
episode_id
opportunity_id when available
generation_id when available
signal_id when available
plan_hash when available
```

An existing `episode_id` must match during selection reconciliation and deep
detail validation. The UI must not silently rebind an Early Evidence detail row
by symbol alone.

## 4. Internal first-seen policy

The exact causal rule is preserved:

```text
internal_first_seen_at = null
internal_first_seen_status = NOT_AVAILABLE_CAUSALLY
```

when historical internal first detection cannot be proven.

Candidate Detail must not substitute:

```text
bridge first-seen
latest internal snapshot
internal peak time
current Sonar time
current BS time
```

for the missing historical timestamp.

`internal_bridge_first_seen_at` remains a separate bridge-observation clock.

## 5. Actionability authority

Early Evidence remains:

```text
decision_authority=NONE
execution_effect=NONE
attention_only=true
```

External-only:

```text
Entry Now=NO
Reason=WAIT CURRENT BS QUALIFICATION
```

Current BS blocker:

```text
Entry Now=NO
Reason=Current BS blocker · <blocker>
```

A current BS mirror may report:

```text
current_bs_status=CANONICAL_READY
current_plan_available=true
current_ready=true
```

but this mirror is not sufficient for `ENTRY NOW`.

The existing current real plan contract still requires:

```text
ready_pending_positions
+ position_state=READY
+ current identity
+ valid entry_reference
+ valid invalid_below
+ at least one valid target
```

If mirror READY exists but exact current real geometry is absent:

```text
Entry Now=NO
Status=READY MIRROR · PLAN GEOMETRY NOT AVAILABLE
```

No plan geometry is synthesized from Early Evidence.

## 6. Peak/current separation

Candidate Detail keeps peak evidence and current state separate.

A later:

```text
NORMAL
WATCH
EXTENDED
BUILDING
```

state cannot erase a previously retained peak.

Likewise, historical peak evidence is never presented as if it were current.

## 7. Live-data isolated probe

Temporary probe:

```text
/mnt/spot/ext/tmp/seb4_live_probe
```

Bridge summary during validation:

```text
EPISODES_RETAINED=281
FRESH_EPISODES=9
PERSISTENT_EPISODES=109
MULTI_HIT_EPISODES=62
CURRENT_BS_JOINED=149
CURRENT_BS_ABSENT=132
CURRENT_BS_UNKNOWN=0
CURRENT_GENERATION_JOINED=14
CURRENT_READY=7
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
```

### HEMI

```text
episode_id=EE-fa5aaaf295725ce1b218
external_first_seen_at=2026-10-01T10:35:09Z
external_peak_at=2026-10-01T11:01:15Z
external_event_count=3
external_persistent=true

internal_first_seen_at=null
internal_first_seen_status=NOT_AVAILABLE_CAUSALLY
internal_peak_state=ARMED

current internal:
micro_state=NORMAL
sonar_state=ARMED
activity_state=REACCELERATION
attention_score=58

current_opportunity_id=UO-1b6370576ee86a534606
current_generation_id=UG-500ee0eb809315a5caf5
current_bs_status=CANONICAL_READY
current_plan_available=true
current_ready=true
```

At the same probe the current presentation snapshot did not expose exact HEMI
READY plan geometry through `ready_pending_positions`.

Therefore the correct Candidate Detail behavior is:

```text
Entry Now=NO
Status=READY MIRROR · PLAN GEOMETRY NOT AVAILABLE
```

This discrepancy is preserved for SEB-5 mismatch audit. SEB-4 does not repair it
by fabricating geometry.

### MOVR

```text
episode_id=EE-71d0ce4e1d15b1e88f27
external_first_seen_at=2026-10-01T04:46:59Z
external_peak_at=2026-10-01T07:12:23Z
external_event_count=51
external_persistent=true

internal_first_seen_at=null
internal_first_seen_status=NOT_AVAILABLE_CAUSALLY

current internal:
micro_state=BUILDING
micro_rank_1m=6
sonar_state=WATCH
activity_state=EXTENDED
attention_score=23
extension_flag=HIGH_24H_EXTENSION

current_opportunity_id=UO-8308baa58f531fd128c2
current_generation_id=null
current_bs_status=WAIT_TARGET_EXIT_PLAN
current_blocker=PHASE5_NOT_ENTRYABLE
current_plan_available=false
current_ready=false
```

The fresh temporary bridge was initialized for the probe, so its
`internal_peak_state=BUILDING` must not be interpreted as a reconstruction of
the exact historical internal peak. The exact internal episode-first timestamp
remains unavailable.

## 8. Validation

After synchronizing to the latest implementation source base:

```text
relevant direct regression     154 / 154 PASS
parameter fixtures               4 /   4 PASS
TOTAL                           158 / 158 PASS

post-latest-main:
SEB-4 core                       9 /   9 PASS
SEB-3 compatibility              5 /   5 PASS

Node syntax                     PASS
Python compile                  PASS
git diff --check                PASS
live HEMI/MOVR isolated probe   PASS
```

Two Sonar atomic-hygiene tests initially failed only because they were invoked
from the UI virtualenv, which does not contain the screener dependency
`pandas`. Re-running those tests with the runtime screener virtualenv produced:

```text
3 / 3 PASS
```

No package was installed and no environment was mutated.

## 9. Runtime state

SEB-4 is merged source only.

Production still has:

```text
Early Evidence runtime directory = NOT DEPLOYED
external-intel Early Evidence runner hook = NOT PRESENT
```

The active presentation release is still the existing immutable release until
SEB-7 exact-SHA activation.

## 10. Next exact task

```text
SEB-5 — MISMATCH AUDIT
```

Audit relationships:

```text
Market Movers
↔ External Early Evidence
↔ Internal Sonar / Micro
↔ Rotation
↔ Trade Decision Board
↔ Candidate Detail
↔ current READY source
```

Primary live discrepancy to classify first:

```text
HEMI:
Early Evidence mirrors current CANONICAL_READY
but current presentation does not expose exact READY plan geometry
```

SEB-5 must classify the reason without relaxing gates or synthesizing a plan.
