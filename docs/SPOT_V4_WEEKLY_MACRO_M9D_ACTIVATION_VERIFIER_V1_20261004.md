# Spot V4 Weekly Macro — M9D Auto-Publish / Activation Verifier V1

Status: IMPLEMENTED / PREDEPLOY VALIDATION PASS / DARK / REAL CANARY PENDING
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
