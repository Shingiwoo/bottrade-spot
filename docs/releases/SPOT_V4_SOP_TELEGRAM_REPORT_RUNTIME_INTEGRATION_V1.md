# Spot V4 SOP / Telegram / Report Runtime Integration V1

Status: **DEPLOYED / RUNTIME VALIDATED / WAIT_NATURAL_PUBLIC_EPISODE**

Date: 2026-09-20

Base: main@10978861f2393e688d3ec8ebf1f6a27349fc3156

## Change ID

~~~text
CHANGE_ID = SPOT_V4_SOP_TELEGRAM_REPORT_RUNTIME_INTEGRATION_V1
SECTOR_OWNER = TELEGRAM + READ_ONLY_ANALYSIS_REPORTING
CHANGE_TYPE = PRESENTATION_REPORTING_RUNTIME_PROMOTION
CANONICAL_BEHAVIOR_CHANGE = YES_PRESENTATION_ONLY
TRADING_SEMANTICS_CHANGE = NO
~~~

P2 is already finalized FAIL. This release does not promote P3, profile, entry,
target, READY or execution logic.

## Components

~~~text
SOP_ANALYSIS_PACKET_V1_2
TELEGRAM_PRESENTATION_V2
SPOT_V4_TELEGRAM_SIGNAL_LIFECYCLE_V3
SPOT_V4_PUBLIC_EPISODE_V3_SINGLE_MESSAGE_PRESENTATION_V2
SIGNAL_PERFORMANCE_REPORT_V1
SPOT_V4_SIGNAL_PERFORMANCE_REPORT_DISPATCHER_V1
~~~

## Telegram lifecycle

~~~text
PUBLIC_EPISODE = FIRST_PUBLICATION_WINS

READY
  -> create/adopt one entry_message_id

TP1..TP10
RUNNER
CLOSED / INVALID
  -> edit the same entry_message_id

new update_message_id
  -> FORBIDDEN
~~~

Pre-cutover public episodes are not mass rewritten. They migrate only when a
material target/terminal event occurs at-or-after the deployment cutover.

Public V2 topics:

~~~text
👀 DETEKSI
🟠 PEMANTAUAN
🔥 SIAP ENTRY
📊 LAPORAN
⚙️ SISTEM
~~~

Standalone public 📈 UPDATE, 📕 CLOSED, and 🟣 POTENSI KENAIKAN BESAR are
retired by the controlled deployment. MAJOR_MOVER_CANDIDATE remains internal
research/classification evidence.

## Report semantics

One signal contributes at most one performance outcome:

~~~text
highest target reached
OR
SL loss when invalidated before TP1
~~~

Closed reporting buckets are explicit:

~~~text
TP outcome
SL before TP1
Closed after TP
Other closed
~~~

A signal that reaches TP and later invalidates is Closed after TP; its
performance contribution is the highest reached target only.

This is NET SIGNAL PERFORMANCE, not realized paper PnL.

## Latest historical regression

Read-only current VPS dataset:

~~~text
decision snapshots                 = 41
packet pairs                       = 41
errors                             = 0
AVAILABLE_CAUSAL_SOURCE_JOIN       = 36
NOT_AVAILABLE_EXACT_CAUSAL_JOIN    = 5

Telegram single-message render     = 41/41
SOP packet parity                  = PASS
causal context parity              = PASS
target return parity               = PASS
target hit-time parity             = PASS

open + closed = total              = PASS
TP cumulative monotonic            = PASS
highest bucket sum = total         = PASS
no signal double count             = PASS
SL-before-TP1 accounting           = PASS
closed outcome buckets reconcile   = PASS
~~~

Snapshot counts at validation:

~~~text
total signals    = 41
closed           = 40
open             = 1
SL before TP1    = 33
closed after TP  = 7
TP reached any   = 8
~~~

Net Signal Performance at this snapshot was +24.5712965902%. This is a
reporting metric only.

## Regression

