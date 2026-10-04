# Spot V4 Weekly Macro — M9D Auto-Publish / Activation Verifier V1

Status: COMPLETE / REAL CANARY VERIFIED / BROAD AUTO-PUBLISH UNLOCKED
Date: 2026-10-04
Parent plan: docs/plans/SPOT_V4_WEEKLY_MACRO_M9_FULL_AUTOMATION_V1_20261004.md
Base SHA: 7965e0944a629be9c901369860ecb3911f79b192

## Purpose

M9D is the only M9 layer permitted to call the existing M1 publish_baseline()
path. It converts a validated M9C baseline candidate into a guarded activation
flow and verifies that the published baseline propagates through M4, Unified
Market Context and M5 presentation without authority leakage.

~~~text
M9C BASELINE CANDIDATE
→ exact canary authorization
→ M1 publish_baseline()
→ immutable baseline_id/hash activation receipt
→ wait valid_from
→ wait natural Unified BS / UMC cycle
→ verify M4 baseline identity
→ verify UMC additive-only authority
→ verify M5 presentation-only contract
→ canary verified
→ broad auto-publish may later unlock
~~~

No real production canary is performed by this implementation PR because M9B
and M9C production source/candidate artifacts are intentionally absent.

## Canary gate

The first M9D publication requires:
- SPOT_V4_MACRO_AUTO_PUBLISH explicitly enabled;
- exact candidate-specific immutable canary authorization;
- candidate still validates as SPOT_V4_MACRO_BASELINE_CANDIDATE_V1;
- M1 deterministic validation still passes.

Authorization is immutable per candidate_id, so a failed/rolled-back canary can
be replaced by a newly reasoned candidate without rewriting prior evidence.

Broad auto-publish remains blocked until:

~~~text
SPOT_V4_MACRO_M9D_CANARY_VERIFIED_V1
broad_auto_publish_unlocked = true
~~~

is written only after full M4/UMC/M5 verification.

## M1 publication receipt

Every publish records:
- activation_id;
- candidate_id;
- week_id;
- baseline_id;
- baseline_content_hash;
- candidate_content_hash;
- activated_at;
- baseline path;
- active pointer path;
- activation mode CANARY or BROAD_AUTO;
- previous active pointer;
- M1 publish status/idempotence;
- authority NONE.

Repeated processing of the same activation receipt does not republish or move
the active pointer.

## Natural-cycle verifier

Verification waits until:
1. baseline valid_from has arrived;
2. a Unified Market Context snapshot exists after activated_at;
3. M4 current_macro_context contains the exact baseline_id;
4. M4 authority remains NONE;
5. UMC macro policy remains ADDITIVE_CONTEXT_ONLY and core_context_gate=false;
6. UMC strategy/READY/Paper/Telegram/BE/LIVE mutation flags remain false;
7. M5 Live Root exposes the exact baseline with presentation_only=true and
   authority NONE.

M5 may be checked through one bounded localhost request to:
http://127.0.0.1:8877/api/v3/live-root

No external market/provider network call is introduced by M9D.

## Rollback

Hard verification mismatches automatically restore the previous active pointer
(or remove the active pointer when there was none).

Immutable baseline/audit files are retained for forensic history.

Rollback never rewrites historical M1 content.

Transient states do not rollback:
- WAIT_BASELINE_VALID_FROM
- WAIT_NATURAL_CYCLE
- WAIT_M4_UMC
- WAIT_M5_PRESENTATION

## Existing Unified BS integration

The existing M9A automation tick now invokes M9D only when
SPOT_V4_MACRO_AUTO_PUBLISH=true.

Default remains false.

When off:
- zero M9D pointer mutation;
- zero network calls;
- no activation state creation.

When on:
- first publish remains canary-gated;
- a later tick verifies the prior natural cycle;
- only one bounded localhost presentation request may occur when M4/UMC is ready.

M9D failure is isolated from canonical BS execution by the existing Macro
Automation fail-open boundary.

## Current Binance documentation review

Binance developer documentation was rechecked on 2026-10-04. Spot public
market-data access still documents GET /api/v3/klines. Recent derivatives
change-log entries do not require any M9D change.

M9D introduces no Binance endpoint, market collector or order behavior.

## Validation

~~~text
M9D targeted               = 30/30 PASS
relevant M1-M9D regression = 212/212 PASS
Python compile             = PASS
git diff --check           = PASS
~~~

Disabled M9D resource probe:

~~~text
1000 ticks total   = 3.800 ms
per tick           = 0.003800 ms
network calls      = 0
pointer mutation   = false
~~~

## Authority boundary

~~~text
decision_authority          = NONE
ready_effect                = NONE
execution_effect            = NONE

READY_MUTATION              = NO
PAPER_MUTATION              = NO
CANONICAL_TELEGRAM_MUTATION = NO
BE_MUTATION                 = NO
LIVE_ORDER_CHANGE           = NO
~~~

A real weekly canary remains mandatory before M9D may be marked fully production
verified or broad auto-publish may be enabled.

## Dark controlled-deploy closeout

M9D capability is controlled-deployed from exact Git SHA:

~~~text
DEPLOY_SHA=5a824eb4d170b19fd43be14fdb19429ed0000942
TARGETED_TESTS=30/30_PASS
RELEVANT_M1_M9D_REGRESSION=212/212_PASS
STAGE_PARITY=3/3_PASS
RUNTIME_PARITY=3/3_PASS
PY_COMPILE=PASS
DIRECT_DARK_SMOKE=PASS
NATURAL_UNIFIED_BS_CYCLE=PASS

PRE_CYCLE_DURATION_US=93951177
POST_CYCLE_DURATION_US=96976880
CYCLE_DURATION_DELTA_US=3025703

