# P6 Account Performance V2 — Incremental Daily Ledger Plan

Status: **TRACKING PR / P7 PASS — PRODUCTION V2 ACTIVE**
Created: **2026-10-04**
Base main SHA: `f32b1fe28961729442c7649c3528bb10b34f6e32`
Branch: `feat/p6-account-performance-v2-incremental-daily-ledger`

## 1. Objective

Replace the current routine Account Performance refresh path that repeatedly rebuilds an approximately 29-day Binance history window with a lighter, restart-safe, incremental accounting pipeline.

The target behavior is:

```text
BINANCE NEW EVENTS ONLY
        |
        v
LOCAL SQLITE LEDGER
        |
        +--> inventory/cost-basis state
        +--> current-day summary
        +--> current NAV snapshots
        |
        v
DAILY SUMMARY (WIB)
        |
        +--> WEEKLY = aggregate daily primitives
        +--> MONTHLY = aggregate daily primitives
        |
        v
READ-ONLY ACCOUNT UI
```

Normal refresh must not redownload/replay the prior 29/30 days.

Accuracy must not be traded for lower API usage. Historical accounting state is persisted locally and continued forward.

## 2. Current problem / verified V1 baseline

Current runtime source uses:

- `ops/run_spot_v4_binance_account_performance_v1.sh`
- `screener_v33/spot_v4/binance_account_trade_fill_ledger_v1.py`
- `screener_v33/spot_v4/binance_account_performance_v1.py`

The current wrapper:

1. refreshes A2 current account snapshot;
2. constructs `LOOKBACK_DAYS=29`;
3. refreshes A3.1 cashflow for that aligned window;
4. invokes A3.2 with `--reset-progress` for the aligned window;
5. resumes bounded A3.2 work until complete;
6. regenerates Account Performance V1.

This produces precise results but is inappropriate as a frequent refresh mechanism.

The existing canonical Account Intelligence documentation already requires bounded incremental synchronization, cursor state, idempotent dedupe, bounded API weight, stale-state visibility, and source timestamps. V2 implements that intended model rather than replacing the accounting boundary.

## 3. Current Binance documentation constraints checked on 2026-10-04

Official Binance Developer documentation was rechecked before this plan.

### 3.1 Account trade history

Current Spot Account trade history semantics support cursor-style continuation with `fromId`.

Important constraints:

- `myTrades` is symbol-scoped;
- `fromId` returns trades with trade ID >= the requested ID;
- `fromId` cannot be combined with `startTime/endTime`;
- when time filtering is used, the interval cannot exceed 24 hours;
- result limit is bounded, so cursor persistence is required.

Reference:
https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/ws-api/account

### 3.2 User Data Stream

Account/order events can be consumed from Binance User Data Stream. Relevant event classes include execution/order events and account balance-position updates.

V2 shall use event streaming as the preferred forward ingestion path only after reconnect/gap recovery is proven. A REST incremental fallback remains mandatory.

Reference payload semantics:
https://developers.binance.com/en/docs/catalog/core-trading-margin-trading/api/ws-streams/~schemas

### 3.3 Daily Account Snapshot is not a hot-path refresh API

`GET /sapi/v1/accountSnapshot` currently has IP request weight 2400 and returns bounded historical snapshots.

It must not be used as a frequent refresh mechanism in V2.

Reference:
https://developers.binance.com/en/docs/catalog/core-trading-wallet/api/rest-api/account

## 4. Authority and safety boundary

This work is Account Intelligence only.

```text
DECISION_AUTHORITY = NONE
BS_MUTATION         = NONE
READY_MUTATION      = NONE
PAPER_MUTATION      = NONE
TELEGRAM_MUTATION   = NONE
BE_MUTATION         = NONE
ORDER_CREATE        = FORBIDDEN
ORDER_CANCEL        = FORBIDDEN
TRANSFER_CREATE     = FORBIDDEN
WITHDRAW_CREATE     = FORBIDDEN
LIVE_ORDER_CHANGE   = NONE
```

Credentials stay backend-only. Browser/UI must never receive Binance secrets and must never call Binance directly.

The Web UI may read only local read models / API responses derived from the local ledger.

## 5. V2 canonical storage model

Preferred initial storage: SQLite, local to the Account Intelligence runtime.

Proposed runtime state path:

```text
research/spot_v4_binance_account_performance_v2/
  account_performance_v2.sqlite3
  latest.json
  health.json
  receipts/
```

The database is runtime state, never committed to Git.

SQLite configuration requirements:

- file permissions 0600;
- parent directory restricted to the runtime owner;
- WAL mode where compatible with the deployment filesystem;
- explicit transactions;
- event insert and cursor advance in the same transaction;
- foreign keys enabled where used;
- no secret material stored in the database.

### 5.1 trade_events

Minimum key:

```text
UNIQUE(source, symbol, trade_id)
```

Minimum persisted fields:

```text
symbol
trade_id
order_id
side
price
qty
quote_qty
commission
commission_asset
event_time_ms
event_time_wib
ingested_at
source
dedupe_key
```

### 5.2 cashflow_events

Must preserve deposits, withdrawals, fiat cash-out and any supported internal-transfer classification separately from realized trading PnL.

Minimum dedupe identity must use Binance source transaction identity when available, not timestamps alone.

### 5.3 inventory_state

Persistent accounting continuation state per symbol:

```text
symbol
quantity
carrying_cost_usdt
average_cost_usdt
last_applied_trade_id
last_applied_event_time_ms
updated_at
```

This state is the reason V2 can remain precise without replaying historical BUY fills on every refresh.

### 5.4 daily_summary

One WIB calendar row per day.

Store additive primitives, not only derived ratios:

```text
date_wib

gross_realized_profit_usdt
gross_realized_loss_usdt
trading_fees_usdt
net_realized_trading_result_usdt

positive_decisive_count
negative_decisive_count
realized_sell_fill_count

external_deposit_usdt
external_withdrawal_usdt
fiat_cash_out_usdt

opening_nav_usdt
closing_nav_usdt
available_cash_usdt
held_asset_value_usdt

first_event_ms
last_event_ms
summary_updated_at
is_final
```

### 5.5 nav_snapshots

Current NAV is not summed across days.

Persist bounded local NAV snapshots so current UI freshness and drawdown/equity calculations do not require Binance history downloads.

Minimum:

```text
snapshot_at
account_nav_usdt
available_cash_usdt
held_asset_value_usdt
source
```

Retention may be compacted later only after aggregation parity is proven.

### 5.6 sync_state

At minimum:

```text
stream_session_id
stream_last_event_ms
last_nav_sync_at
last_cashflow_sync_at
last_successful_sync_at
source_health
fallback_reason

per-symbol:
  last_trade_id
  last_trade_event_ms
```

Cursor changes must be crash-safe and idempotent.

## 6. Ingestion model

### 6.1 Preferred path — forward event stream

Consume forward execution/account events.

Benefits:

- catches discretionary/manual symbols even if they round-trip to zero balance within the day;
- avoids broad symbol-history polling;
- updates realized results quickly.

A stream event is not considered durably ingested until the SQLite transaction commits.

### 6.2 Mandatory fallback — incremental REST recovery

For known/tracked symbols, use `myTrades` from the saved `last_trade_id + 1` cursor.

Requirements:

- per-symbol cursor;
- bounded request count;
- overlap/recovery mode after reconnect;
- INSERT OR IGNORE / equivalent idempotent dedupe;
- no routine `--reset-progress`;
- no routine 29-day replay.

### 6.3 Gap detection

Trigger REST recovery when any of these occur:

- stream disconnect/reconnect;
- event time regression;
- cursor inconsistency;
- local balance/accounting reconciliation mismatch;
- explicit operator recovery request.

A gap does not authorize silent acceptance of stale data.

## 7. NAV and cashflow cadence

Target normal cadence after measurement:

```text
trade/account stream : near-real-time
NAV/current balances : every 3–5 minutes
cashflow delta       : every 10–15 minutes
daily aggregation    : local, on event / bounded cadence
weekly/monthly       : local only
integrity check      : nightly
full 29-day replay   : mismatch recovery / manual audit only
```

Intervals are not production-frozen until actual request weight and runtime duration are measured in P0/P6.

Flexible Earn/current asset valuation remains part of A2/current NAV semantics and must not be lost during V2 migration.

## 8. Accounting correctness

V2 preserves the frozen realized-accounting methodology used by the accepted V1 path unless a separately documented migration is required.

For WAC/average-cost behavior:

```text
BUY:
  quantity += net_base_received
  carrying_cost += quote_cost + included fee

SELL:
  average_cost = carrying_cost / quantity
  cost_removed = average_cost * disposed_quantity
  realized_pnl = net_proceeds - cost_removed
  quantity -= disposed_quantity
  carrying_cost -= cost_removed
```

