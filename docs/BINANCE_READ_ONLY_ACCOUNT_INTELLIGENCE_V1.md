# Binance Read-Only Account Intelligence V1

Status: **DESIGN / DOCUMENTATION ONLY / NOT IMPLEMENTED**
Date: **2026-10-02**

## 1. Purpose

Define a strictly read-only Binance account-observability layer for Bottrade Spot.

The purpose is to measure what actually happens to operator capital after trades,
fees, deposits, withdrawals and valuation changes, without giving BS, Web UI, MI
or this component any authority to place/cancel orders, transfer funds or
withdraw assets.

This component is intended to answer:

~~~text
what is the current actual Binance Spot balance?
how much capital is currently free versus held in assets?
why did account value increase or decrease?
what was daily / weekly / monthly trading performance?
how much was deposited or withdrawn?
how much profit is actually withdrawable?
how much of BS opportunity was captured in the real account?
~~~

It is an accounting/performance plane, not a trading-decision plane.

## 2. System boundary

~~~text
BINANCE ACCOUNT
      |
      | signed USER_DATA / wallet history
      | READ ONLY
      v
BINANCE ACCOUNT INTELLIGENCE
      |
      +--> account balance snapshots
      +--> trade/fill ledger
      +--> fee ledger
      +--> deposit/withdrawal ledger
      +--> internal-transfer classification
      +--> daily/weekly/monthly performance
      +--> optional BS opportunity/capture attribution
      |
      v
WEB UI / REPORTING ONLY
~~~

Authority is fixed:

~~~text
BS_DECISION_EFFECT = NONE
MI_DECISION_EFFECT = NONE
READY_MUTATION     = false
PAPER_MUTATION     = false
TELEGRAM_MUTATION  = false
BE_MUTATION        = false
ORDER_CREATE       = FORBIDDEN
ORDER_CANCEL       = FORBIDDEN
TRANSFER           = FORBIDDEN
WITHDRAW           = FORBIDDEN
LIVE_ORDER_CHANGE  = false
~~~

No account result may automatically modify strategy, qualification, sizing,
entry, target, exit or BE execution.

## 3. Binance permission contract

Implementation must use a dedicated read-only Binance API key.

Connection acceptance requires, at minimum:

~~~text
enableReading = true
~~~

Mutation permissions must be disabled. The implementation must verify Binance
API-key permission state before accepting the connection and fail closed when
a mutation capability is enabled.

Examples of mutation capabilities that must not be accepted include:

~~~text
enableSpotAndMarginTrading
enableWithdrawals
enableInternalTransfer
permitsUniversalTransfer
enableMargin
enableFutures
enablePortfolioMarginTrading
other future write/trade/transfer permissions
~~~

The exact permission-field set must be revalidated against current official
Binance documentation at implementation time.

Recommended operational hardening:

~~~text
dedicated API key for Account Intelligence only
IP whitelist to the intended VPS/backend
secret stored backend-only
secret never returned to browser
secret never written to Git
secret never written to logs
secret never included in telemetry/receipts
rotation/revocation procedure documented
~~~

Official Binance USER_DATA endpoints are signed. Current Binance documentation
also exposes an API-key restriction endpoint that reports read/trade/withdraw/
transfer-related permissions. Implementation must use official Binance
semantics rather than infer permission safety from UI labels.

## 4. Source-of-truth balance model

The primary account values must come from Binance. The project must not invent
a synthetic account balance.

Two concepts must remain separate:

~~~text
AVAILABLE CASH
= actual free balance available in Binance Spot

NET ASSET VALUE (NAV)
= current marked value of all included Spot assets
  including available cash + held assets
~~~

A BUY may reduce free USDT while leaving NAV approximately unchanged before
fees and market movement. Therefore:

~~~text
USDT decrease after BUY != trading loss
asset increase after BUY != deposit
withdrawal != trading loss
deposit != trading profit
~~~

## 5. Ledger model

Minimum normalized event classes:

~~~text
TRADE_FILL_BUY
TRADE_FILL_SELL
TRADING_FEE

DEPOSIT_EXTERNAL
WITHDRAWAL_EXTERNAL

TRANSFER_INTERNAL_IN
TRANSFER_INTERNAL_OUT

BALANCE_SNAPSHOT
VALUATION_SNAPSHOT
~~~

A valuation change is derived account-value evidence, not a Binance cash-flow
transaction.

Minimum event fields should include when available:

~~~text
event_id
event_at
event_type
source = BINANCE

asset
amount
base_value_usdt
optional_display_value_idr
valuation_price
valuation_at

symbol
order_id
trade_id
side
fill_price
fill_qty
commission
commission_asset

transaction_id
network
address_or_reference_redacted

balance_before
balance_after
nav_before
nav_after

source_record_id
source_timestamp
ingested_at
dedupe_key
~~~

Sensitive wallet/address information should be redacted or omitted from the Web
UI unless it is operationally necessary.

## 6. External cash flow versus internal transfer

External flows affect business cash extraction:

~~~text
DEPOSIT_EXTERNAL
WITHDRAWAL_EXTERNAL
~~~

Internal Binance movements must not be treated as external profit/loss:

~~~text
Spot -> Funding
Funding -> Spot
Spot -> Earn
Earn -> Spot
other account-to-account internal transfers
~~~

These are classified as internal transfers.

When the same asset leaves one internal Binance wallet and enters another, the
system must avoid interpreting that movement as economic withdrawal/deposit.

## 7. Performance accounting

### 7.1 External-flow-adjusted account result

For a consistent account scope and valuation currency:

~~~text
EXTERNAL_FLOW_ADJUSTED_ACCOUNT_RESULT
=
ending_nav
+ external_withdrawals_value
- external_deposits_value
- starting_nav
~~~

This measures account-value change after neutralizing external capital flows.

It is not identical to realized trading PnL because it may include unrealized
mark-to-market changes.

### 7.2 Realized trading result

A separate fill-based metric should report:

~~~text
REALIZED_TRADING_RESULT
=
realized_trade_pnl
- trading_fees
- other included execution costs
~~~

Exact realized-cost-basis methodology must be frozen before implementation and
must not be inferred inconsistently per page.

### 7.3 Withdrawable cash

The business question is different from mark-to-market performance:

~~~text
MONTHLY_WITHDRAWABLE_PROFIT
= cash that can be withdrawn while preserving the chosen working-capital floor
~~~

The working-capital floor is an operator/business setting, not a BS trading
signal and not an automatic withdrawal instruction.

The current business objective remains observational:

~~~text
MONTHLY_COST_TARGET_IDR = 7,000,000
~~~

No automatic withdrawal or transfer is permitted.

## 8. Valuation rules

Reports may display USDT and IDR, but must preserve the source valuation.

Recommended model:

~~~text
canonical accounting/display base = USDT
optional operator display          = IDR
~~~

For deposits/withdrawals in non-USDT assets, event value should use an explicit
timestamped valuation policy so historical cash flows are not valued using a
future/current price.

The exact valuation source and fallback policy must be documented before
implementation.

## 9. Reporting periods

The Account Intelligence UI should support:

~~~text
TODAY
7 DAYS / WEEK
MONTH
CUSTOM RANGE
~~~

Calendar boundaries for operator-facing reporting should use WIB consistently.

Period summaries should expose at least:

~~~text
opening_nav
closing_nav
available_cash
held_asset_value

gross_realized_profit
gross_realized_loss
trading_fees
net_realized_trading_result

external_deposits
external_withdrawals
internal_transfers_in
internal_transfers_out

external_flow_adjusted_account_result
return_pct
max_drawdown

trade_count
positive_trade_count
negative_trade_count
win_rate
profit_factor
capital_utilization
turnover
~~~

Metrics must state whether they are realized-only or include unrealized
mark-to-market value.

## 10. Calendar UI

The calendar concept may visually resemble a familiar exchange PnL calendar, but
the semantics must be explicit.

Each day may show:

~~~text
NET TRADING PNL
RETURN %
TRADE COUNT
optional DEPOSIT / WD marker
~~~

Example:

~~~text
28 SEP
+Rp1.05M
+10.8%
T 4
WD Rp300K
~~~

The primary positive/negative day state must follow the selected trading/account
performance metric, not raw balance change.

Example:

~~~text
trading result  +Rp600K
withdrawal      -Rp1.0M

calendar trading result remains +Rp600K
withdrawal is shown separately
~~~

This prevents a withdrawal from being rendered as a losing trading day.

## 11. Daily detail

Clicking a calendar day should expose a bounded detail view:

~~~text
opening NAV
closing NAV
available cash

gross trading PnL
fees
net realized trading result

deposit
withdrawal
internal transfer

external-flow-adjusted account result
~~~

Trade rows:

| Field | Meaning |
|---|---|
| symbol | traded pair |
| entry/fills | actual Binance fills |
| exit/fills | actual Binance fills |
| quantity/notional | actual size |
| fee | actual commission |
| realized PnL | fill-based result |
| holding time | actual elapsed time |
| BS attribution | optional exact-plan/opportunity link |

## 12. Weekly report

Weekly reporting should summarize:

~~~text
trading days
positive days
negative days

gross profit
gross loss
fees
net realized trading result

deposit
withdrawal
external-flow-adjusted account result

ending NAV
available cash

trade count
win rate
average win
average loss
profit factor
max drawdown
capital utilization
turnover
~~~

## 13. Monthly report and business target

Monthly view should include:

~~~text
starting NAV
ending/current NAV

external deposits
external withdrawals
external-flow-adjusted account result

realized trading result
fees

monthly target IDR
target coverage
remaining target
~~~

The current business target is observational only:

~~~text
MONTHLY_COST_TARGET_IDR = 7,000,000
target_coverage_ratio =
    selected_period_business_result_idr / 7,000,000
~~~

The UI must not encourage additional trades merely because the remaining target
is non-zero.

## 14. BS capture attribution

A later phase may join real Binance fills to exact BS evidence:

~~~text
BS first-visible opportunity
-> BS opportunity/generation
-> immutable BS plan if one exists
-> actual Binance fill
-> actual exit
-> actual captured move
~~~

Candidate metrics:

~~~text
available_forward_move_from_first_visible
BS_expected_move
BS_realistic_capture
actual_account_capture
capture_efficiency
entry_latency
exit_efficiency
missed_opportunity
non-BS discretionary_trade
~~~

This join must use exact identity/time evidence. Symbol-only joins are
insufficient when multiple generations exist.

The Account Intelligence plane remains observational even after attribution.

## 15. Relationship to existing Performance Calendar

The current Spot Web UI already has Signal Performance calendar-WIB reporting.

That surface and this proposed Account Intelligence are different evidence
domains:

~~~text
SIGNAL PERFORMANCE CALENDAR
= BS/PAPER/signal research performance

BINANCE ACCOUNT CALENDAR
= actual operator Binance account performance and cash flow
~~~

They must not share labels that imply they are the same result.

A future UI may show both side by side for comparison, but should preserve
source identity.

## 16. Proposed UI information architecture

A future read-only Account page may use:

~~~text
ACCOUNT
  Overview
  Calendar
  Trades
  Cash Flow
  Performance
~~~

Compact overview cards:

~~~text
Net Asset Value
Available Cash
Trading PnL for selected period
Withdrawals for selected period
~~~

Recommended primary visualizations:

~~~text
1. NAV / equity curve
2. cumulative trading PnL excluding external cash-flow distortion
3. monthly cash extraction / withdrawals
~~~

Avoid adding charts that do not help answer capital, performance or BS-capture
questions.

## 17. Sync and storage

The backend should use bounded incremental synchronization rather than full
history downloads on every page load.

Required design properties:

