# Spot V4 — K8 Final Production Acceptance

Status: **PASS / PRODUCTION ACCEPTED**  
Acceptance date: **2026-10-04**  
Accepted runtime SHA: `ceaf74abb1c35ad6f7f71330fd95d5b946f48f26`

## Scope

This is the final production acceptance record for the implementation sequence:

```text
K1 Candidate Reconciliation
K2 Omission Guard + Primary Four
K3 Window-Aware Live Funnel
K4 WHY / BLOCKER / NEXT
K5 One-Click Blocker Alert
K6 Alert UX Truthfulness
K7 optional enrichment — not required
K8 production acceptance
```

No code deployment is performed by K8. K8 validates the already deployed exact
K6 runtime and closes the plan when all acceptance gates pass.

## Accepted production runtime

```text
CURRENT_PRESENTATION=
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/ceaf74abb1c35ad6f7f71330fd95d5b946f48f26

CURRENT_CUSTOM_SIGNAL=
/home/coin_screener_v4_0_0_rc1_1/custom_signal/releases/ceaf74abb1c35ad6f7f71330fd95d5b946f48f26
```

## Exact-SHA parity

```text
K8_RUNTIME_SYMLINKS=PASS
K8_WEB_HASH_PARITY=40/40_PASS
K8_CUSTOM_SIGNAL_HASH_PARITY=2/2_PASS
K8_SOURCE_COMPILE=PASS
```

Both runtime surfaces match the accepted Git source for the deployed K6 SHA.

## Regression

```text
K8_K1_K6_FOCUSED_ASSERTIONS=40/40_PASS
K8_ONE_SAND_GLMR_AI_REGRESSION=PASS
```

The ONE/SAND/GLMR/AI fixture confirms:

- invalid current candidates are not promoted;
- extended/chase candidates do not pad Primary-4;
- valid re-entry candidates can remain selected;
- history-only candidates cannot contaminate current priority;
- empty Primary slots remain empty when no qualified current candidate exists.

## Live acceptance

```text
K8_HTTP_INDEX=200
K8_HTTP_CANDIDATE_WORKSPACE=200
K8_HTTP_LIVE_ROOT=200
K8_HTTP_CUSTOM_SIGNAL_FEED=200

K8_PRIMARY_SHORTLIST_SLOTS=4
K8_PRIMARY4_SELECTED=4
K8_OMITTED_WITHOUT_REASON=0
K8_WEAK_PADDING=NO
K8_NEW_DECISION_SCORE=NO
K8_WHY_BLOCKER_NEXT=PASS
K8_AUTHORITY_BOUNDARY=PASS
```

Candidate counts are dynamic. The acceptance invariant is four available priority
slots, no weak padding, and zero protected candidates omitted without an explicit
reason.

## Window-aware presentation

```text
K8_MARKET_WINDOW_PRIOR_DISPLAY=YES
K8_NEW_WIB_SHADOW=NO
K8_LIVE_PRIMARY4_FILTER_SURFACE=YES
K8_CANDIDATE_WORKSPACE_DEEP_OWNER=YES
```

Existing historical WIB priors remain context-only and do not create BUY/NO-BUY
authority.

## P7 alert acceptance

```text
K8_ONE_CLICK_BLOCKER_ALERT=YES
K8_P7_FEED_SCHEMA=1.2.0
K8_P7_SERVER_EVALUATION_REUSED=YES
K8_TELEGRAM_EVENT_ONLY=YES
K8_ARMED_SENDS_TELEGRAM=NO
K8_SIGNAL_DEV_MIXED=NO
K8_P7_TIMER_COUNT=1
```

The existing P7 durable server evaluator remains the sole alert engine. Web is a
presentation/delivery surface; Telegram is event-only.

## Infrastructure / authority invariants

```text
K8_NEW_TIMER=NO
K8_NEW_SCHEDULER=NO
K8_NEW_ALERT_ENGINE=NO
K8_NEW_TELEGRAM_TOPIC=NO

DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
CANONICAL_READY_MUTATION=NO
PAPER_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

## Deployment trail

```text
K1 a251aaecf316671e49a30a8df9306f1a8f6ed765
K2 b2b6eb9714166df3809d5002ea6c92cc4b434c16
K3 cc3b7fe6d9deb4ee0d201eb1d3726a68e2ba9836
K4 36a97971a7bb627fad41b37cb204c92eba256a32
K5 edeb7b543bff13f6ac56672bb99abd8d4459b7ea
K6 ceaf74abb1c35ad6f7f71330fd95d5b946f48f26

K8_K1_K6_DEPLOY_RECEIPTS=6/6_PASS
```

Final audit receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/audits/SPOT_V4_K8_FINAL_ACCEPTANCE-ceaf74ab-20261003T221341Z/acceptance.receipt.txt`

## Final verdict

```text
FINAL_STATUS=PASS_K8_PRODUCTION_ACCEPTANCE
```

K1–K8 is closed. Optional K7 enrichment remains independent and must not be
treated as a blocker or implicit follow-on deployment.
