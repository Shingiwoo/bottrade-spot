# SPOT V4 — SONAR EARLY EVIDENCE BRIDGE SEB-7 FINAL CLOSEOUT

Date: 2026-10-02

Status: **PASS / EXACT-SHA PRODUCTION ACTIVATED**

## 1. Final deployment identity

```text
INITIAL_DEPLOY_SHA=dd4fbc3c438d3fd35e7dded28f3e6a4b7a6d3947
INITIAL_ATTEMPT=SAFE_AUTO_ROLLBACK

RETRY_FIX_PR=#590
DEPLOY_SHA=8d5dffa1a93d0661388916586848bacbba306d40

DEPLOYMENT_DIR=
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_SEB7_EARLY_EVIDENCE-8d5dffa1-20261001T230917Z

RECEIPT=
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_SEB7_EARLY_EVIDENCE-8d5dffa1-20261001T230917Z/deploy.receipt.txt

FINAL_STATUS=PASS_SEB7_EARLY_EVIDENCE_EXACT_SHA_CUTOVER
```

## 2. First-attempt correction

The first root attempt reached HTTP acceptance after already passing:

```text
CORE_RUNTIME_PARITY=6/6
EARLY_BRIDGE_RUNTIME_ACCEPTANCE=PASS
WEB_RELEASE_PARITY=21/21
```

It then failed an over-strict deployment-harness assertion that required an
`entry_now=false` field on compact Early Evidence rows.

That field is intentionally absent from the compact read model. The actual
authority contract is:

```text
attention_only=true
entry_now != true
decision_authority=NONE
execution_effect=NONE
automatic_promotion=false
ready_mutation=false
paper_mutation=false
telegram_mutation=false
be_mutation=false
live_order_change=false
```

Auto-rollback restored the prior presentation and removed the partially
deployed Early Evidence runtime/state.

Therefore the first-attempt watermark:

```text
2026-10-01T22:52:01.846050Z
```

is invalid and is not part of the production forward cohort.

## 3. Retry V2 predeploy validation

Exact retry SHA:

```text
8d5dffa1a93d0661388916586848bacbba306d40
```

Detached validation:

```text
DETACHED_UI_SEB7=24/24 PASS
DETACHED_CORE=40/40 PASS
TOTAL=64/64 PASS

CUTOVER_SCRIPT_PROVENANCE=PASS
CORE_STAGE_PARITY=6/6 PASS
WEB_STAGE_PARITY=21/21 PASS
PRESENTATION_READ_ONLY_PREFLIGHT=PASS
```

## 4. Exact runtime parity

Post-deploy audit verified:

```text
CORE_RUNTIME_HASH_PARITY=6/6 PASS
WEB_RUNTIME_HASH_PARITY=21/21 PASS
```

The production presentation symlink is:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/current
→
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/
8d5dffa1a93d0661388916586848bacbba306d40
```

Deployed research/runtime components are present:

```text
Early Evidence bridge core = PRESENT
Forward validator core      = PRESENT
Early Evidence state        = PRESENT
Forward validator state     = PRESENT
```

## 5. Production forward watermark

The first successful retry V2 research cycle created the real production
forward activation watermark:

```text
FORWARD_ACTIVATION_WATERMARK=
2026-10-01T23:09:25.097436Z
```

Initial forward state:

```text
EXTERNAL_DETECTION_COUNT=0
RESOLVED_2H=0
RESOLVED_6H=0
FALSE_ATTENTION_RATE=None

VERDICT=KEEP_SHADOW
VERDICT_REASON=WAIT_FORWARD_SAMPLE
AUTOMATIC_PROMOTION=FALSE
```

This is correct anti-backfill behavior.

Existing historical Early Evidence episodes were retained by the bridge but
were not relabeled as forward evidence.

## 6. Natural scheduler continuation

The first successful production watermark was created at:

```text
2026-10-01T23:09:25.097436Z
```

Without restarting Unified BS or Signal Dev/PAPER, the persisted bridge and
forward validator were subsequently evaluated again at:

```text
bridge evaluated_at = 2026-10-01T23:09:48.583796Z
forward evaluated_at = 2026-10-01T23:09:49.386837Z
```

The state still contained exactly:

```text
activation_watermark=2026-10-01T23:09:25.097436Z
registrations=0
```

This proves the watermark survives a later natural research cycle and is not
reset per run.

The validator later advanced again without resetting the cohort:

```text
forward evaluated_at=2026-10-01T23:10:56.880943Z
activation_watermark=2026-10-01T23:09:25.097436Z
registrations=0
```

The live presentation source also continued to advance:

```text
root source_evaluated_at=2026-10-01T23:12:46.178617Z
```

## 7. Early Evidence production state

First successful deployment cycle:

```text
EPISODES_RETAINED=359
FRESH_EPISODES=3
PERSISTENT_EPISODES=134
MULTI_HIT_EPISODES=78