~~~text
cursor / last-successful-sync state
idempotent dedupe
source timestamps preserved
bounded API weight
retry/backoff
partial-sync state explicit
last_successful_sync_at
source health
no browser-direct Binance secret usage
~~~

Historical import and forward live sync must be distinguishable.

A partial or stale account snapshot must never be presented as current without
an explicit stale/incomplete state.

## 18. Implementation phases

### A0 — documentation freeze

This document only.

### A1 — security/permission connection contract

Implement backend-only credential storage and permission verification.
No history ingestion until the connection is proven read-only.

### A2 — current balance snapshot

Read actual current account balances/NAV with no transaction mutation.

### A3 — historical ledger

Incrementally ingest trades, fees, deposits, withdrawals and internal transfers.

### A4 — accounting reconciliation

Freeze valuation/cost-basis rules and verify:

~~~text
ledger
<-> Binance current balances
<-> external flow
<-> period result
~~~

### A5 — daily/weekly/monthly UI

Add Overview, Calendar, Trades, Cash Flow and Performance views.

### A6 — BS capture attribution

Join account fills to exact BS opportunity/generation/plan evidence where a
valid exact join exists.

No automatic BS-policy adaptation is authorized.

## 19. Acceptance principles

Implementation is not complete merely because the API connection succeeds.

Minimum acceptance should include:

~~~text
read-only permission verification PASS
mutation permissions disabled
secret exposure test PASS
current balance parity PASS
trade-history sample parity PASS
deposit/withdrawal sample parity PASS
internal-transfer classification tested
dedupe/idempotency PASS
WIB period-boundary PASS
calendar-summary/detail parity PASS
withdrawal not counted as trading loss
deposit not counted as trading profit
BUY cash decrease not counted as immediate loss
stale/partial sync visibly marked
BS/READY/BE/LIVE mutation = NONE
~~~

## 20. Non-goals

~~~text
NO order placement
NO order cancellation
NO fund transfer
NO withdrawal
NO auto sizing from account performance
NO auto strategy change from account outcome
NO automatic target-chasing behavior
NO automatic capital-recycling execution
NO direct MI authority
NO direct BE credential sharing
~~~

## 21. Final design status

~~~text
COMPONENT = BINANCE_READ_ONLY_ACCOUNT_INTELLIGENCE_V1
STATUS = DOCUMENTED_NOT_IMPLEMENTED

BALANCE_SOURCE = BINANCE_ACTUAL
ACCOUNT_LEDGER = PLANNED
DAILY_REPORT = PLANNED
WEEKLY_REPORT = PLANNED
MONTHLY_REPORT = PLANNED
CALENDAR_UI = PLANNED
TRADE_HISTORY = PLANNED
DEPOSIT_HISTORY = PLANNED
WITHDRAWAL_HISTORY = PLANNED
INTERNAL_TRANSFER_CLASSIFICATION = PLANNED
BS_CAPTURE_ATTRIBUTION = FUTURE

READ_ONLY_REQUIRED = YES
ORDER_CREATE = FORBIDDEN
ORDER_CANCEL = FORBIDDEN
TRANSFER = FORBIDDEN
WITHDRAW = FORBIDDEN
BS_DECISION_EFFECT = NONE
BE_MUTATION = NONE
LIVE_ORDER_CHANGE = NONE
~~~


## 22. Implementation checkpoint — P6 A1 security gate — 2026-10-02

The first implementation tranche now exists:

```text
A1 source implementation = READY
live credential acceptance = PENDING OPERATOR READ-ONLY KEY

component:
SPOT_V4_BINANCE_ACCOUNT_INTELLIGENCE_SECURITY_V1
schema = 1.0.0
```

A1 implements only:

```text
GET /api/v3/time
GET /sapi/v1/account/apiRestrictions
strict read-only permission evaluator
backend-only HMAC credential contract
root-owned 0600 installer
sanitized verifier output
```

No A2/A3 ingestion is enabled.

Current pre-credential state:

```text
A1_NOT_CONFIGURED
balance_ingestion_enabled = false
history_ingestion_enabled = false
```

Canonical implementation document:

`docs/plans/SPOT_V4_P6_A1_BINANCE_ACCOUNT_SECURITY_V1_20261002.md`


## 23. Canonical Binance secret zone — 2026-10-02

P6 A1 credential storage is normalized to:

```text
/data/binance/account-intelligence.env
owner = root:root
mode = 0600
```

This is distinct from the BE credential store:

```text
/data/binance/binance-api.md
```

Account Intelligence must continue using its own dedicated read-only key; BE
execution credentials are not an implicit fallback. The existing
`/data/binance` directory ownership/mode is not mutated by the A1 installer.


## 24. P6 A2 current Spot balance/NAV source checkpoint — 2026-10-02

A1 has passed live strict read-only verification for dedicated key fingerprint
`85e4ba0b444d`.

A2 source now implements:

```text
live A1 permission recheck
GET /api/v3/account?omitZeroBalances=true
GET /api/v3/ticker/price
current nonzero Spot balances
free/locked USDT
current marked NAV in USDT
explicit partial valuation state
```

No history ingestion is enabled and no execution authority is introduced.

Canonical A2 document:

`docs/plans/SPOT_V4_P6_A2_CURRENT_SPOT_BALANCE_NAV_V1_20261002.md`


## 25. A2 live-partial repair — Simple Earn receipt reconciliation

The first real A2 snapshot exposed 17 nonzero `LD*` account rows that have no
ordinary Spot market mark. A2 must not price these by blindly removing the
prefix.

Schema `1.1.0` adds read-only Simple Earn Flexible Position evidence using
`GET /sapi/v1/simple-earn/flexible/position`. An unpriced LD row is treated as
a Simple Earn receipt only when the underlying asset is present in the official
Flexible Position response. Receipt rows are excluded from Spot NAV, while the
authoritative underlying `totalAmount` is valued separately as Flexible Earn
NAV.

This creates explicit current-value scopes:

```text
available_cash_usdt = tradeable free Spot USDT only
spot_nav_usdt = economic Spot balances excluding reconciled Earn receipts
flexible_earn_nav_usdt = marked Simple Earn Flexible positions
account_nav_usdt = spot_nav_usdt + flexible_earn_nav_usdt
```

No Earn subscribe/redeem endpoint is allowed.


## 27. P6 A3.1 cashflow ledger source checkpoint — 2026-10-03

A3 begins with a bounded account-wide cashflow ledger:

- deposits;
- withdrawals;
- Spot-adjacent internal/universal transfers.

Trade/fill history is deferred to A3.2 because Binance Spot myTrades is
per-symbol and should not be discovered using an unbounded exchange-wide sweep.

A3.1 source is read-only, idempotent, privacy-preserving in Git, and re-checks
A1 permissions on every live run.

Document:
docs/plans/SPOT_V4_P6_A3_1_CASHFLOW_LEDGER_V1_20261003.md


## A3.1 live empty-page compatibility note — 2026-10-03

The first live A3.1 bounded cashflow run exposed a response-shape edge case on
`GET /sapi/v1/asset/transfer`: the decoder received a non-list `rows` value
for an empty transfer page and failed with `TRANSFER_ROWS_NOT_LIST`.

The canonical compatibility rule is intentionally narrow:

```text
total == 0 AND rows is null/missing
=> normalize rows to []

otherwise rows must be a list
=> fail closed
```

This does not relax permission, identity, dedupe, or mutation safety rules.


## 28. P6 A3.1 live acceptance COMPLETE — 2026-10-03

After the empty universal-transfer page compatibility repair, the bounded
30-day live cashflow run passed.

```text
status = PASS_A3_1_CASHFLOW_LEDGER
FINAL_STATUS = PASS_P6_A3_1_CASHFLOW_LEDGER
event_count = 1
deposits = 0
withdrawals = 0
internal_transfers = 1
```

The runtime artifact was separately checked for unique event identity,
source-count reconciliation, strict permission acceptance, and internal-flow
classification. All checks passed.

No account nominal amounts are copied into Git.

The next tranche is explicitly named **P6 A3.2 Account Trade/Fill Ledger**.
This disambiguates it from the unrelated historical/research module
**A3.2 Expected Move**.


## 29. P6 A3.2 Account Trade/Fill Ledger source checkpoint — 2026-10-03

P6 A3.2 now has a bounded read-only source implementation.

Canonical model:

```text
SPOT_V4_BINANCE_ACCOUNT_TRADE_FILL_LEDGER_V1@1.0.0
```

The name **P6 A3.2 Account Trade/Fill Ledger** is used deliberately to avoid
confusion with the pre-existing research module **A3.2 Expected Move**.

Binance Spot trade history is per-symbol, so V1 does not scan the entire
exchange. Candidate symbols are seeded from A2 current account evidence, A3.1
cashflow assets, bounded SPOT daily account snapshots, current open orders,
existing ledger symbols, and optional explicit operator symbols.

Hard safety/budget controls:

```text
max candidate symbols = 40
max myTrades requests = 80
max lookback           = 29 days
default derived quote  = USDT
```

V1 explicitly keeps:

```text
account_wide_trade_history_complete = false
```

until symbol-discovery completeness can be independently proven.

Fill commission is preserved, while realized PnL/cost basis remains deferred to
P6 A4 Accounting Reconciliation.

Plan:
`docs/plans/SPOT_V4_P6_A3_2_ACCOUNT_TRADE_FILL_LEDGER_V1_20261003.md`


## 30. P6 A3.2 symbol-backlog compatibility repair — 2026-10-03

The first live A3.2 run exposed a local discovery-budget mismatch:

```text
SYMBOL_BUDGET_EXCEEDED:103>40
```

This happened before `myTrades` ingestion and did not indicate credential,
permission, or Binance endpoint failure.

The corrected contract separates total discovered universe from per-run
workload:

```text
MAX_DISCOVERED_SYMBOLS = 200
MAX_SYMBOLS_PER_RUN = 40
MAX_TRADE_REQUESTS = 80
MAX_LOOKBACK = 29d
```

Partial progress is now persisted with a frozen original time window and
resumed on the next run. Completed symbols are not queried again.

Exact deployed repair SHA:

```text
98cacb56885c2b42ca0f874866ab30c4d645fbac
```

A3.2 still does not claim full account-wide historical symbol completeness,
and realized PnL remains deferred to P6 A4.


## 31. P6 A3.2 final live acceptance — 2026-10-03

P6 A3.2 Account Trade/Fill Ledger is COMPLETE.

```text
103/103 bounded candidate symbols completed
516 fills
233 BUY
283 SELL
516/516 event IDs unique
candidate-symbol history complete = true
account-wide historical-symbol completeness = false by design
```

No execution authority or mutation was introduced.

The next tranche is explicitly **P6 A4 Accounting Reconciliation**. This name
must remain distinct from unrelated Strategy research modules also named A4.

A4 is gated by data-quality reconciliation. It must freeze cost-basis rules and
must not treat incomplete opening inventory evidence as zero-cost inventory.


## 32. P6 A4.0 Accounting Reconciliation Gate — LIVE PASS

P6 A4.0 is now deployed and accepted at:

~~~text
f8d32e237c4398e2d0537833ce1b03366843bb30
~~~

A4.0 is intentionally a reconciliation/data-quality gate, not a PnL engine.

~~~text
50 assets with fills
516 fills
2 self-contained zero-opening diagnostics
9 opening quantity present / cost unknown
39 unreconciled negative opening residuals
realized_pnl_ready_asset_count = 0
~~~

Every asset remains fail-closed with `realized_pnl=null` until A4.1 provides
opening carrying-cost and non-trade-flow evidence.

Current Binance documentation still limits Daily Account Snapshot to a period
under 30 days / last month, while Simple Earn Flexible history endpoints remain
available for subscription/redemption/reward evidence. A4.1 must use those
read-only histories rather than infer missing quantities.

