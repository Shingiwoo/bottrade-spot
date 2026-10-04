# Spot V4 Weekly Macro — MACRO-M6 Alert Context V1

Status: SOURCE IMPLEMENTED / PREDEPLOY VALIDATION PASS / ROOT CUTOVER PENDING
Date: 2026-10-04
Planning base: merged PR #740
Git base at implementation start: f32b1fe28961729442c7649c3528bb10b34f6e32

## Scope

M6 reuses the accepted P7 / Custom Signal server evaluator. It does not create
a macro alert engine.

When and only when the existing evaluator increments trigger_count, the tracker
freezes a causal SPOT_V4_MACRO_ALERT_CONTEXT_V1 snapshot from the latest M4
Current Macro Context.

The frozen trigger context includes Current Macro Context identity/as-of, macro
status/regime/alignment, event risk, next event plus WIB time/countdown,
pre-priced state, reaction timing, catalyst state, BTC path state, source
freshness/degradation, and explicit NONE authority fields.

The context is persisted into the signal record, exposed in the existing Custom
Signal server feed, and rendered in the existing event-only Telegram
notification.

## Causal and alert boundary

Macro is bound after the existing alert trigger. It is not read by the existing
pre-trigger evaluator, so it cannot cause PRICE, MOVE, BS_ENTRY, BS_CONDITION or
CUSTOM_PLAN to trigger.

Macro changes are deliberately excluded from the Telegram material-change
signature. A macro-only change cannot create a Telegram send/edit.

For repeat alerts, a later real trigger may replace macro_context_at_trigger.
The lifecycle JSONL event preserves material trigger evidence. Existing alerts
that triggered before M6 are not backfilled with later macro data.

## Missing data contract

SOP-ANALISIS-CRYPTO-v2.1 requires missing macro/risk-event evidence to remain
UNAVAILABLE rather than inferred. M6 captures an explicit UNAVAILABLE context
with a degradation reason when M4 evidence is absent, future-dated, malformed,
or violates NONE authority.

## Source check

Current Binance developer documentation was rechecked before M6. M6 adds no
Binance endpoint and no market-data collector. It consumes M4 Current Macro
Context only after the existing P7 event trigger.

## Predeploy acceptance

M6 + K6 targeted: 19/19 PASS.

Focused M6/Custom-Signal/Alert2/K6 regression: 40 PASS with two pre-existing
stale assertions deselected. Both are already stale on main: one expects Custom
Signal feed schema 1.1.0 while current K6 uses 1.2.0; one expects candidate asset
alert3a1 while current main uses alert3a3.

PY_COMPILE=PASS
MACRO_POST_TRIGGER_BINDING=PASS
FUTURE_MACRO_FAIL_OPEN=PASS
UNSAFE_MACRO_AUTHORITY_FAIL_OPEN=PASS
MACRO_ONLY_TELEGRAM_MATERIAL_CHANGE=NO
SECOND_ALERT_ENGINE=NO

## Cutover

Root-only exact-SHA cutover:
deploy/weekly_macro_m6/cutover.sh

The script creates a two-file immutable Custom Signal release, switches only
custom_signal/current, performs no service restart, waits for the existing
timer's natural next cycle, verifies server/feed boundaries, and rolls back the
symlink on failed acceptance.

Production cutover remains pending until the final merged-SHA operator command
is run.

## Final production closeout

Operator root cutover completed successfully.

DEPLOY_SHA=2a88fec1b6ac917894eff4cc309777bcb1251a17
CUSTOM_SIGNAL_CURRENT=/home/coin_screener_v4_0_0_rc1_1/custom_signal/releases/2a88fec1b6ac917894eff4cc309777bcb1251a17
STAGE_PARITY=2/2 PASS
READ_ONLY_M6_PREFLIGHT=PASS
RELEASE_PARITY=2/2 PASS
NATURAL_M6_ACCEPTANCE=PASS
CUSTOM_SIGNAL_HASH_PARITY=2/2 PASS
SERVICE_RESTART=NO
CUSTOM_SIGNAL_TIMER=active/enabled
CUSTOM_SIGNAL_SERVICE=success/0
UNIFIED_BS_TIMER=active/enabled
LEGACY_MACRO_SHADOW=inactive/disabled
HTTP_LIVE_ROOT=200
HTTP_CANDIDATE=200
HTTP_CUSTOM_SIGNAL_FEED=200
SECOND_ALERT_ENGINE=NO
NEW_SERVICE=NO
NEW_TIMER=NO
MACRO_TRIGGER_AUTHORITY=NONE
MACRO_CONTEXT_BINDING=POST_TRIGGER_ONLY
MACRO_ONLY_TELEGRAM_SEND=NO
MACRO_ONLY_TELEGRAM_EDIT=NO
EXISTING_ALERT_BACKFILL=NO
CANONICAL_TELEGRAM_SIGNAL_MUTATION=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
PRESENTATION_RELEASE_UNCHANGED=YES
FINAL_STATUS=PASS_MACRO_M6_ALERT_CONTEXT_CUTOVER

Independent verification at 2026-10-04T01:06:31Z confirmed current runtime,
service/timer health, HTTP endpoints and receipt parity. One active alert,
CS#000015 GTCUSDT, already carried macro_context_at_trigger with status
UNAVAILABLE and trigger_authority=NONE. This is expected because no real
production Weekly Macro baseline is active; missing macro evidence remains
explicit rather than inferred.

Runtime receipt:
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_WEEKLY_MACRO_M6-2a88fec1-20261004T010050Z/deploy.receipt.txt

MACRO_M6=COMPLETE