A SELL on a later day must use inventory state carried from earlier BUYs.

### Fee handling

- quote-asset fee: included directly;
- base-asset fee: quantity-adjusted according to current frozen policy;
- third-asset fee: must remain fail-closed unless historical valuation is available and tested; never silently value using an unrelated future/current price.

### Cashflow separation

The following must never be treated as trading profit/loss:

- external deposit;
- external withdrawal;
- fiat cash-out;
- supported internal Binance transfers.

## 9. Daily -> weekly -> monthly aggregation

Daily summary is the canonical reporting bucket.

Weekly and monthly are calculated from daily additive primitives.

Correct examples:

```text
weekly_net_realized_pnl
= SUM(daily.net_realized_trading_result)

weekly_gross_profit
= SUM(daily.gross_realized_profit)

weekly_gross_loss
= SUM(daily.gross_realized_loss)

weekly_positive_count
= SUM(daily.positive_decisive_count)

weekly_negative_count
= SUM(daily.negative_decisive_count)

weekly_win_rate
= positive_count / (positive_count + negative_count)

weekly_profit_factor
= gross_profit / ABS(gross_loss)
```

Win rate and profit factor must never be computed by averaging daily WR/PF.

Monthly uses the same rule.

### Non-additive metrics

These must be recomputed from their proper primitives/state:

- win rate;
- profit factor;
- return percentage;
- opening/closing NAV;
- current available cash;
- held asset value;
- drawdown.

If exact intraday drawdown remains part of the product contract, compute it from local NAV/equity snapshots, not from daily sums.

## 10. WIB period semantics

All operator reporting periods remain WIB.

Required boundaries:

```text
DAY   = 00:00:00–23:59:59.999 WIB
WEEK  = Monday WIB through current/end day
MONTH = first calendar day WIB through current/end day
```

The current day remains provisional until rollover.

At rollover:

1. close/finalize the prior day;
2. persist prior-day summary;
3. start current-day bucket;
4. carry inventory/cost-basis state forward unchanged;
5. do not reset trade cursors.

## 11. Bootstrap / migration

V2 must not start from an empty cost basis.

Initial bootstrap is allowed to perform one controlled historical import/reconciliation using the accepted V1 evidence.

Bootstrap requirements:

- freeze `bootstrap_end_ms`;
- import historical trade/cashflow evidence once;
- seed inventory_state;
- seed daily summaries;
- seed per-symbol cursors;
- record provenance and hashes;
- rerunning bootstrap must be idempotent;
- forward events after the cutoff must not be lost or double-counted.

V1 remains available until V2 parity is accepted.

## 12. Nightly reconciliation

Normal nightly work should be small.

Preferred path:

```text
prior WIB day
+ bounded overlap
+ current account state
+ local ledger/accounting consistency check
```

A full 29-day replay is escalation-only when:

- gap cannot be repaired from cursor overlap;
- balance/accounting state mismatch persists;
- cost-basis state cannot be proven;
- operator requests full audit.

Nightly reconciliation must never mutate BS/READY/BE/execution.

## 13. UI/API behavior

The Account page reads V2 local output only.

Required freshness fields:

```text
data_as_of_wib
last_trade_event_wib
last_nav_sync_wib
data_age_seconds
freshness = FRESH | DEGRADED | STALE
source_health
fallback_active
```

The browser Refresh button refreshes the local API/read model only. It must not receive root privileges, Binance credentials, or permission to trigger write/trade endpoints.

A stale read model must be visibly labeled stale.

## 14. Resource budget

Normal hot path acceptance:

```text
29-day history replay per refresh = FORBIDDEN
Daily Account Snapshot hot path   = FORBIDDEN
weekly Binance history query      = NONE
monthly Binance history query     = NONE

incremental write cost             = O(new events)
weekly aggregation                = O(days in week)
monthly aggregation               = O(days in month)
```

Scheduler/service overlap must be guarded.

## 15. Failure and restart behavior

Required tests:

- process killed after event insert but before cursor update;
- process killed after cursor update attempt;
- duplicate stream delivery;
- duplicate REST page;
- stream reconnect;
- VPS/service restart;
- midnight WIB rollover;
- multiple fills in same order;
- manual/discretionary symbol not previously known;
- BUY prior day / SELL current day;
- partial fill across periods;
- deposit/withdrawal during trading period;
- fiat cash-out;
- third-asset fee blocker;
- stale NAV with fresh fills;
- fresh NAV with temporarily unavailable stream;
- SQLite lock/contention;
- corrupted cursor / invalid schema version.

Recovery must be fail-closed and observable.

## 16. V1 -> V2 parity acceptance

Before UI cutover:

- choose frozen comparison interval(s);
- run V1 and V2 over identical Binance evidence;
- compare every additive primitive;
- compare realized PnL;
- compare daily rows;
- compare weekly/monthly recomputation;
- compare current NAV;
- investigate every non-zero unexplained delta.

Minimum acceptance:

```text
duplicate event count       = 0
unexplained missing fills   = 0
cursor restart safety       = PASS
WIB boundaries              = PASS
daily parity                = PASS
weekly parity               = PASS
monthly parity              = PASS
current NAV parity          = PASS
deposit != trading profit   = PASS
withdrawal != trading loss  = PASS
BS/READY/BE mutation        = NONE
```

Numeric tolerances must be explicitly frozen in tests; no silent rounding-based pass.

## 17. Rollback

Until V2 final acceptance:

- keep V1 source intact;
- keep V1 artifact generation callable manually;
- V2 UI cutover must be reversible;
- rollback must not delete the V2 database;
- a rollback receipt must state exact source SHA and reason.

## 18. Eight-step execution plan — maximum 20 minutes per step

No step may silently spill into the next step.

If 20 minutes expires before acceptance:

```text
STOP
record completed work
record incomplete work
record blockers
do not mark PASS
resume same step in the next session
```

### P0 — Audit + design freeze

Scope:

- verify latest main and active VPS baseline;
- recheck official Binance docs;
- benchmark current V1 refresh duration/request behavior;
- freeze storage schema, API budgets, freshness targets, parity windows;
- freeze exact files/services to be touched.

PASS requires:

- baseline receipt;
- no runtime mutation;
- design/acceptance contract frozen;
- request-weight assumptions documented from current official docs.

### P1 — SQLite ledger + migration/bootstrap foundation

Scope:

- schema/migrations;
- permissions;
- transaction/dedupe primitives;
- bootstrap importer from accepted evidence;
- schema-version handling.

PASS requires:

- fresh-create PASS;
- idempotent migration PASS;
- duplicate insert PASS;
- crash/restart transaction test PASS;
- no secret leakage.

### P2 — Incremental REST trade/cashflow ingestion

Scope:

- per-symbol trade cursor;
- new-fill-only REST ingestion;
- bounded cashflow delta ingestion;
- dedupe;
- request budgeting;
- no routine reset/replay.

PASS requires:

- second no-change run downloads/processes no historical backlog;
- new fill appended exactly once;
- restart resumes from cursor;
- duplicate page produces zero duplicate economics.

### P3 — User Data Stream + gap recovery

Scope:

- authenticated read-only stream;
- execution/account event normalization;
- reconnect handling;
- gap detector;
- REST fallback.

PASS requires:

- live event persists once;
- reconnect PASS;
- REST recovery PASS;
- unknown/manual forward symbol captured;
- no trade/write permission introduced.

### P4 — Persistent accounting state

Scope:

- WAC inventory state;
- fee handling;
- realized PnL update per new event;
- cashflow separation;
- accounting-state reconciliation.

PASS requires:

- prior-day BUY/current-day SELL fixture PASS;
- partial fills PASS;
- base/quote fee fixtures PASS;
- third-asset fee fail-closed behavior PASS unless explicitly implemented;
- V1 frozen-fixture accounting parity PASS.

### P5 — Daily WIB summary

Scope:

- provisional current day;
- rollover/finalization;
- daily primitives;
- daily detail/report artifact.

PASS requires:

- WIB boundary tests PASS;
- no cursor reset at midnight;
- inventory carry-forward PASS;
- deposit/withdraw separation PASS;
- frozen daily parity PASS.

### P6 — Weekly/monthly aggregation + NAV freshness + Web read model

Scope:

- weekly/monthly local aggregation;
- WR/PF recomputation from primitives;
- NAV polling cadence after benchmark;
- freshness indicator;
- systemd/scheduler integration;
- UI read-model cutover in shadow or gated mode.

PASS requires:

- no Binance history query for weekly/monthly;
- current NAV age target met under healthy source;
- stale indicator verified;
- weekly/monthly parity PASS;
- scheduler overlap guard PASS.

### P7 — Reconciliation + production cutover

Scope:

- nightly bounded reconciliation;
- escalation-only full replay;
- exact SHA deployment;
- runtime/source parity;
- rollback verification;
- final V1/V2 parity and production acceptance.

PASS requires:

- natural-cycle validation;
- service health PASS;
- source/runtime parity PASS;
- no unexplained accounting delta;
- production receipt;
- final documentation complete.

## 19. Mandatory per-step Git update protocol

**Every step must be updated immediately after that step passes.**

A step is not considered PASS until all of the following are done:

1. required tests/acceptance for that step pass;
2. this document is updated from `PENDING` to `PASS`;
3. the update records UTC + WIB completion time;
4. exact commit SHA is recorded;
5. changed source files are listed;
6. test commands/results are summarized;
7. runtime/deployment receipt path is recorded when runtime was touched;
8. safety boundary is restated;
9. CHANGELOG is updated when behavior/runtime changes;
10. a PR progress comment records the same step result.

Do not wait until P7 to document P1–P6.

Preferred commit discipline:

```text
P0 PASS -> dedicated commit/documentation update
P1 PASS -> dedicated commit/documentation update
P2 PASS -> dedicated commit/documentation update
...
P7 PASS -> final acceptance commit
```

If a step fails or reaches the 20-minute stop:

- do not mark PASS;
- post concise PR status with DONE / NOT DONE / BLOCKER;
- next session resumes the same step.

## 20. Progress ledger

| Step | Status | Completion | Commit SHA | Receipt / Evidence | Notes |
|---|---|---|---|---|---|
| P0 | PASS | 2026-10-04 | `876b692aa7b1...` | Git checkpoint | Audit + design freeze |
| P1 | PASS | 2026-10-04 | `767e5d067529...` | 10/10 + 47/47 | SQLite ledger/bootstrap |
| P2 | PASS | 2026-10-04 | `91a14b2e5fa9...` | 18/18 + 47/47 | Incremental REST ingestion |
| P3 | PASS | 2026-10-04 | `f7c2c845e7da...` | 25/25 + 47/47 | User Data Stream + recovery |
| P4 | PASS | 2026-10-04 | `fc2c770f73bd...` | 33/33 + 47/47 | Persistent accounting state |
| P5 | PASS | 2026-10-04 | `54c4f2fb7fdb...` | 38/38 + 47/47 + real parity | Daily WIB summary |
| P6 | PASS | 2026-10-05 | `e31d03bad344...` | 100/100 + 8/8 P6 integration + NAV/fiat parity | Weekly/monthly + NAV/UI/scheduler shadow-gated acceptance |
| P7 | PASS | 2026-10-05 | `bd30faee84ba...` | root cutover + natural cycle + rollback + recutover PASS | Production V2 active; rollback verified |

## 21. Definition of final success

```text
NORMAL_REFRESH_29D_REPLAY = NO
NEW_EVENT_INCREMENTAL     = YES
DAILY_WIB_REPORT          = PRECISE
WEEKLY_FROM_DAILY         = YES
MONTHLY_FROM_DAILY        = YES
WEEKLY_MONTHLY_BINANCE_HISTORY_CALL = NONE
CURRENT_NAV_FRESHNESS     = EXPLICIT
RESTART_SAFE              = YES
DEDUPE_IDEMPOTENT         = YES
NIGHTLY_RECONCILIATION    = YES
FULL_REPLAY               = ESCALATION_ONLY

BS_DECISION_EFFECT        = NONE
READY_MUTATION            = NONE
BE_MUTATION               = NONE
LIVE_ORDER_CHANGE         = NONE
```

The goal is not merely a faster UI. The final system must be lighter **because it stores and advances canonical accounting state correctly**, while remaining auditable against Binance source evidence.


---

## P0 execution receipt — Audit + design freeze — 2026-10-04

Status at this checkpoint:

```text
P0_STATUS=PASS
P0_IMPLEMENTATION_SHA=876b692aa7b1abb4f22467c2816b03d1bdc2dc66
UTC=2026-10-03T23:50:26Z
WIB=2026-10-04T06:50:26+07:00
LATEST_MAIN_AT_FREEZE=5cad07966fe1000de3c9b3b3e95ff7a9664e30ac
PREVIOUS_PR_HEAD=e447ea4e0ab3cb60b40dfc3669d3f1c8186b41f1
RUNTIME_MUTATION=NO
SCHEDULER_MUTATION=NO
ACCOUNTING_MUTATION=NO
BS_MUTATION=NO
READY_MUTATION=NO
PAPER_MUTATION=NO
TELEGRAM_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_CHANGE=NO
```

### P0.1 Latest-main / PR reconciliation

The branch was re-audited immediately before this checkpoint. Main had advanced beyond the planning snapshot. P0 therefore realigns the tracking branch onto the then-current `main` above before any implementation work.

The pre-P0 branch was documentation-only. Upstream changes affecting Weekly Macro / Live alert work were reviewed. No Account Performance V2 runtime implementation had been introduced upstream.

### P0.2 Active V1 runtime baseline

Verified active runtime root:

```text
/home/coin_screener_v4_0_0_rc1_1
```

Verified V1 runtime source locations:

```text
app/ops/run_spot_v4_binance_account_performance_v1.sh
app/screener_v33/spot_v4/binance_account_performance_v1.py
app/screener_v33/spot_v4/binance_account_trade_fill_ledger_v1.py
```

The active V1 wrapper still performs:

```text
A2 current snapshot
-> derive aligned 29-day window
-> A3.1 aligned cashflow
-> A3.2 --reset-progress
-> resume A3.2 until complete, max 5 runs
-> Account Performance V1
```

Runtime constants verified in A3.2:

```text
TRADE_LIMIT=1000
MAX_DISCOVERED_SYMBOLS=200
MAX_SYMBOLS_PER_RUN=40
MAX_TRADE_REQUESTS=80
DAILY_SNAPSHOT_PATH=/sapi/v1/accountSnapshot
MY_TRADES_PATH=/api/v3/myTrades
```

Latest accepted artifact evidence used for P0 benchmarking:

```text
V1 report_end UTC             = 2026-10-03T23:11:53.108Z
A2 latest mtime               = 2026-10-03T23:11:56Z
A3.1 latest mtime             = 2026-10-03T23:12:04Z
A3.2 latest mtime             = 2026-10-03T23:13:09Z
Account Performance latest    = 2026-10-03T23:13:26Z
observed artifact span        ~= 93 seconds
A3.2 final candidate symbols  = 103
A3.2 final-resume requests    = 23
Account Performance requests  = 22 trade + 9 cashflow
```

The 93-second value is an observed artifact timestamp span, not a new instrumented root benchmark. No private API run was triggered for P0.

Because A3.2 processes at most 40 symbols per invocation, 103 candidates require at least three A3.2 invocations after a reset. The current V1 path also uses Daily Account Snapshot during A3.2 discovery, which is one reason the V2 hot path must remove that dependency.

### P0.3 Official Binance contract recheck

Official Binance Developer documentation was rechecked on 2026-10-04.

Frozen assumptions:

```text
GET /api/v3/myTrades
- symbol scoped
- fromId supported
- fromId returns trade_id >= cursor
- limit max 1000
- startTime/endTime interval <= 24h
- IP weight without orderId = 20
- IP weight with orderId = 5

GET /sapi/v1/accountSnapshot
- IP weight = 2400
- query period < 30 days / last one month
- HOT PATH REQUEST COUNT = 0

Spot User Data Stream
- subscribe via WebSocket API using API Key
- account events pushed real-time
- balance/account changes include outboundAccountPosition / balanceUpdate
- order execution updates use executionReport
```

Canonical references remain the official Binance Developer URLs already recorded in this plan.

### P0.4 Frozen V2 hot-path budget

The following is now the P0 implementation budget:

```text
Daily Account Snapshot hot path       = FORBIDDEN / 0 requests

normal REST myTrades recovery cycle:
  max requests                         = 10
  max myTrades weight                  = 200
  cursor                               = per-symbol fromId
  continuation                         = next cycle; no unbounded loop

explicit gap-recovery cycle:
  max requests                         = 20
  max myTrades weight                  = 400
  continuation                         = persisted backlog + backoff

bootstrap / manual full audit:
  separate bounded mode
  not counted as normal hot path
```

These are Account-Performance-attributable ceilings. P6 may reduce cadence after measurement but must not silently increase these budgets without a documented contract change.

### P0.5 Frozen freshness contract

```text
TRADE / ACCOUNT EVENT
FRESH     <= 120 seconds
DEGRADED  >120s and <=300s
STALE     >300s

CURRENT NAV
FRESH     <= 5 minutes
DEGRADED  >5m and <=15m
STALE     >15m

CASHFLOW
FRESH     <= 15 minutes
DEGRADED  >15m and <=30m
STALE     >30m
```

A stale component must remain visible as stale; no component may silently substitute old data as current.