No BS/READY/PAPER/Telegram/BE/LIVE authority is introduced.


## 33. P6 A4.1 Opening Basis + Non-Trade Flow Evidence — deployed

A4.1 implementation is merged and installed at exact SHA
`62e9106ad77f9c912cd6face5b35936effa9d2fc`.

It rechecks the read-only permission contract, probes bounded older Spot fills,
and reads Simple Earn Flexible subscription/redemption/reward history. Because
A2 already treats Spot + Flexible as one economic quantity, subscription and
redemption are provenance-only; rewards may explain economic quantity inflows.

Current Binance documentation confirms that Spot `myTrades` is symbol-scoped,
supports up to 1000 results, and when called without a condition returns recent
trades. Current Simple Earn documentation/official connector metadata retains
the three Flexible history endpoints and paginated `current`/`size`
parameters.

Runtime source validation is PASS. Live acceptance is pending one root run
because the credential env is root-only and SentinelX sudo is not authorized
for this wrapper.


## 34. A4 temporal alignment correction — 2026-10-03

A4.1 live PASS exposed that the preceding A4.0 residual computation used a
stale A2 holdings snapshot relative to the A3.2 trade-window end.

The earlier residual classification must not be used for realized accounting.

A4.0 `1.1.0` now fails closed unless A2, A3.1 and A3.2 describe the same
accounting interval. A3.1 rows outside the exact A3.2 interval are ignored.

Canonical refresh is now one root-only wrapper:

`ops/run_spot_v4_binance_account_aligned_accounting_inputs_v1.sh`

It performs A2 -> A3.1 -> bounded/resumable A3.2 -> A4.0 -> A4.1 without any
service restart or scheduler mutation.


## 35. P6 A4.1.1 deterministic trade-prefix coverage

A4.1 schema `1.1.0` replaces recent-probe completeness inference with bounded
`fromId=0` prefix pagination.

The contract now proves only what accounting requires:

~~~text
all returned user trades from the fromId-zero prefix
through the A3.2 accounting-window start
~~~

Coverage is complete only when the window boundary is reached or the query
prefix is exhausted. Duplicate/regressing trade IDs and request/page budget
exhaustion fail closed.

No final realized PnL, trading authority or mutation path is introduced.


## 36. P6 A4.2 alternate-pair quantity forensic

The accepted A4.1.1 evidence does not justify realized PnL yet. The 10
trade-derived opening-basis candidates all have currently-active Spot pairs
outside the USDT-only A3.2 discovery scope.

A4.2 V1 therefore performs bounded, signed, read-only `myTrades` queries for
those alternate pairs and adjusts quantity only. It does not infer USDT cost
basis for non-USDT quotes.

If a gap persists, documented Binance Wallet read-only sources such as
`GET /sapi/v1/asset/assetDividend` and
`GET /sapi/v1/asset/dribblet` are the next evidence sources to evaluate,
rather than assuming unexplained quantity is zero.


## 37. Canonical Binance symbol normalization

Account Intelligence no longer assumes Binance Spot symbols are ASCII-only or
at least five/four characters long.

Current Binance exchange metadata is the pair metadata authority. Symbol text
normalization permits bounded Unicode alphanumeric identifiers so current
canonical short symbols such as `REU` and Unicode asset symbols are not
rejected before metadata lookup.

The validator continues to reject separators and other non-alphanumeric input.
This change affects parsing only; it does not expand execution authority.


## 38. Pre-window cashflow forensic

A4.2 ruled out currently-active alternate Spot pairs for the unresolved opening
quantity mismatch.

A4.2.1 now tests pre-window wallet cashflows without changing the canonical
A3.1 accounting-window ledger. It uses read-only deposit, withdrawal and
Spot-adjacent universal-transfer history in bounded segments.

The result is explicitly `PARTIAL`: source availability/retention is not
silently promoted to lifetime completeness. Only successful/confirmed rows
change the forensic quantity estimate. Final realized PnL remains disabled.


## 39. Asset Dividend + Dust forensic

After alternate Spot pairs and pre-window deposit/withdraw/transfer evidence
failed to explain the current 10 quantity gaps, A4.2.2 adds Asset Dividend and
Dust history as bounded read-only evidence.

The implementation does not infer undocumented semantics. In particular,
Asset Dividend `direction` is stored but not translated into quantity sign.
For Dust, only the explicit source-asset `amount` is treated as an outflow.
Dust coverage remains `PARTIAL` because Binance documents the history
endpoint as returning only the most recent 100 records.

This stage remains forensic-only and cannot enable realized PnL.


## 40. Account Performance V1 — simplified operator scope

The operator scope is now simplified around business/account reporting rather
than full cost-basis reconstruction for every low-priced asset.

Primary outputs:

~~~text
CURRENT ACCOUNT NAV
AVAILABLE CASH

DEPOSIT
WITHDRAWAL / WD

REALIZED TRADE RESULT:
- DAILY (current WIB calendar day)
- WEEKLY (Monday-to-current-time WIB)
- MONTHLY (calendar month-to-date WIB)
~~~

Cash-flow semantics are fixed:

~~~text
DEPOSIT != trading profit
WITHDRAWAL != trading loss
INTERNAL TRANSFER != deposit/withdrawal
~~~

Detailed realized trade-PnL scope:

~~~text
current USDT price >= 1.00
=> attempt exact full-history moving-weighted-average realized PnL

current USDT price < 1.00
=> exclude from detailed realized trade-PnL
=> still include its value in account NAV
~~~

No guessed result is allowed. If an eligible symbol cannot establish an exact
cost basis because of prior/non-trade inventory, third-asset fee valuation or
incomplete trade history, that symbol is reported as
`EXCLUDED_FROM_REALIZED_PNL` with an explicit blocker.

Account Performance V1 refreshes A2 + aligned A3.1/A3.2 before reporting so
the current NAV and trade-discovery cohort share one timestamp.

Implementation:

~~~text
model = SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V1@1.0.0
PR = 692
DEPLOY_SHA = e43a40f3bff688ee03492ed0f8d30b49919934d7
focused/runtime tests = 5/5 PASS
source/runtime parity = 3/3 PASS
service restart = NO
scheduler change = NO
~~~

The earlier A4.2.2 Dividend/Dust forensic is retained as research evidence but
is no longer a blocker for this simplified reporting scope.


## 41. A5 Account Performance UI V1

A read-only Account UI is implemented as a separate surface from Signal
Performance to prevent cohort/semantic mixing.

~~~text
route = /account
API   = /api/v2/account/performance
source = SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V1
~~~

Displayed information:

- current Account NAV;
- available cash;
- held asset marked value;
- daily / week-to-date / month-to-date realized trade result;
- deposit and withdrawal shown separately from trading result;
- daily realized-PnL series;
- detailed trade scope and blocked-symbol reasons.

Browser output is field-whitelisted. Permission-contract details, API-key
fingerprint and credential metadata are not exposed.

Implementation:

~~~text
PR = 694
DEPLOY_SHA = babdfd7a964d1726a994a3c8540b9bea6e437aa8
new UI tests = 4/4 PASS
web regression = 17/17 PASS
runtime source parity = 5/5 PASS
static /static/account.html = HTTP 200
~~~

Canonical presentation service is `fresh-rotation-web.service` on loopback
port 8877. Source has been deployed into
`/home/coin_screener_v4_0_0_rc1_1/presentation/current`, but the FastAPI
process has not been restarted. Therefore the new `/account` and
`/api/v2/account/performance` routes remain 404 until operator-authorized
service restart.

No service restart or scheduler change was performed in this tranche.

## 42. A5 Account UI final activation acceptance

Operator restart completed for the canonical presentation service.

~~~text
canonical service = fresh-rotation-web.service
canonical port = 8877
service state = active

/health = HTTP 200
/ = HTTP 200
/performance = HTTP 200
/account = HTTP 200
/api/v2/performance = HTTP 200
/api/v2/account/performance = HTTP 200

Account API status = FRESH
decision_authority = NONE
execution_effect = NONE
FINAL_STATUS = PASS_P6_A5_ACCOUNT_UI
~~~

The restart did not regress the existing root or Signal Performance surfaces.
The deployment receipt is now `ACTIVE_ACCEPTANCE_PASS`.

## 43. Account Performance V1.1 — closed-trade and fiat cash-out correction

Account Performance no longer filters realized trade results by the current
market price of the traded asset.

~~~text
selection = USDT symbols with SELL fills inside current daily / weekly / monthly report windows
current price < $1 = still eligible for realized trade PnL when a closed trade exists
current price threshold = context only, not PnL admission
~~~

This prevents real closed trades on low-priced assets from disappearing from
daily, weekly, or monthly realized results.

Fiat crypto-sell cash-out is also collected separately through:

~~~text
GET /sapi/v1/fiat/payments
transactionType = 1  # sell
~~~

Successful fiat sells are classified as external cash-out / WD-equivalent and
are never treated as trading loss. Crypto withdrawals and fiat sells remain
separate source families but are combined in the operator-facing total cash-out.

Schema: `SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V1@1.1.0`.

## 44. Account Performance V1.1 deployment

~~~text
PR = 698
DEPLOY_SHA = c0c89bfda96c637f5502edbd56b2f9ac84033274
source/runtime parity = 3/3 PASS
runtime focused tests = 10/10 PASS
Account UI = HTTP 200
Account API = HTTP 200
Health = HTTP 200
service restart = NO
scheduler change = NO
live private USER_DATA run = PENDING_OPERATOR
~~~

Deployment receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_P6_ACCOUNT_PERFORMANCE_V1_1-c0c89bfd-20261003T031408Z/
deploy.receipt.json
~~~


## 45. Account Performance V1.1 empty Fiat Payments compatibility

Live USER_DATA acceptance exposed a Binance Fiat Payments empty-history shape
that did not match the documented non-empty response assumption used by the
first V1.1 parser.

Observed failure:

~~~text
status = FAIL_ACCOUNT_PERFORMANCE_V1
error = FIAT_PAYMENTS_DATA_NOT_LIST
~~~

Repair contract:

~~~text
data = null AND total = 0
=> valid empty fiat-payment history

any other non-list data shape
=> FAIL CLOSED with shape-only diagnostic
=> no private row values included in the diagnostic
~~~

Deployment:

~~~text
DEPLOY_SHA = a4875a891108f6968c7153472c696985e157c05d
source/runtime parity = 1/1 PASS
runtime focused tests = 8/8 PASS
service restart = NO
scheduler change = NO
live root acceptance = PENDING
~~~

Receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_P6_ACCOUNT_PERFORMANCE_V1_1_EMPTY_FIAT-a4875a89-20261003T034253Z/
deploy.receipt.json
~~~


## Account Performance V2 incremental daily-ledger tracking — 2026-10-04

A new tracked implementation plan is now frozen for replacing routine 29-day
Account Performance replay with incremental forward accounting while preserving
Binance-source auditability:

```text
docs/P6_ACCOUNT_PERFORMANCE_V2_INCREMENTAL_DAILY_LEDGER_PLAN.md
```

Key contract:

```text
normal path:
  new Binance events only
  -> persistent local ledger/accounting state
  -> daily WIB primitives
  -> weekly/monthly local aggregation

current NAV:
  bounded frequent refresh

nightly:
  bounded reconciliation

full 29-day replay:
  mismatch recovery / manual audit only
```

The tracked work is split into P0–P7, maximum 20 minutes per step. Every step
must update the tracking document immediately after PASS with exact commit SHA,
tests/evidence, completion time, runtime receipt when applicable, and unchanged
BS/READY/BE execution authority. No later step may implicitly stand in for a
missing earlier-step documentation update.

This checkpoint is planning/tracking only. It does not itself alter Account
Performance runtime behavior.


## Account Performance V2 — P0 audit/design freeze — 2026-10-04

