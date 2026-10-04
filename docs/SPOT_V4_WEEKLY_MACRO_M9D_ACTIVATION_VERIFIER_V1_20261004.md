# Spot V4 Weekly Macro — M9D Auto-Publish / Activation Verifier V1

Status: CONTROLLED-DEPLOYED / DARK / REAL CANARY PENDING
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


## Real weekly canary initiated — 2026-10-04

A real upcoming-week source packet and baseline canary were produced on
2026-10-04 for WIB week 2026-10-05/2026-10-11.

Source packet:

~~~text
packet_id   = MWSP-5644bf9729107a7697982db3
packet_hash = d3c1c0be3389911c33964a767973cedf0ed7af1cfae1c5087bf7667f46c47e18
source_cutoff = 2026-10-04T03:49:33.255014Z
gate_status = READY_FOR_REASONING

BTC          = COMPLETE / FRESH
calendar     = COMPLETE
US2Y         = 4.78 / COMPLETE / FRESH
US10Y        = 5.24 / COMPLETE / FRESH
DXY          = 101.93 / COMPLETE / FRESH
required_gaps= none
stale_core   = none
~~~

Verified official weekly calendar entries used:
- BEA U.S. International Trade in Goods and Services, August 2026,
  2026-10-06 08:30 ET / 19:30 WIB;
- Federal Reserve FOMC Minutes for the September 15-16 meeting,
  2026-10-07 14:00 ET / 2026-10-08 01:00 WIB.

BLS October schedule was checked and has no CPI/PPI/Employment Situation
release inside the target WIB week; CPI/PPI are scheduled for the following
week. No unsupported CPI/PPI event was inserted.

Optional oil/equity-risk/liquidity/institutional/pre-pricing evidence remained
explicitly unavailable and was not inferred.

M9C evidence:

~~~text
request_id  = MRQ-8f252a105290c74e3461bdd7
result_id   = MRR-cc536a66bd1fb7463a5dab75
candidate_id= MBC-2f64e5bffb13c2c0cf954218

baseline_id   = MW-2026-W41-CANARY-v1
baseline_hash = 35cf04628bf43ac18c8ea481945fdc329146a9fe4cdfbe8346e47d98b256f7ea
~~~

The reasoning result preserved missing optional evidence as unavailable. It
used the existing M1 schema and M9C source/hash/provenance validation.

Canary authorization and publish:

~~~text
activation_id = MAV-35cd23173d2cb5f5b28053ba
activation_mode = CANARY
M1 publish = PUBLISHED_FROZEN
active pointer = YES
decision_authority = NONE
ready_effect = NONE
execution_effect = NONE
SPOT_V4_MACRO_AUTO_PUBLISH service flag = OFF
broad auto-publish unlocked = NO
~~~

Immediate verification correctly returned:

~~~text
WAIT_BASELINE_VALID_FROM
valid_from = 2026-10-05T00:00:00+07:00
~~~

The verifier is not allowed to fake a post-valid-from timestamp. Therefore this
real canary is published but cannot be marked verified before the target week
begins.

FINAL_CANARY_STATUS = PUBLISHED_WAIT_BASELINE_VALID_FROM