### P0.6 Frozen bootstrap/parity baseline

The first V2 bootstrap/parity run must use the accepted aligned V1 evidence ending at:

```text
baseline_report_end_ms = 1791069113108
baseline_29d_start_ms  = 1788563513108
daily parity           = current/prior WIB daily rows in the frozen interval
weekly parity          = 2026-09-28..2026-10-04 WIB
monthly parity         = 2026-10 month-to-date through baseline_report_end_ms
NAV parity             = same A2 measurement timestamp family
```

No account nominal values are stored in Git as part of this receipt.

### P0.7 Frozen implementation touch boundary

P1-P7 may add/update only Account Intelligence implementation, tests, ops, read-model/UI adapter, deployment receipts and their canonical documentation unless a later step explicitly documents a justified expansion.

Planned implementation families:

```text
screener_v33/spot_v4/binance_account_*_v2.py
scripts/spot_v4_binance_account_*_v2.py
ops/run_spot_v4_binance_account_*_v2.sh
tests/test_spot_v4_binance_account_*_v2.py
spot_v4_web/* account read-model adapter only
docs/P6_ACCOUNT_PERFORMANCE_V2_INCREMENTAL_DAILY_LEDGER_PLAN.md
docs/BINANCE_READ_ONLY_ACCOUNT_INTELLIGENCE_V1.md
CHANGELOG.md
```

Runtime state remains outside Git:

```text
research/spot_v4_binance_account_performance_v2/
  account_performance_v2.sqlite3
  latest.json
  health.json
  receipts/
```

Service/scheduler rule:

```text
P0-P5: no new service/timer required
P6: scheduler/read-model cadence may be introduced after measured acceptance
P7: production cutover only after V1/V2 parity gate
existing fresh-rotation-web.service is presentation-only and must not gain Binance credentials
```

### P0.8 P0 acceptance

```text
LATEST_MAIN_REAUDIT=PASS
V1_RUNTIME_BASELINE=PASS
OFFICIAL_BINANCE_DOC_RECHECK=PASS
STORAGE_SCHEMA_FREEZE=PASS
API_BUDGET_FREEZE=PASS
FRESHNESS_TARGET_FREEZE=PASS
PARITY_WINDOW_FREEZE=PASS
TOUCH_BOUNDARY_FREEZE=PASS
RUNTIME_MUTATION=NO
P0_FINAL=PASS
```

P0 Git closeout records implementation SHA `876b692aa7b1abb4f22467c2816b03d1bdc2dc66`. P1 remains PENDING and must start in a new max-20-minute session.


---

## P1 implementation checkpoint — SQLite ledger + bootstrap foundation — 2026-10-04

Status:

```text
P0=PASS
P1=PASS
P1_IMPLEMENTATION_SHA=767e5d067529110ec96087239f815cc85dc9005b
LATEST_MAIN_AT_IMPLEMENTATION=b0b930668827514bb63f437d55ef0f5ad88aca51
RUNTIME_DEPLOY=NO
RUNTIME_STATE_MUTATION=NO
SCHEDULER_CHANGE=NO
SERVICE_CHANGE=NO
ACCOUNTING_AUTHORITY_CHANGE=NO
BS_READY_BE_CHANGE=NO
```

Implemented source:

```text
screener_v33/spot_v4/binance_account_performance_v2_store.py
scripts/spot_v4_binance_account_performance_v2_bootstrap.py
tests/test_spot_v4_binance_account_performance_v2_store.py
```

P1 storage contract now provides:

- SQLite schema versioning through `PRAGMA user_version` plus `schema_migrations`;
- WAL, foreign-key enforcement, FULL synchronous mode and bounded busy timeout;
- private parent directory / database permission contract;
- `trade_events`, `cashflow_events`, `inventory_state`, `nav_snapshots`, `sync_state`, `daily_summary`, `bootstrap_runs`;
- exact duplicate acceptance and conflicting duplicate fail-closed behavior;
- atomic trade-event + `fromId` cursor persistence in one transaction;
- monotonic per-symbol trade cursors;
- bootstrap from accepted A3.2/A3.1/V1 Performance evidence without contacting Binance;
- bootstrap source hashing and same-cutoff conflict detection;
- optional accepted V1 inventory/daily seed import;
- forward cursor non-regression when bootstrap evidence is older than already persisted forward state;
- recursive secret-like-field rejection before raw evidence is written.

P1 deliberately does **not** implement:

```text
new Binance REST ingestion     = P2
User Data Stream ingestion     = P3
new WAC/PnL computation        = P4
new daily rollover aggregation = P5
scheduler/UI cutover           = P6
production cutover             = P7
```

Official Binance contracts were rechecked immediately before implementation. Current `/api/v3/myTrades` remains symbol-scoped, `fromId` returns trades >= the supplied trade ID, limit is 1000, and request weight is 20 without `orderId`. Daily Account Snapshot remains weight 2400 and stays forbidden from the V2 hot path.

Acceptance is not marked PASS until the exact implementation commit is tested on an isolated VPS worktree/state path and the Git closeout records those results.


### P1 acceptance closeout

```text
P1_FINAL=PASS
P1_IMPLEMENTATION_SHA=767e5d067529110ec96087239f815cc85dc9005b
UTC=2026-10-04T00:09:18Z
WIB=2026-10-04T07:09:19+07:00

PY_COMPILE=PASS
P1_FOCUSED_TESTS=10/10_PASS
ACCOUNT_V1_REGRESSION=47/47_PASS

ISOLATED_REAL_EVIDENCE_BOOTSTRAP_1=PASS_BOOTSTRAP_APPLIED
ISOLATED_REAL_EVIDENCE_BOOTSTRAP_2=ALREADY_APPLIED
TRADE_EVENTS=522
CASHFLOW_EVENTS=1
INVENTORY_SEEDS=22
DAILY_SEEDS=7
BOOTSTRAP_RUNS=1
TRADE_DUPLICATE_GROUPS=0
CASHFLOW_DUPLICATE_GROUPS=0

SQLITE_SCHEMA_VERSION=2.0.0
SQLITE_USER_VERSION=1
JOURNAL_MODE=WAL
FOREIGN_KEYS=ON
DB_MODE=0600
PARENT_MODE=0700
SECRET_SCAN=PASS

CANONICAL_RUNTIME_V2_STATE_CREATED=NO
RUNTIME_DEPLOY=NO
SCHEDULER_CHANGE=NO
SERVICE_CHANGE=NO
ACCOUNTING_AUTHORITY_CHANGE=NO
BS_READY_PAPER_TELEGRAM_BE_LIVE_ORDER_CHANGE=NO
```

VPS validation used exact detached worktree SHA `767e5d067529110ec96087239f815cc85dc9005b`.
The bootstrap DB lived only at:

```text
/mnt/spot/ext/tmp/p6-p1-767e5d06/account_performance_v2.sqlite3
```

It consumed the current accepted V1 local artifacts read-only and did not contact Binance or use credentials.

The canonical runtime path
`research/spot_v4_binance_account_performance_v2/`
was confirmed absent after acceptance, so P1 did not accidentally activate V2.

P2 remains PENDING and must start in a separate max-20-minute session.


### P2 acceptance closeout

