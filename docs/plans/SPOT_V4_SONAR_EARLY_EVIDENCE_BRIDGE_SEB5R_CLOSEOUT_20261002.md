# SPOT V4 — SONAR EARLY EVIDENCE BRIDGE SEB-5R CLOSEOUT

Date: 2026-10-02
Status: **SOURCE COMPLETE / VALIDATED / RUNTIME ACTIVATION DEFERRED**

## 1. Scope

SEB-5R repairs the explainability gap found by SEB-5:

```text
Canonical BS READY
!=
PAPER-active READY
```

The repair is presentation/read-model only.

It does not alter:

```text
discovery
lane
strategy/profile
entry qualification
anti-chase
canonical READY
PAPER admission
PAPER lifecycle
Telegram
BE
LIVE orders
```

Authority remains:

```text
decision_authority=NONE
execution_effect=NONE
presentation_only=true
```

## 2. Source baseline

```text
BASE_MAIN_SHA=dc385bab3d3eebd7cd908b6c384553f0c06afbd8
BRANCH=fix/spot-v4-seb5r-consumer-state-20261002
```

SEB-5 audit:

```text
docs/plans/SPOT_V4_SONAR_EARLY_EVIDENCE_BRIDGE_SEB5_AUDIT_20261002.md
```

## 3. Consumer-state explanation contract

New presentation-only model:

```text
SPOT_V4_CONSUMER_STATE_EXPLANATION_V1
schema_version=1.0.0
```

Exact join is mandatory:

```text
signal_id
+ opportunity_id
+ generation_id
+ symbol
```

Symbol-only join is forbidden.

The bounded block exposes:

```text
canonical_plan_status
canonical_ready
canonical_plan_geometry_available

paper_signal_present
paper_admission_state
paper_position_state
paper_rejection_reasons

fast_admission_lifecycle_state
current_fast_strength_episode_id
pending_decision_state
consumer_actionability_state

exact_identity_complete
exact_identity_match
source_errors
```

It does not copy the full PAPER rejected backlog to the browser root.

## 4. Source ownership

The explanation block joins existing persisted sources only:

```text
SPOT_V4_CANONICAL_BS_PLAN_READY_V1
SPOT_V4_CANONICAL_SIGNAL_DEV_PAPER_V1
SPOT_V4_FAST_ADMISSION_LIFECYCLE_V1
SPOT_V4_FAST_READY_PENDING_DECISION_V1
```

The lifecycle and pending-decision sources must match the same
`latest_status.json.evaluated_at` snapshot. A snapshot mismatch fails open for
explainability and cannot affect canonical BS/PAPER.

Only lifecycle/pending rows with:

```text
decision_authority=NONE
execution_effect=NONE
```

are eligible for the read model.

## 5. Canonical geometry boundary

SEB-5 proved that canonical geometry can exist even when the downstream PAPER
consumer does not own an active READY plan.

SEB-5R therefore exposes only:

```text
canonical_plan_geometry_available=true|false
```

for explainability.

It does **not** copy canonical entry/SL/TP geometry into an actionable plan
surface.

Existing actionability remains unchanged:

```text
ENTRY NOW
requires
ready_pending_positions
+ position_state=READY
+ exact current identity
+ valid entry_reference
+ valid invalid_below
+ >=1 valid target
```

The lazy `extended_targets` section still reads only current real
`OPEN`/`READY` PAPER plan geometry.

## 6. HEMI acceptance fixture

A read-only probe against current persisted production research data produced:

```text
HEMIUSDT

opportunity_id=UO-1b6370576ee86a534606
generation_id=UG-500ee0eb809315a5caf5
signal_id=BSP-728cb4772399f040d8f064c4

canonical_plan_status=CANONICAL_READY
canonical_ready=true
canonical_plan_geometry_available=true

paper_signal_present=false
paper_admission_state=SUPPRESSED
paper_rejection_reasons=[
  SONAR_DECISION_MISSING
]

fast_admission_lifecycle_state=HISTORICAL_GENERATION_INACTIVE
current_fast_strength_episode_id=null
pending_decision_state=NONE

consumer_actionability_state=PAPER_ADMISSION_SUPPRESSED
exact_identity_complete=true
exact_identity_match=true
```

Candidate Detail can now explain conceptually:

```text
Canonical Geometry = AVAILABLE · NOT ENTRY AUTHORITY
PAPER Admission = SUPPRESSED
PAPER Reason = SONAR_DECISION_MISSING
Current FAST Episode = NONE
Entry Now = NO
```

Next condition:

```text
wait a new current FAST-strength episode + fresh exact Sonar decision
do not reuse stale Canonical READY
require a new causal/current qualification path
```

## 7. MOVR stale-identity control

Current live MOVR changed identity/state after the SEB-5 packet.

The current context observed during SEB-5R is:

```text
current canonical plan_status=WAIT_TARGET_EXIT_PLAN
canonical_ready=false
consumer_actionability_state=CURRENT_BS_NOT_CANONICAL_READY
pending_decision_state=NONE
```

Historical MOVR pending/READY identities are not attached to the new current
opportunity because all four identity fields must match.

This preserves the SEB-5 stale-rearm protection.

## 8. Terminal consumer fixture

Regression fixture verifies:

```text
Canonical READY
+ exact persisted PAPER signal
+ position_state=CLOSED_PRE_TP1_FAILURE
→ paper_admission_state=ADMITTED
→ consumer_actionability_state=PAPER_TERMINAL
→ Entry Now=NO
```

A terminal PAPER signal cannot be treated as re-entry authority.

## 9. Candidate Detail changes

The Early Evidence section may now show:

```text
Canonical Geometry
PAPER Admission
PAPER Position
PAPER Reason
FAST Admission Lifecycle
Current FAST Episode
Pending Decision
Consumer State
```

For exact HEMI-like suppression:

```text
Status=CANONICAL READY · PAPER SUPPRESSED
Entry Now=NO
Main Reason=PAPER admission suppressed · SONAR_DECISION_MISSING
```

For terminal consumer state:

```text
Status=CANONICAL READY · PAPER TERMINAL
Entry Now=NO
```

If the new explanation source is absent, the prior SEB-4 fail-safe behavior is
preserved.

## 10. Cache/freshness behavior

The presentation producer fingerprint now also includes:

```text
fast_admission_lifecycle.json
fast_ready_pending_decision.json
```

so consumer-state explanation cannot remain cached after those exact persisted
sources change.

Static JS cache-buster advances:

```text
app.js?v=10a39
→ app.js?v=10a40
```

## 11. Validation

The host does not currently provide the `pytest` package in either tested
runtime venv. No package was installed.

Validation therefore used the same test functions directly through the
presentation venv, including explicit fixture substitutes for the five tests
that normally use `monkeypatch` / `tmp_path`.

Results:

```text
SEB-5R tests                    = 7 / 7 PASS
SEB-4 compatibility            = 9 / 9 PASS
SEB-3 compatibility            = 5 / 5 PASS
additional UI regressions      = 98 / 98 PASS
fixture-backed regressions     = 5 / 5 PASS

TOTAL                          = 124 / 124 PASS

Node syntax                    = PASS
Python compile                 = PASS
git diff --check               = PASS
live read-only HEMI probe      = PASS
live MOVR current-state probe  = PASS
```

No production package was installed.

## 12. Binance API review

The official Binance Spot API changelog was rechecked before closeout.

Latest official production changelog timestamp observed:

```text
Last Updated: 2026-09-18
```

The current Binance changes concern API/SBE/FIX lifecycle and related exchange
API behavior. SEB-5R changes no Binance endpoint, request weight, signing,
market-data subscription, order behavior, or exchange execution semantics.

## 13. Runtime/deploy state

This repair is source-complete only.

SEB-4/SEB-5 architecture still has:

```text
production Early Evidence runtime directory = NOT DEPLOYED
external-intel Early Evidence runner hook    = NOT PRESENT
production activation                         = DEFERRED_TO_SEB7
```

Therefore SEB-5R must not independently activate the Early Evidence chain or
restart production services.

## 14. Safety verdict

```text
SEB5R_SOURCE_STATUS=PASS

EXACT_CONSUMER_IDENTITY_JOIN=PASS
HEMI_SUPPRESSION_EXPLANATION=PASS
MOVR_STALE_IDENTITY_GUARD=PASS
TERMINAL_PAPER_GUARD=PASS
ACTIVE_READY_AUTHORITY_UNCHANGED=PASS

THRESHOLD_CHANGE=NO
ANTI_CHASE_CHANGE=NO
QUALIFICATION_CHANGE=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
SERVICE_RESTART=NO
PRODUCTION_RUNTIME_ACTIVATION=NO
```

## 15. Next exact task

SEB-5 no longer blocks the planned sequence.

Next stage:

```text
SEB-6 — forward validation
```

SEB-6 must preserve the existing plan:

```text
freeze activation watermark
collect lead-lag + false-attention metrics
no threshold tuning from the same forward cohort
verdict:
KEEP_SHADOW / REPAIR / PROMOTE_PRESENTATION_ONLY / RETIRE
```

Exact-SHA production activation remains SEB-7.


---

## Final merge provenance

```text
IMPLEMENTATION_PR=#581
IMPLEMENTATION_COMMIT=a36ceac2c5dffc35b5df72b306de545e0a506b73
IMPLEMENTATION_MERGE_SHA=1556529d33b30a4ea870bd0313dfbdad41ff3c4b
MERGED_TO_MAIN=YES

RUNTIME_CUTOVER=NO
SERVICE_RESTART=NO
PRODUCTION_EARLY_EVIDENCE_ACTIVATION=DEFERRED_TO_SEB7
```