After rebasing to current main:

~~~text
targeted integration = 33 / 33 PASS
full repository suite = 1621 / 1621 PASS
~~~

The work also corrected stale tests that still asserted pre-G0 documentation
policy, older Monitoring Context V5/V5.1 constants, and a pre-refactor research
feed path. Those failures were reproduced on unmodified main before correction.

## Controlled deployment plan

~~~text
retire public timer:
  spot-v4-major-mover-telegram-v1.timer

activate replacement:
  spot-v4-signal-performance-report-v1.timer

expected Spot timer count:
  12 -> 12
~~~

The replacement dispatcher continues Major Mover research with
telegram_enabled=False, preserving internal evidence while retiring its public
route.

The Multi-Strategy service unit switches from the runtime-only Public Episode
V2 wrapper to the Git-owned V3 wrapper.

Deployment must use:

~~~text
scripts/deploy_spot_v4_sop_telegram_report_v1.sh <exact-merged-sha>
~~~

Rollback:

~~~text
scripts/rollback_spot_v4_sop_telegram_report_v1.sh <deployment-backup-dir>
~~~

## Safety invariants

~~~text
STRATEGY_CHANGE        = NO
ENTRY_CHANGE           = NO
TARGET_POLICY_CHANGE   = NO
READY_CHANGE           = NO
P3_PROMOTION           = NO
BE_CHANGE              = NO
LIVE_ORDER_CHANGE      = NO
HISTORICAL_BACKFILL    = NO
~~~

## Forward acceptance

Deterministic tests are required before deploy, but are not natural evidence.

Post-deployment natural acceptance:

~~~text
REPORT_DAILY_DISPATCH >= 1

NEW_PUBLIC_EPISODE_READY >= 1
READY_MESSAGE_CREATE = 1
TP_UPDATE_NEW_MESSAGE = 0
DUPLICATE_READY = 0

on first natural TP/terminal event:
TP_EDIT_SAME_MESSAGE = YES
CLOSED_NEW_MESSAGE = 0
CLOSED_EDIT_SAME_MESSAGE = YES
~~~

Weekly/monthly cadence is deterministically tested before deploy and naturally
verified only when the relevant calendar boundary occurs.

## Deployment closeout

~~~text
DEPLOY_GIT_SHA = deee836937b8229590930b1ca392e1996b4416a0
CUTOVER_AT     = 2026-09-20T09:39:53.991486Z
RUNTIME_SOURCE_PARITY = PASS
SPOT_TIMER_COUNT       = 12
OLD_MAJOR_MOVER_TIMER  = inactive / disabled
REPORT_TIMER           = active / enabled
SOP_TIMER_COUNT        = 0
~~~

Natural reporting evidence:

~~~text
REPORT_DAILY_ACTION=SENT
REPORT_MESSAGE_ID=16046
PACKET_ERROR_COUNT=0
MAJOR_MOVER_INTERNAL_STATUS=PASS
MAJOR_MOVER_PUBLIC_TELEGRAM=NO
SECOND_CYCLE_DUE_COUNT=0
REPORT_IDEMPOTENCY=PASS
~~~

Telegram Lifecycle V3 runtime cycle:

~~~text
TELEGRAM_SIGNAL_LIFECYCLE_V3=YES
PUBLIC_OWNER=FIRST_PUBLICATION
ONE_PUBLIC_EPISODE_ONE_MESSAGE=YES
TP_UPDATE_NEW_MESSAGE=0
DUPLICATE_READY=0
service result=SUCCESS
~~~

No post-cutover canonical decision existed at closeout. Natural READY or
TP/CLOSED same-message evidence is therefore WAIT_NATURAL_EVENT rather than
fabricated.

The first report service attempt failed before Python start with systemd
226/NAMESPACE because the persistent report state directory did not yet exist
while referenced by ReadWritePaths. The directory was created, the service
passed immediately, and the deploy script is hardened to create it before
timer activation.