CURRENT_BS_JOINED=181
CURRENT_BS_ABSENT=178
CURRENT_BS_UNKNOWN=0
CURRENT_GENERATION_JOINED=13
CURRENT_READY=4
```

HTTP acceptance after presentation cutover:

```text
HTTP_ACCEPTANCE=PASS
EARLY_BOARD_ROWS=20
READY_PENDING=0
OPEN_POSITIONS=1
```

The Early Evidence board rows remain attention-only.

## 8. Live authority audit

A post-deploy live API audit verified:

```text
root decision_authority=NONE
root execution_effect=NONE
root be_connected=false

early_rows=20
early_authority_bad=[]

LIVE_HTTP_AUTHORITY=PASS
```

Every Early Evidence board row satisfied:

```text
attention_only=true
entry_now != true
decision_authority=NONE
execution_effect=NONE
automatic_promotion=false
ready_mutation=false
paper_mutation=false
telegram_mutation=false
be_mutation=false
live_order_change=false
```

## 9. Safety boundary

Final runtime safety:

```text
UNIFIED_BS_TIMER=active
PAPER_TIMER=active
FRESH_ROTATION_WEB=active
BE_TIMERS_ENABLED=0

UNIFIED_BS_RESTART=NO
SIGNAL_DEV_RESTART=NO
FRESH_ROTATION_WEB_RESTART=YES

NEW_SCHEDULER=NO
THRESHOLD_CHANGE=NO
ANTI_CHASE_CHANGE=NO

READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

## 10. Rollback artifact

The generated rollback script exists:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_SEB7_EARLY_EVIDENCE-8d5dffa1-20261001T230917Z/rollback.sh
```

Metadata:

```text
owner=root:root
mode=0700
```

A non-root SentinelX check initially reported it as non-executable/missing
because the file is intentionally executable only by root. Direct metadata
inspection confirmed it exists.

## 11. Final SEB-7 verdict

```text
SEB7_FINAL_STATUS=PASS

EXACT_SHA_DEPLOY=PASS
CORE_RUNTIME_PARITY=6/6 PASS
WEB_RUNTIME_PARITY=21/21 PASS

EARLY_EVIDENCE_RUNTIME=ACTIVE
FORWARD_VALIDATOR_RUNTIME=ACTIVE

PRODUCTION_WATERMARK=
2026-10-01T23:09:25.097436Z

WATERMARK_PERSISTENCE_AFTER_NEXT_CYCLE=PASS
HISTORICAL_BACKFILL_AS_FORWARD=NO

HTTP_AUTHORITY=PASS
BS_TIMER=ACTIVE
PAPER_TIMER=ACTIVE
BE_TIMERS_ENABLED=0

TRADING_AUTHORITY_CHANGE=NO
```

## 12. Operational state after SEB-7

The Early Evidence bridge is now production-active as a research/presentation
attention layer.

The forward validator is also production-active but remains:

```text
KEEP_SHADOW
WAIT_FORWARD_SAMPLE
```

It must not be tuned using the same forward cohort.

The next operational work is no longer a deployment phase.

Next task:

```text
collect forward cohort
→ wait for resolved_6h sample
→ review lead-lag / false-attention / progression
→ KEEP_SHADOW / REPAIR / PROMOTE_PRESENTATION_ONLY / RETIRE
```

Current minimum review gate remains:

```text
MIN_REVIEW_RESOLVED_6H=30
```

No automatic promotion is permitted.


---

## Final Git provenance

```text
SEB7_CLOSEOUT_PR=#592
SEB7_CLOSEOUT_SOURCE_COMMIT=8f7ff8abc0c6b946a6f5d8f0c7a8037a447b1e41
SEB7_CLOSEOUT_MERGE_SHA=bcc9cd6e9c06c5402e2a2e479fe2bfdb3f5c290f
MERGED_TO_MAIN=YES

RUNTIME_DEPLOY_SHA=8d5dffa1a93d0661388916586848bacbba306d40
SEB7_FINAL_STATUS=PASS
```