M9_ENV_FLAGS_SET=0
AUTO_PUBLISH=OFF
PRODUCTION_CANARY_AUTHORIZATION_CREATED=NO
PRODUCTION_BASELINE_CANDIDATE_CREATED=NO
M1_ACTIVE_POINTER_CREATED=NO
REAL_CANARY_EXECUTED=NO
BROAD_AUTO_PUBLISH_UNLOCKED=NO

NETWORK_CALL_COUNT_DARK=0
POINTER_MUTATION_DARK=NO
NEW_SERVICE=NO
NEW_TIMER=NO
SERVICE_RESTART=NO

READY_MUTATION=NO
PAPER_MUTATION=NO
CANONICAL_TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO

LEGACY_MACRO_SHADOW_ACTIVE=NO
HTTP_LIVE_ROOT=200
HTTP_CANDIDATE=200
HTTP_CUSTOM_SIGNAL_FEED=200

FINAL_STATUS=PASS_MACRO_M9D_DARK_CONTROLLED_DEPLOY_CANARY_PENDING
~~~

Runtime receipt:

/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_WEEKLY_MACRO_M9D-5a824eb4-20261004T033340Z/deploy.receipt.txt

M9D is deployed and verified in dark mode, but it is intentionally not marked
COMPLETE. Completion requires one real production Weekly Macro baseline
candidate, exact canary authorization, natural-cycle M4/UMC verification and
M5 presentation verification.

M9D=DEPLOYED_DARK_CANARY_PENDING
M9E=NOT_STARTED


## W41 canary reconciliation progress — 2026-10-05

The omitted OPEC+ weekend event has now been represented through the
reconciliation-only M2 recovery path without mutating M1.

event_state_id=MES-d87e6bff216be48071c6e666
official_actual_verified=YES
baseline_mutation=NO
reaction_snapshot_id=None
M7_revision=None
m9d_canary_verified.json=NOT_WRITTEN

M9D acceptance remains intentionally pending until causal post-open
transmission/reaction evidence is captured and M7 materiality is evaluated.

M9D=REAL_CANARY_OFFICIAL_EVENT_RECONCILED_WAIT_REACTION


### Natural-cycle acceptance

A post-publish natural UMC cycle consumed the reconciliation event:

NATURAL_UMC_OBSERVED_AT=2026-10-04T18:58:32.074515Z
M4_EVENT_STATE_ID=MES-d87e6bff216be48071c6e666
M4_ACTUAL_VERIFIED=YES
M4_REACTION_SNAPSHOT_ID=None
M4_PATH_STATUS=UNRESOLVED
M4_REFORECAST_REQUIRED=False
AUTHORITY=NONE/NONE/NONE

Acceptance receipt:
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1/w41_opec_reconciliation.acceptance.txt

This proves M2 reconciliation -> M4/UMC consumption works naturally. It does
not close M9D because cross-market reaction evidence is not yet available.


## Final real-canary closeout — 2026-10-05

The first production Weekly Macro canary is now fully verified.

Baseline identity:

~~~text
baseline_id=MW-2026-W41-CANARY-v1
baseline_content_hash=35cf04628bf43ac18c8ea481945fdc329146a9fe4cdfbe8346e47d98b256f7ea
activation_id=MAV-35cd23173d2cb5f5b28053ba
~~~

The weekend OPEC omission was reconciled without modifying M1:

~~~text
event_state_id=MES-d87e6bff216be48071c6e666
actual_status=OFFICIAL_VERIFIED
baseline_mutation=NO
~~~

Post-open M3 evidence:

~~~text
reaction_snapshot_id=MRS-e2f8fcdfa35dd55827f6d3a8
checkpoint=T+1H
checkpoint_offset_error_seconds=9641
oil=91.37999725341797
oil_change_from_reference=+0.2699972534179693
DXY=101.87200164794922
DXY_change_from_reference=-0.05999835205078341
US2Y=UNAVAILABLE_POST_OPEN_CASH_YIELD
US10Y=UNAVAILABLE_POST_OPEN_CASH_YIELD
~~~

Rates were not fabricated from stale Friday cash yields. Missing post-open
cash-yield evidence remained explicitly unavailable.

Deterministic M7 evaluation:

~~~text
reaction_timing=NO_REACTION
catalyst_state=UNRESOLVED
reforecast_required=false
rebase_reason=None
revision_published=NO
~~~

A subsequent natural Unified BS cycle propagated the exact reaction snapshot to
M4/UMC/M5. The activation verifier then passed and persisted:

~~~text
verification_id=MAVR-8e1729d2193346bccaf5ebff
status=PASS_ACTIVATION_VERIFIED
natural_cycle_verified=true
authority_boundary_verified=true
m5_presentation_verified=true
broad_auto_publish_unlocked=true
pointer_mutation=false
external_work_executed=false
loopback_network_call_count=1
~~~

The unlock is only an eligibility gate. No M9 environment flag was enabled by
this closeout.

Production final receipt:

/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_weekly_macro_context_v1/m9d.real_canary.final.receipt.txt

Safety boundary:

~~~text
M1_BASELINE_MUTATION=NO
ACTIVE_REVISION=NONE
READY_MUTATION=NO
PAPER_MUTATION=NO
CANONICAL_TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
LEGACY_MACRO_SHADOW_ACTIVE=NO
HTTP_LIVE_ROOT=200
HTTP_CANDIDATE=200
HTTP_CUSTOM_SIGNAL_FEED=200
FINAL_STATUS=PASS_MACRO_M9D_REAL_CANARY_COMPLETE
~~~

M9D=COMPLETE
NEXT=M9E_AUTOMATIC_M2