P0 for `SPOT_V4_BINANCE_ACCOUNT_PERFORMANCE_V2` is complete at the design/baseline level and remains read-only.

Key frozen facts:

- current V1 still rebuilds an aligned 29-day A2/A3.1/A3.2 evidence window on each operator refresh;
- the accepted artifact sequence shows an observed ~93-second report-end-to-final-artifact span, with A3.2 accounting for most of that span;
- current A3.2 has 103 candidate symbols in the accepted baseline and uses a 40-symbol per-run batch;
- Binance `myTrades` remains symbol-scoped and supports `fromId` continuation;
- Binance Daily Account Snapshot has current IP weight 2400 and is forbidden from the V2 hot path;
- V2 forward ingestion prefers Spot User Data Stream account/order events and keeps incremental REST cursor recovery mandatory;
- no Account, BS, READY, PAPER, Telegram, BE, scheduler, service or LIVE-order behavior changed in P0.

The detailed schema, freshness thresholds, request budgets, parity baseline and bounded implementation touch-set are canonical in:

`docs/P6_ACCOUNT_PERFORMANCE_V2_INCREMENTAL_DAILY_LEDGER_PLAN.md`.

P0 does not authorize P1 until its exact implementation SHA is recorded in the tracking document and PR progress comment.


## Account Performance V2 — P1 SQLite/bootstrap source checkpoint — 2026-10-04

P1 adds the persistent local storage foundation only. It does not make V2 authoritative and does not call Binance.

New storage authority:

```text
trade_events
cashflow_events
inventory_state
nav_snapshots
sync_state
daily_summary
bootstrap_runs
```

Key correctness properties:

- trade insert + per-symbol cursor update are atomic;
- exact duplicates are idempotent, conflicting duplicates fail closed;
- schema newer than supported fails closed;
- bootstrap is idempotent for identical accepted evidence and fails on same-cutoff evidence drift;
- bootstrap never deletes forward events and never regresses a newer cursor;
- secret-like fields are rejected before persistence;
- P1 imports already-accepted evidence only; P2/P3 own new ingestion and P4/P5 own new accounting/aggregation behavior.

No runtime/service/scheduler behavior is changed by the source checkpoint.


## Account Performance V2 — P1 final acceptance — 2026-10-04

P1 SQLite/bootstrap foundation is accepted at exact source SHA:

`767e5d067529110ec96087239f815cc85dc9005b`

Acceptance:

```text
focused tests = 10/10 PASS
existing Account Intelligence regression = 47/47 PASS
real accepted V1 bootstrap = 522 trade events + 1 cashflow event
second bootstrap = ALREADY_APPLIED
trade duplicate groups = 0
cashflow duplicate groups = 0
inventory seeds = 22
daily seeds = 7
DB mode = 0600
parent mode = 0700
secret scan = PASS
canonical V2 runtime state created = NO
```

This is a source/storage acceptance only. Incremental Binance REST ingestion remains P2, User Data Stream remains P3, WAC/accounting remains P4, daily rollover remains P5, and runtime scheduler/UI cutover remains P6/P7.


## Account Performance V2 — P2 final acceptance — 2026-10-04

P2 incremental REST ingestion is accepted at exact source SHA:

\`91a14b2e5fa9e7e12cc50516f40f96b89d28f4ff\`

Acceptance:

\`\`\`text
P1+P2 focused tests = 18/18 PASS
existing Account Intelligence regression = 47/47 PASS
real accepted V1 cursor seed count = 50
normal no-change requests = 10
normal no-change rows received = 0
normal no-change rows inserted = 0
historical replay = NO
Daily Account Snapshot = NOT USED
duplicate page = zero duplicate economics
restart from committed fromId = PASS
cashflow overlap dedupe = PASS
failed cashflow batch checkpoint advance = NO
canonical V2 runtime state = NOT CREATED
\`\`\`

P2 remains source/read-only only. User Data Stream belongs to P3, WAC/accounting
to P4, daily rollover to P5, and scheduler/UI/production cutover to P6/P7.


## Account Performance V2 — P3 User Data Stream source checkpoint — 2026-10-04

P3 adds read-only Spot User Data Stream ingestion and persistent gap recovery.

\`\`\`text
WebSocket API subscription
-> execution/account event evidence
-> executionReport TRADE -> same trade ledger identity as REST
-> disconnect/termination -> persisted recovery_required
-> bounded P2 GAP_RECOVERY batches
-> cashflow REST recovery
-> clear recovery_required only after completion
\`\`\`

SQLite schema is advanced to \`2.1.0\` / user_version \`2\` with a deduped
\`stream_events\` evidence table. P3 does not make WebSocket events the WAC/PnL
authority and does not mutate BS, READY, PAPER, Telegram, BE, or live orders.


## Account Performance V2 — P3 final acceptance — 2026-10-04

P3 User Data Stream + gap recovery is accepted at exact source SHA:

\`f7c2c845e7dae62e4dbe88c0a398ec6899b157d9\`

Acceptance:

\`\`\`text
P1+P2+P3 focused tests = 25/25 PASS
existing Account Intelligence regression = 47/47 PASS
schema migration 2.0.0 -> 2.1.0 = PASS
executionReport TRADE persistence = PASS
unknown/manual forward symbol capture = PASS
stream/account event dedupe = PASS
termination -> persisted recovery = PASS
real V1 cursor recovery = 50 cursors in 20+20+10 batches
canonical V2 runtime state = NOT CREATED
runtime websocket package install = NO
\`\`\`

P3 remains read-only source acceptance only. P4 owns persistent WAC/accounting.


## Account Performance V2 — P4 final acceptance — 2026-10-04

P4 persistent WAC accounting is accepted at:

\`fc2c770f73bd7037dc960439a8e1880d317ed8d7\`

Key behavior:

\`\`\`text
BUY  -> inventory quantity/carrying cost update
SELL -> WAC cost removal + realized_pnl_events
base fee  -> adjusts received/disposed base
quote fee -> adjusts cost/proceeds
third fee -> FAIL CLOSED
cashflow  -> never trading PnL
\`\`\`

Bootstrap now seeds \`accounting_cursor\` for all 50 accepted trade symbols. The
22 V1 inventory seeds retain carrying cost and last-applied trade identity.
First P4 no-change accounting cycle applied zero historical fills and created
zero realized-PnL rows.

Validation: 33/33 P1-P4 focused PASS, 47/47 existing Account Intelligence
regression PASS, and frozen V1 WAC/fee parity fixtures PASS.

No runtime accounting authority was activated.


## Account Performance V2 — P5 final acceptance — 2026-10-04

P5 Daily WIB summary/rollover is accepted at exact source SHA:

\`54c4f2fb7fdb784c076406e5d2388eb0b2a5243f\`

Behavior:

\`\`\`text
current WIB day -> PROVISIONAL
prior WIB days  -> FINAL
midnight rollover -> no cursor reset
inventory/WAC -> carried forward unchanged
daily trading PnL -> local realized_pnl_events
fees -> local trade_events
external cashflow -> separate from trading PnL
weekly/monthly -> still P6
\`\`\`

Frozen V1 evidence parity produced 7 expected daily rows, 7 V2 rows, zero
primitive mismatches and zero extra rows. Cursor and inventory state remained
unchanged through refresh and rollover.

P5 remains source/local-state acceptance only; no scheduler/runtime authority was enabled.


## Account Performance V2 — P6 blocked checkpoint — 2026-10-04

Source head \`4fddc11f61d0643813cc04d02a9839a1e5ef9680\` implements local
weekly/monthly aggregation, NAV freshness, gated V2 Web read model and shadow
scheduler definitions. Validation is 95/95 PASS, but P6 is **not accepted**.

Blockers are (a) missing raw fiat cash-out event provenance in V2 bootstrap and
(b) privileged live NAV benchmark/shadow activation unavailable through current
SentinelX sudo policy. V1 remains the Web default. No runtime/service/timer or
trading authority changed.


## Account Performance V2 — P6 NAV benchmark + parity tolerance checkpoint

Validated operator benchmark:

\`\`\`text
NAV_BENCH_MS=2462.990
A2_STATUS=PASS
VALUATION_COMPLETE=True
HISTORY_INGESTION_ENABLED=False
\`\`\`

NAV benchmark blocker is closed. P6 historical additive-period acceptance uses
an explicit absolute tolerance of \`1E-24 USDT\`; this only evaluates parity and
does not round persisted or displayed accounting values.

The only remaining acceptance blocker is raw fiat-payment event provenance for
V1 cash-out parity.


## Account Performance V2 — P6 fiat provenance source checkpoint

Fiat cash-out source support is implemented through exact head
\`7db0a0a429f173430e8d12b3b0dda637459ff833\`.

Operator evidence matched V1 exactly:

\`\`\`text
weekly = 57.29150544 USDT
MTD    = 20.29150544 USDT
2026-09-29 WIB = 37.0 USDT
2026-10-02 WIB = 20.29150544 USDT
\`\`\`

V2 now supports incremental fiat-sell ingestion and idempotent sanitized
historical provenance import. Raw order numbers are not persisted. Full
focused/account/web regression is 99/99 PASS.

P6 remains blocked only because the sanitized provenance file is root:root 0600
and is not readable by SentinelX for exact-row import/parity acceptance.


## Account Performance V2 — P6 final acceptance — 2026-10-05

P6 weekly/monthly aggregation, NAV freshness, gated Web read model and scheduler
integration source are accepted at:

\`e31d03bad344a9d2e3dfe51e80100e74ac2993fc\`

Acceptance evidence:

\`\`\`text
full P1-P6 + Account/Web regression = 100/100 PASS
P6 integration = 8/8 PASS
systemd-analyze verify = PASS
NAV benchmark = 2462.990 ms
NAV valuation complete = true
NAV history ingestion = false
weekly/monthly Binance history query = none
fiat weekly parity = 57.29150544 USDT
fiat MTD parity = 20.29150544 USDT
numeric acceptance tolerance = 1E-24 USDT
observed max trading-period residual = 2E-26 USDT
\`\`\`

V2 Account Web serving remains gated OFF by default and V1 remains the current
default source. Service/timer runtime installation is deferred to P7 exact-SHA
deployment and rollback validation.


## P7 opening-basis production guard — 2026-10-05

Exact source SHA: `be5e4565b52513d18012c538bc7ceb8a2e247091`.

The V2 accounting runtime now persists an explicit `OPENING_BASIS_REQUIRED_POSITIVE_CURRENT_QTY` block when an accounting-cursor symbol has positive current economic quantity but no trusted inventory/carrying-cost seed. The guard is checked before new fills and cannot be cleared by a later BUY/SELL. Known opening-basis blocks remain visible as excluded accounting scope but do not request automatic full replay.

Canonical acceptance: 1 persistent guard seeded, 27 zero-current cursor-only symbols left unblocked, 0 unexpected blocks, nightly reconciliation PASS, and an isolated future-BUY proof preserved the cursor/inventory/block with no realized event. Full regression: 109/109 PASS. Production Web/timers remain OFF pending root cutover.


## Account Performance V2 — P7 production acceptance — 2026-10-05

Account Performance V2 is active in production at exact deployment SHA
`bd30faee84ba416bd2ebf9e648923591f23f6477`.

Final runtime state: Web V2 read model FRESH; 3-minute incremental refresh
timer enabled/active; nightly bounded reconciliation timer enabled/active;
reconciliation PASS; one known opening-basis exclusion; zero unexpected
accounting blocks; no full replay required or executed.

Rollback was exercised successfully back to the prior V1 presentation release
and production was then recut over to the same exact V2 SHA. Account
Intelligence remains presentation/read-only authority with no BS, READY, PAPER,
Telegram, BE or live-order mutation.