\`\`\`text
P2_FINAL=PASS
P2_IMPLEMENTATION_SHA=91a14b2e5fa9e7e12cc50516f40f96b89d28f4ff
UTC=2026-10-04T00:27:27Z
WIB=2026-10-04T07:27:27+07:00

PY_COMPILE=PASS
P1_P2_FOCUSED_TESTS=18/18_PASS
ACCOUNT_V1_REGRESSION=47/47_PASS

REAL_V1_BOOTSTRAP_CURSOR_COUNT=50
P2_REAL_SEED_NO_CHANGE_REQUESTS_USED=10
P2_REAL_SEED_NO_CHANGE_ROWS_RECEIVED=0
P2_REAL_SEED_NO_CHANGE_ROWS_INSERTED=0
HISTORICAL_REPLAY=NO
DAILY_ACCOUNT_SNAPSHOT_USED=NO

NORMAL_MYTRADES_REQUEST_CAP=10
GAP_RECOVERY_MYTRADES_REQUEST_CAP=20
UNSEEDED_SYMBOL_NORMAL_MODE=FAIL_CLOSED
DUPLICATE_REST_PAGE=ZERO_DUPLICATE_ECONOMICS
RESTART_FROM_COMMITTED_CURSOR=PASS
CASHFLOW_OVERLAP_DEDUPE=PASS
CASHFLOW_FAILURE_CHECKPOINT_ADVANCE=NO

CANONICAL_RUNTIME_V2_STATE_CREATED=NO
RUNTIME_DEPLOY=NO
SCHEDULER_CHANGE=NO
SERVICE_CHANGE=NO
ACCOUNTING_AUTHORITY_CHANGE=NO
BS_READY_PAPER_TELEGRAM_BE_LIVE_ORDER_CHANGE=NO
\`\`\`

Validation used exact detached worktree SHA
\`91a14b2e5fa9e7e12cc50516f40f96b89d28f4ff\`.

The real-seed smoke bootstrapped accepted V1 evidence into an isolated database
under \`/mnt/spot/ext/tmp/p6-p2-91a14b2e/\`, then executed a no-change P2 trade
cycle with a fake read-only transport. It verified that 50 real seeded cursors
exist, only 10 symbols were selected by the normal budget, and zero historical
rows were processed.

P3 remains PENDING and must start in a separate max-20-minute session.


---

## P3 implementation checkpoint — User Data Stream + gap recovery — 2026-10-04

Status:

\`\`\`text
P0=PASS
P1=PASS
P2=PASS
P3=PASS
P3_IMPLEMENTATION_SHA=f7c2c845e7dae62e4dbe88c0a398ec6899b157d9
LATEST_MAIN_AT_IMPLEMENTATION=f32b1fe28961729442c7649c3528bb10b34f6e32
RUNTIME_DEPLOY=NO
SCHEDULER_CHANGE=NO
SERVICE_CHANGE=NO
ACCOUNTING_AUTHORITY_CHANGE=NO
BS_READY_BE_CHANGE=NO
\`\`\`

Implemented source:

\`\`\`text
screener_v33/spot_v4/binance_account_performance_v2_user_stream.py
scripts/spot_v4_binance_account_performance_v2_user_stream.py
tests/test_spot_v4_binance_account_performance_v2_user_stream.py
requirements.txt
\`\`\`

P3 storage migration:

\`\`\`text
SQLite schema_version 2.0.0 -> 2.1.0
SQLite user_version   1 -> 2
new table             stream_events
\`\`\`

P3 behavior:

- Spot User Data Stream uses Binance WebSocket API endpoint
  \`wss://ws-api.binance.com:443/ws-api/v3\`;
- HMAC Account Intelligence credentials subscribe with
  \`userDataStream.subscribe.signature\`;
- \`session.logon\` is not used because current Binance documentation limits
  WebSocket session authentication to Ed25519 keys;
- \`executionReport\` with execution type \`TRADE\` is normalized into the same
  economic trade identity used by REST \`myTrades\`, so stream/REST dedupe share
  the P1 trade ledger key;
- unknown/manual forward symbols are captured on first observed stream fill and
  receive a forward cursor;
- \`outboundAccountPosition\`, \`balanceUpdate\`, execution reports and future
  account events are stored as deduped stream evidence;
- \`eventStreamTerminated\`, \`serverShutdown\`, transport exceptions and session
  starts mark REST recovery required;
- recovery snapshots the currently seeded symbol set, processes it in bounded
  P2 \`GAP_RECOVERY\` batches, then performs cashflow recovery;
- recovery state is persisted, so VPS/process restart resumes outstanding gap
  recovery rather than silently declaring the stream healthy;
- WebSocket API transport is isolated behind \`websocket-client\`; no credentials,
  signatures, or secret values are written to SQLite/log receipts.

Current Binance documentation rechecked for P3:

- account events are real-time;
- JSON events use an \`event\` envelope and optional \`subscriptionId\`;
- account balance changes use \`outboundAccountPosition\`;
- deposit/withdraw/transfer changes use \`balanceUpdate\`;
- order updates use \`executionReport\`;
- a WebSocket API connection is valid for 24 hours and server shutdown requires
  reconnect;
- WebSocket API connections consume request weight, so reconnect loops are
  bounded/backed off.

P3 does not make stream data an accounting authority. P4 still owns WAC/PnL,
P5 owns daily summary/rollover, and P6/P7 own scheduler/UI/production cutover.


### P3 acceptance closeout

\`\`\`text
P3_FINAL=PASS
P3_IMPLEMENTATION_SHA=f7c2c845e7dae62e4dbe88c0a398ec6899b157d9
UTC=2026-10-04T00:38:50Z
WIB=2026-10-04T07:38:50+07:00

PY_COMPILE=PASS
P1_P2_P3_FOCUSED_TESTS=25/25_PASS
ACCOUNT_V1_REGRESSION=47/47_PASS

SQLITE_SCHEMA_VERSION=2.1.0
SQLITE_USER_VERSION=2
LEGACY_SCHEMA_1_TO_2_MIGRATION=PASS
STREAM_EVENT_DEDUPE=PASS
EXECUTION_REPORT_FILL_PERSIST=PASS
UNKNOWN_FORWARD_SYMBOL_CAPTURE=PASS
EVENT_STREAM_TERMINATION_RECOVERY_MARK=PASS

REAL_V1_CURSOR_COUNT=50
REAL_SEED_GAP_RECOVERY_STEPS=20+20+10
REAL_SEED_GAP_RECOVERY_FINAL=PASS
RECOVERY_REQUIRED_AFTER_FINAL=0

WEBSOCKET_RUNTIME_PACKAGE_INSTALL=NO
CANONICAL_RUNTIME_V2_STATE_CREATED=NO
RUNTIME_DEPLOY=NO
SCHEDULER_CHANGE=NO
SERVICE_CHANGE=NO
ACCOUNTING_AUTHORITY_CHANGE=NO
BS_READY_PAPER_TELEGRAM_BE_LIVE_ORDER_CHANGE=NO
\`\`\`

Exact detached worktree SHA \`f7c2c845e7dae62e4dbe88c0a398ec6899b157d9\`
was validated on VPS.

The real-seed recovery smoke bootstrapped accepted V1 evidence into an isolated
database under \`/mnt/spot/ext/tmp/p6-p3-f7c2c845/\`. It recovered all 50 seeded
trade cursors in three bounded batches (20 + 20 + 10) and cleared persisted
\`recovery_required\` only after completion.

The runtime virtualenv was intentionally not mutated; \`websocket-client\` is
declared in source requirements for later controlled deployment. P4 remains
PENDING and must start in a separate max-20-minute session.


---

## P4 implementation + acceptance closeout — Persistent accounting state — 2026-10-04

\`\`\`text
P0=PASS
P1=PASS
P2=PASS
P3=PASS
P4=PASS
P4_INITIAL_SOURCE_SHA=4b3470336d2b680920972fd43aa774687b0ce10a
P4_ACCEPTED_SHA=fc2c770f73bd7037dc960439a8e1880d317ed8d7
UTC=2026-10-04T00:53:00Z
WIB=2026-10-04T07:53:00+07:00

SQLITE_SCHEMA_VERSION=2.2.0
SQLITE_USER_VERSION=3
P1_P2_P3_P4_FOCUSED_TESTS=33/33_PASS
ACCOUNT_V1_REGRESSION=47/47_PASS
V1_FROZEN_WAC_PARITY_FIXTURES=PASS

REAL_A3_2_FEE_BASE_COUNT=234
REAL_A3_2_FEE_QUOTE_COUNT=286
REAL_A3_2_FEE_ZERO_COUNT=2
REAL_A3_2_FEE_THIRD_ASSET_COUNT=0

REAL_BOOTSTRAP_ACCOUNTING_CURSOR_COUNT=50
REAL_BOOTSTRAP_INVENTORY_SEED_COUNT=22
FIRST_P4_NO_CHANGE_HISTORICAL_APPLIED_COUNT=0
FIRST_P4_NO_CHANGE_REALIZED_EVENTS_CREATED=0
FIRST_P4_NO_CHANGE_BLOCKED_SYMBOLS=0

THIRD_ASSET_FEE_POLICY=FAIL_CLOSED_REQUIRES_HISTORICAL_VALUATION
CASHFLOW_TREATMENT=SEPARATE_FROM_TRADING_PNL
RUNTIME_DEPLOY=NO
SCHEDULER_CHANGE=NO
SERVICE_CHANGE=NO
ACCOUNTING_AUTHORITY_RUNTIME_ACTIVATED=NO
BS_READY_PAPER_TELEGRAM_BE_LIVE_ORDER_CHANGE=NO
\`\`\`

P4 adds:

- persistent weighted-average-cost inventory state across calendar days;
- realized SELL PnL per new fill;
- base-asset fee and quote-asset fee semantics kept in parity with V1;
- third-asset commission blocker until a historical valuation contract is explicitly implemented;
- \`realized_pnl_events\` and \`accounting_blocks\`;
- schema migration 2.1.0/user_version 2 -> 2.2.0/user_version 3;
- bootstrap \`accounting_cursor\` for every seeded trade symbol, preventing historical replay even when V1 did not provide an inventory seed for that symbol;
- cashflow records remain economically separate from trading PnL.

The accepted V1 ledger used for audit contains 522 fills: 234 base-fee, 286 quote-fee, 2 zero-fee, and no third-asset-fee fills. This supports exact base/quote parity while preserving third-asset fail-closed semantics.

During P4 acceptance, \`main\` advanced with Weekly Macro M6 work. It did not change Account Performance V2 source files. P5 must still begin with a fresh latest-main reconciliation before any new work.


---

## P5 implementation + acceptance closeout — Daily WIB summary — 2026-10-04

\`\`\`text
P0=PASS
P1=PASS
P2=PASS
P3=PASS
P4=PASS
P5=PASS

P5_REALIGN_SHA=95e7ecc9d24aaf9c1350677005ad809a60ba32b9
P5_INITIAL_SOURCE_SHA=e06a2a88d0f2f33f6f6d5bb257052de7cfce7e3f
P5_ACCEPTED_SHA=54c4f2fb7fdb784c076406e5d2388eb0b2a5243f

UTC=2026-10-04T02:39:58Z
WIB=2026-10-04T09:39:58+07:00

PY_COMPILE=PASS
P1_P2_P3_P4_P5_FOCUSED_TESTS=38/38_PASS
ACCOUNT_V1_REGRESSION=47/47_PASS

REAL_FROZEN_DAILY_ROWS_EXPECTED=7
REAL_FROZEN_DAILY_ROWS_GOT=7
REAL_FROZEN_DAILY_PARITY_MISMATCHES=0
REAL_FROZEN_EXTRA_DAILY_ROWS=0

CURRENT_DAY_2026_10_04=PROVISIONAL
PRIOR_DAY_2026_10_03=FINAL
ROLLOVER_2026_10_04=FINAL
ROLLOVER_2026_10_05=PROVISIONAL
ROLLOVER_NEW_DAY_NET=0

TRADE_CURSOR_UNCHANGED=YES
ACCOUNTING_CURSOR_UNCHANGED=YES
INVENTORY_UNCHANGED=YES
CANONICAL_RUNTIME_V2_STATE_CREATED=NO
RUNTIME_DEPLOY=NO
SCHEDULER_CHANGE=NO
SERVICE_CHANGE=NO
BS_READY_PAPER_TELEGRAM_BE_LIVE_ORDER_CHANGE=NO
\`\`\`

P5 adds:

- one additive summary row per trusted WIB calendar day;
- current day remains provisional;
- previous days finalize after WIB midnight;
- rollover never resets trade cursor, accounting cursor, or WAC inventory;
- realized trading primitives are sourced locally from persisted P4 accounting;
- daily fee primitive is derived locally from trade fee evidence;
- effective external USDT deposits/withdrawals remain separate from trading PnL;
- internal transfers are excluded from external capital flow;
- withdrawal wallet outflow includes withdrawal amount plus same-asset fee;
- current-day bootstrap baseline is idempotent and accepts only post-bootstrap deltas;
- pre-baseline 29-day trade history does not create misleading zero-PnL daily rows.

A first real-data acceptance revealed that raw 29-day trade timestamps could create
extra historical zero-PnL rows outside the frozen V1 daily report window. P5 was
corrected before acceptance so only trusted bootstrap daily dates plus genuinely
new post-bootstrap dates are materialized.

Frozen real V1 parity at report end \`1791069113108\`:

\`\`\`text
daily rows = 7
core primitive mismatches = 0
extra rows = 0
\`\`\`

The branch was realigned to then-latest main
\`59cb6fe3aa275fc2c205335f7a97dc0640c03c05\` before P5 coding. Main advanced
again after acceptance; P6 must therefore begin with another latest-main audit.


---

## P6 session checkpoint — IMPLEMENTED / ACCEPTANCE BLOCKED — 2026-10-04

\`\`\`text
P6_STATUS=IMPLEMENTED_ACCEPTANCE_BLOCKED
P6_REALIGN_SHA=e8cdfa6fb2e5b31a46c737cf0c6bc3a31ee2ef9f
P6_ACCEPTED_SOURCE_HEAD=4fddc11f61d0643813cc04d02a9839a1e5ef9680
UTC=2026-10-04T16:27:37Z
WIB=2026-10-04T23:27:37+07:00

P1_TO_P6_AND_ACCOUNT_REGRESSION=95/95_PASS
SYSTEMD_ANALYZE_VERIFY=PASS
WEB_GATE_DEFAULT=V1
V2_GATE=SHADOW_ONLY
RUNTIME_DEPLOY=NO
SERVICE_INSTALL=NO
TIMER_ENABLE=NO
BS_READY_PAPER_TELEGRAM_BE_LIVE_ORDER_CHANGE=NO
\`\`\`

Implemented in this session:

- weekly/monthly aggregation strictly from local \`daily_summary\` primitives;
- WR/PF recomputation locally;
- explicit NAV freshness: FRESH <=5m, DEGRADED <=15m, STALE >15m;
- A2 NAV adapter with canonical held-assets derivation when A2 does not persist the field directly;
- V2 Web read-model behind \`BS_ACCOUNT_PERFORMANCE_V2_ENABLED\`; default remains V1;
- UI exposes freshness/NAV age;
- shadow systemd service/timer source with \`flock -n\` overlap guard and 3-minute cadence;
- no Binance history query in weekly/monthly read model.

Acceptance evidence:

\`\`\`text
NAV frozen aligned parity = exact for NAV / cash / held
NAV freshness at aligned evidence = FRESH, age 0s
weekly/monthly history_query_used = FALSE
full focused + regression = 95/95 PASS
\`\`\`

Blockers preventing P6 PASS:

1. **Fiat cash-out provenance gap.** Frozen V1 has weekly cash-out
   \`57.29150544 USDT\` and month-to-date \`20.29150544 USDT\`, but accepted
   V2 cashflow ledger contains no raw fiat-payment events/timestamps. Only the
   aggregate exists in V1 \`latest.json\`. V2 therefore correctly reports 0
   rather than inventing daily allocation. Raw source evidence must be ingested
   before weekly/monthly cashflow parity can pass.

2. **Live NAV benchmark/runtime shadow activation needs privileged Account
   Intelligence credentials.** SentinelX sudo policy rejected the benchmark;
   no credential bypass or runtime mutation was attempted.

Trading aggregation residual deltas against frozen V1 are only historical
daily-baseline arithmetic effects around 1e-26 USDT because V1 period totals
were calculated directly from fills while V2 historical bootstrap starts from
already-aggregated daily rows. An explicit numeric tolerance must be frozen;
P6 is not marked PASS until that contract is documented and tested.

P7 was not started.


### P6 resume checkpoint — NAV benchmark valid / numeric tolerance frozen

Operator benchmark:

\`\`\`text
NAV_BENCH_MS=2462.990
STATUS=PASS_A2_CURRENT_SPOT_AND_FLEXIBLE_EARN_NAV
EVALUATED_AT=2026-10-04T16:34:12.845825Z
VALUATION_COMPLETE=True
HISTORY_INGESTION_ENABLED=False
\`\`\`

Conclusion:

- live A2 refresh completed in ~2.463 seconds;
- the 3-minute shadow cadence has ample headroom relative to the frozen 5-minute
  NAV FRESH target;
- no historical ingestion occurred;
- the prior NAV benchmark blocker is CLOSED.

Frozen numeric parity tolerance for historical period acceptance:

\`\`\`text
PERIOD_PARITY_ABS_TOLERANCE_USDT = 1E-24 USDT
\`\`\`

Observed frozen V1/V2 deltas before freezing the contract:

\`\`\`text
weekly GP   = 0E-25
weekly GL   = 0E-25
weekly NET  = 1.1E-26
monthly GP  = 0E-26
monthly GL  = 2E-26
monthly NET = 2E-26
\`\`\`

The tolerance is acceptance-only. Stored/report values remain unrounded.

Remaining P6 blocker: raw fiat-payment event provenance. V1 uses
\`GET /sapi/v1/fiat/payments\` with \`transactionType=1\` and aggregates
successful rows by \`obtainAmount\` USDT. The V2 accepted cashflow ledger does
not yet persist those raw events/timestamps.


### P6 fiat provenance source checkpoint — 2026-10-04

Operator provenance fetch succeeded:

\`\`\`text
RAW_ROWS=2
SUCCESS_ROWS=2
WEEKLY_USDT=57.29150544
MONTHLY_USDT=20.29150544
BY_WIB_DATE={"2026-09-29":"37.0","2026-10-02":"20.29150544"}
\`\`\`

Source implementation now includes:

- bounded incremental \`/sapi/v1/fiat/payments\` sell ingestion;
- successful fiat sells normalized as \`FIAT_SELL\` external cashflow;
- stable hashed order identity, no raw order number persisted;
- sanitized-provenance import CLI for historical bootstrap parity;
- fail-closed status/currency/timestamp validation;
- the existing cashflow checkpoint advances only after deposit, withdrawal,
  transfer and fiat batches all succeed.

Exact source head: \`7db0a0a429f173430e8d12b3b0dda637459ff833\`.

Validation:

\`\`\`text
P1-P6 + Account/Web regression = 99/99 PASS
runtime mutation = NO
service/timer enable = NO
P7 = NOT STARTED
\`\`\`

Current public Binance developer catalog does not surface
\`/sapi/v1/fiat/payments\`; however the existing V1 runtime implementation and
the operator read-only fetch both verified the endpoint live on 2026-10-04.
Treat it as runtime-verified legacy/undocumented read-only dependency and fail
closed if its response contract changes.

Remaining acceptance blocker is operational only: sanitized provenance file
\`/mnt/spot/ext/tmp/p6-fiat-provenance.json\` is root-owned mode 0600. SentinelX
cannot import its exact raw rows until read-only ACL/group access is granted.
P6 is therefore still NOT PASS.


---

## P6 final acceptance closeout — 2026-10-05

P6 is accepted at exact source/test SHA
`e31d03bad344a9d2e3dfe51e80100e74ac2993fc`.

Acceptance evidence:

```text
UTC=2026-10-04T17:01:33Z
WIB=2026-10-05T00:01:33+07:00
FULL_P1_P6_ACCOUNT_WEB_REGRESSION=100/100_PASS
P6_INTEGRATION=8/8_PASS
SYSTEMD_ANALYZE_VERIFY=PASS
NAV_BENCH_MS=2462.990
VALUATION_COMPLETE=TRUE
HISTORY_INGESTION_ENABLED=FALSE
WEEKLY_MONTHLY_BINANCE_HISTORY_QUERY=NONE
PERIOD_PARITY_ABS_TOLERANCE_USDT=1E-24
OBSERVED_MAX_PERIOD_DELTA_USDT=2E-26
FIAT_PROVENANCE_IMPORT_ROWS=2
FIAT_WEEKLY_USDT=57.29150544
FIAT_MONTHLY_USDT=20.29150544
FIAT_2026_09_29_WIB=37.0
FIAT_2026_10_02_WIB=20.29150544
WEB_V2_GATE_DEFAULT=OFF
WEB_DEFAULT_SOURCE=V1
RUNTIME_DEPLOY=NO
SERVICE_TIMER_RUNTIME_ENABLED=NO
P7_STARTED=NO
BS_READY_PAPER_TELEGRAM_BE_LIVE_ORDER_CHANGE=NO
```

Weekly/monthly are derived only from local Daily WIB primitives. WR/PF are
recomputed locally. NAV freshness is explicit: FRESH <=5m, DEGRADED <=15m,
STALE >15m. Operator live read-only NAV refresh completed in 2462.990 ms.

Sanitized fiat provenance matched frozen V1 exactly and the two events were
imported idempotently. End-to-end P6 integration proves those events aggregate
to weekly 57.29150544 USDT and MTD 20.29150544 USDT cash-out.

V2 Web serving remains gated OFF by default; V1 remains the production default.
Runtime installation/enabling and production cutover remain P7 work.


---

## P7 pre-cutover checkpoint — 2026-10-05

Status: **PRE-CUTOVER PASS / ROOT CUTOVER PENDING**

```text
P7_SOURCE_SHA=21adf479788351929959c6d798fb850eb6584b1b
P7_FOCUSED=5/5_PASS
FULL_P1_P7_SOURCE_REGRESSION=106/106_PASS
SYSTEMD_ANALYZE_VERIFY=PASS

RUNTIME_SOURCE_PARITY=PASS
CANONICAL_V2_DB=YES
NIGHTLY_RECONCILIATION=PASS
FULL_REPLAY_REQUIRED=FALSE
FULL_REPLAY_EXECUTED=FALSE
P7_WRAPPER_ASOF_AFTER_NAV=PASS

PRE_CUTOVER_RECEIPT=/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_binance_account_performance_v2/receipts/p7-precutover-21adf479788351929959c6d798fb850eb6584b1b.txt

PRODUCTION_TIMER_ENABLED=NO
WEB_V2_GATE_ENABLED=NO
PRESENTATION_CUTOVER=NO
```

P7 adds a nightly bounded reconciliation path that checks accounting integrity,
cursor coverage, duplicate economic identities, NAV age and daily finalization.
Any mismatch sets `full_replay_required=true` with explicit reasons, but the
nightly job never executes a 29-day/full replay automatically.

The exact-SHA production cutover and rollback scripts are source-tested. Runtime
app source is staged with source/runtime hash parity, and canonical V2 SQLite is
bootstrapped with accepted V1 evidence plus verified fiat provenance.

The remaining step is root-controlled because systemd unit installation and the
`presentation/current` symlink are root-owned. P7 is not PASS until actual
cutover, natural timer cycle, rollback verification, final recutover and receipt
validation complete.


---

## P7 opening-basis blocker — 2026-10-05

Production cutover was intentionally not executed. Final pre-cutover audit found:

```text
ACCOUNTING_CURSOR_SYMBOLS=50
INVENTORY_SEEDED_SYMBOLS=22
UNSEEDED_SYMBOLS=28
UNSEEDED_WITH_ZERO_CURRENT_QTY=27
UNSEEDED_WITH_POSITIVE_CURRENT_QTY=1
```

The positive-current-quantity symbol has no persisted opening carrying cost. Allowing a future BUY to initialize WAC from zero inventory would create an unexplained accounting delta. P7 therefore fails closed.

Required next fix: persist an explicit opening-basis block for any bootstrap cursor symbol with positive current economic quantity and no inventory seed; accounting must not clear that block on a later fill until opening basis is externally reconciled. Zero-current-quantity unseeded symbols may start fresh after the bootstrap boundary.

No production timer, Web V2 gate, presentation cutover or root deployment was executed.


---

## P7 opening-basis guard acceptance — 2026-10-05

Status: **PASS_OPENING_BASIS_GUARD / ROOT CUTOVER PENDING**

```text
SOURCE_SHA=be5e4565b52513d18012c538bc7ceb8a2e247091
FULL_P1_P7_REGRESSION=109/109_PASS
GUARD_RUNTIME_PARITY=PASS
GUARD_SEEDED_COUNT=1
ZERO_CURRENT_UNSEEDED_COUNT=27
ACCOUNTING_STATUS=PASS_P4_ACCOUNTING
KNOWN_OPENING_BASIS_BLOCK_COUNT=1
UNEXPECTED_ACCOUNTING_BLOCK_COUNT=0
NIGHTLY_RECONCILIATION=PASS
FULL_REPLAY_REQUIRED=FALSE
FULL_REPLAY_EXECUTED=FALSE
SYNTHETIC_FUTURE_BUY_STATUS=BLOCKED
ACCOUNTING_CURSOR_UNCHANGED=TRUE
INVENTORY_ROW_UNCHANGED=TRUE
PERSISTENT_BLOCK_SURVIVED=TRUE
REALIZED_EVENT_CREATED=FALSE
WEB_PRODUCTION_SOURCE=V1
PRODUCTION_TIMER_ENABLED=NO
```

Receipt:

`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_binance_account_performance_v2/receipts/p7-opening-basis-guard-be5e4565b52513d18012c538bc7ceb8a2e247091.txt`

The persistent guard is seeded from the accepted A2 current economic quantity view for cursor symbols that have positive current quantity but no inventory/carrying-cost seed. A guarded symbol is checked before any new fill is applied. A future BUY cannot create inventory, advance the accounting cursor, clear the guard, or create a realized event until opening basis is externally reconciled.

Known `OPENING_BASIS_REQUIRED_POSITIVE_CURRENT_QTY` blocks are explicit partial-accounting exclusions and do not trigger automatic full replay. Unknown accounting blocks still fail nightly reconciliation and escalate.

Current Binance Simple Earn documentation continues to expose read-only Flexible subscription/redemption/reward history for future external basis reconciliation. No mutation endpoint is authorized by Account Performance V2.

P7 is still not PASS: root-controlled systemd installation, Web V2 cutover, natural-cycle validation, rollback verification and final recutover remain pending.


### P7 latest-main realignment checkpoint — 2026-10-05

Immediately before root cutover, `main` advanced to `d9c5354e10323cf4d77cdcefc960dea557b9845e`. The delta touched Live UI macro/Telegram presentation paths and did not modify Account Performance V2, `spot_v4_web/app.py`, or `spot_v4_web/static/account.js`.

The P7 branch merged latest main without conflict at `e866a84df93f657183931066a71da8c46c0dbc9f`. Post-merge validation: Account P1–P7 regression 109/109 PASS; changed upstream UI regression 25/25 PASS. Production V2 remains OFF and root cutover is still pending.


### P7 systemd Python path failure + fix — 2026-10-05

The first root cutover attempt stopped safely before Web/presentation cutover.
A2 NAV refresh succeeded, then the opening-basis CLI failed under systemd with
`ModuleNotFoundError: No module named screener_v33`.

Root cause: systemd invoked runtime scripts outside a repository working directory
and wrappers did not export the runtime app root in PYTHONPATH.

Fix SHA: `e1187014a6ad9ea8a8734c5aff1d27b7b2cf94dc`.

Production, shadow and nightly reconciliation wrappers now export the canonical
runtime app root in PYTHONPATH before invoking Python CLIs.

Acceptance:

```text
P1-P7 regression = 110/110 PASS
systemd-analyze verify = PASS
runtime wrapper hash parity = PASS
clean environment nightly wrapper RC = 0
nightly reconciliation = PASS
full replay executed = NO
```

Receipt:
`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_binance_account_performance_v2/receipts/p7-pythonpath-fix-e1187014a6ad9ea8a8734c5aff1d27b7b2cf94dc.txt`.

Production Web remains V1. Root cutover must be retried from this exact or later
documented SHA; P7 remains IN_PROGRESS until natural-cycle and rollback verification pass.


### P7 final latest-main pre-cutover checkpoint — 2026-10-05

Latest main advanced to `2c57c0ad0dfc680be6af1195f16f3f82d1f474e3` with Live UI glossary/Telegram/static changes only. It did not modify Account Performance V2, `spot_v4_web/app.py`, or `spot_v4_web/static/account.js`.

Merge SHA: `3a60158d3c03fee5634148f2ec58d668b8231af9`.

Post-merge validation:

```text
ACCOUNT_P1_P7=110/110_PASS
UPSTREAM_UI_DELTA=33/33_PASS
SYSTEMD_RUNTIME_PYTHONPATH=PASS_CLEAN_ENV
PRODUCTION_WEB_SOURCE=V1
ROOT_CUTOVER=PENDING
```

The next root action should first retry only `spot-v4-account-performance-v2.service`; full Web/presentation cutover remains gated on that service passing with the fixed runtime wrapper.


### P7 service-only retry acceptance — 2026-10-05

After the systemd runtime PYTHONPATH fix, the root operator retried only
`spot-v4-account-performance-v2.service`. The service completed successfully
without enabling the production timer or switching the Web source.

```text
SERVICE_START_RC=0
READ_MODEL_STATUS=PASS_ACCOUNT_PERFORMANCE_V2_READ_MODEL
NAV_STATUS=FRESH
NAV_AGE_SECONDS=2.022
HEALTH_STATUS=PASS_NIGHTLY_BOUNDED_RECONCILIATION
KNOWN_OPENING_BASIS_BLOCKS=1
UNEXPECTED_ACCOUNTING_BLOCKS=0
FULL_REPLAY_REQUIRED=FALSE
FULL_REPLAY_EXECUTED=FALSE
PRODUCTION_TIMER=DISABLED_INACTIVE
WEB_SOURCE_MODEL=SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V1
```

Systemd reported the oneshot service as successfully deactivated after about
18.965 seconds wall-clock runtime. This closes the previous
`ModuleNotFoundError: screener_v33` blocker.

Latest main `03b3371766b4135a5f1863066fadd3922a09b161` was merged without
conflict at `30fb2de7a027a56d08c0a6beb6bb57a5b46ebd3f`. Post-merge Account
P1-P7 regression is 110/110 PASS and the changed macro-event regression is
19/19 PASS.

P7 remains IN_PROGRESS until the exact-SHA full cutover, natural timer cycle,
rollback verification and final recutover complete.


### P7 final cutover sync — 2026-10-05

Immediately before full root cutover, latest main
`9184770c8c879beb7ff881bff2d565ec86fa8ce0` was merged without conflict at
`6aea0d85beb0936d916e0da5a3dc07fd583966ed`.

Post-merge validation:

```text
ACCOUNT_P1_P7=110/110_PASS
MACRO_DELTA=19/19_PASS
SERVICE_ONLY_RETRY=PASS_RC0
WEB_PRODUCTION_SOURCE=V1
PRODUCTION_TIMER=OFF
ROOT_FULL_CUTOVER=PENDING
```

The upstream delta is documentation-only weekly-macro M9B/M9D closeout and
does not modify Account Performance V2 or the Account Web adapter.


### P7 reconciliation lock-path failure + transactional hardening — 2026-10-05

The second root cutover attempt stopped safely during reconciliation service
preflight. The reconciliation unit kept `ProtectSystem=strict`, while `flock`
attempted to create `/run/spot-v4-account-performance-v2-reconcile.lock`.
Systemd therefore rejected the lock creation with exit status 73/CANTCREAT.

Root cause and fix:

```text
ROOT_CAUSE=FLOCK_TARGET_UNWRITABLE_UNDER_PROTECTSYSTEM_STRICT
FIX_SOURCE_SHA=36fd6d909d70e1e6e04012beb11736917e22b092
LOCK_PATH=/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_binance_account_performance_v2/.scheduler.lock
LOCK_SCOPE=SHARED_REFRESH_RECONCILE_SHADOW
PROTECTSYSTEM_STRICT=PRESERVED
FULL_P1_P7_REGRESSION=113/113_PASS
STATE_LOCK_CREATE=PASS
CLEAN_ENV_RECONCILIATION=PASS
FULL_REPLAY_EXECUTED=NO
```

Using one shared writable state lock also prevents refresh/reconciliation overlap.

The failed cutover had created the Web V2 systemd drop-in before service
preflight completed. Production Web itself remained V1 because presentation
was not switched and the service was not restarted. Cutover transaction
ordering is now hardened: both V2 service preflights must pass before creating
the Web drop-in or switching presentation. An unrecorded pre-existing Web V2
drop-in causes fail-closed cutover. Rollback now clears the active marker only
after V1 restoration is verified.

P7 remains IN_PROGRESS. The stale drop-in from the failed attempt must be
removed by root after verifying current Web=V1 and timers=OFF, then the exact
new SHA cutover sequence may be retried.


---

## P7 final production acceptance — 2026-10-05

Status: **PASS_P7_PRODUCTION**

```text
DEPLOY_SHA=bd30faee84ba416bd2ebf9e648923591f23f6477
FINAL_STATUS=PASS_P7_CUTOVER
WEB_SOURCE_MODEL=SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V2_READ_MODEL
WEB_SOURCE_GATE=V2_SHADOW_GATED
WEB_STATUS=FRESH
V2_TIMER_ENABLED=enabled
V2_TIMER_ACTIVE=active
RECON_TIMER_ENABLED=enabled
RECON_TIMER_ACTIVE=active
WEB_SERVICE_ACTIVE=active
READ_MODEL=PASS_ACCOUNT_PERFORMANCE_V2_READ_MODEL
HEALTH=PASS_NIGHTLY_BOUNDED_RECONCILIATION
KNOWN_OPENING_BASIS_BLOCKS=1
UNEXPECTED_ACCOUNTING_BLOCKS=0
FULL_REPLAY_REQUIRED=FALSE
FULL_REPLAY_EXECUTED=FALSE
NATURAL_TIMER_CYCLE=PASS
ROLLBACK_TO_V1=PASS
FINAL_RECUTOVER=PASS
```

Final production presentation release:

`/home/coin_screener_v4_0_0_rc1_1/presentation/releases/account-performance-v2-bd30faee84ba416bd2ebf9e648923591f23f6477`

Rollback target verified:

`/home/coin_screener_v4_0_0_rc1_1/presentation/releases/9ebc7c8cb0fad8ce5eddfb3d1644f216f6f45e38`

Canonical receipts:

- `research/spot_v4_binance_account_performance_v2/receipts/p7-cutover-bd30faee84ba416bd2ebf9e648923591f23f6477.txt`
- `research/spot_v4_binance_account_performance_v2/receipts/p7-natural-cycle-bd30faee84ba416bd2ebf9e648923591f23f6477.log`
- `research/spot_v4_binance_account_performance_v2/receipts/p7-web-first-bd30faee84ba416bd2ebf9e648923591f23f6477.json`
- `research/spot_v4_binance_account_performance_v2/receipts/p7-web-rollback-bd30faee84ba416bd2ebf9e648923591f23f6477.json`
- `research/spot_v4_binance_account_performance_v2/receipts/p7-web-final-bd30faee84ba416bd2ebf9e648923591f23f6477.json`

Evidence proves the complete P7 sequence: first production cutover, natural
3-minute refresh cycle, rollback to V1, and final recutover to V2. The
persistent opening-basis exclusion remains explicit and stable. No automatic
full historical replay occurred.

P7 is complete. Account Performance V2 is the production Account Web read
model. This does not change BS decisions, READY, PAPER, Telegram, BE, or live
order authority.
