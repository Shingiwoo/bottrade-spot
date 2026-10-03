# Spot V4 — P6 A3.2 Account Trade/Fill Ledger V1

Status: COMPLETE / FINAL LIVE ACCEPTANCE PASS
Date: 2026-10-03
Parent: docs/BINANCE_READ_ONLY_ACCOUNT_INTELLIGENCE_V1.md

## Scope

P6 A3.2 is the read-only Spot trade/fill ingestion tranche for Account
Intelligence.

The explicit name **P6 A3.2 Account Trade/Fill Ledger** is mandatory because
the project already has a separate research component named **A3.2 Expected
Move**.

A3.2 Account Trade/Fill Ledger ingests actual Binance Spot fills. It does not:

- place/cancel orders;
- transfer/withdraw funds;
- compute realized PnL or cost basis;
- mutate BS / READY / PAPER / Telegram / BE / LIVE behavior.

Realized accounting remains owned by P6 A4.

## Official Binance contract rechecked

Current Binance Spot documentation requires `symbol` for account trade history
(`GET /api/v3/myTrades` / WebSocket `myTrades`).

Current constraints frozen into V1:

- `symbol` is mandatory;
- default result is the most recent trades;
- `limit` maximum is 1000;
- `startTime` + `endTime` windows cannot exceed 24 hours;
- request weight without `orderId` is 20;
- daily account snapshot supports SPOT, a query range below 30 days, and only
  the most recent one-month history.

Therefore V1 must not brute-force every Binance symbol.

## Bounded symbol discovery

Candidate symbols are discovered from finite account evidence:

1. A2 current economic Spot/Flexible-Earn assets and valuation paths.
2. A3.1 cashflow event assets.
3. Binance SPOT daily account snapshots inside the bounded window.
4. Current account-wide open-order symbols.
5. Symbols already present in the incremental A3.2 ledger.
6. Explicit operator `--symbol` seeds.

For asset-derived discovery, default quote scope is:

```text
USDT
```

Additional quote assets can be supplied explicitly using `--quote-asset`.

Hard limits:

```text
MAX_DISCOVERED_SYMBOLS = 200
MAX_SYMBOLS_PER_RUN     = 40
MAX_TRADE_REQUESTS      = 80
LOOKBACK_MAX            = 29 days
```

The symbol budget prevents the Account Intelligence reader from becoming an
exchange-wide scanner.

## myTrades retrieval strategy

For each candidate symbol:

```text
recent myTrades probe
limit=1000
        |
        +-- response <1000 rows
        |      => complete available history for that symbol probe
        |      => filter requested window locally
        |
        +-- 1000 rows and earliest row <= requested start
        |   and latest row <= requested end
        |      => requested window proven covered
        |
        +-- otherwise
               => bounded <=24h window reads
               => recursively split saturated windows
               => hard request-budget limit
```

A one-minute window that still returns 1000 rows fails closed rather than
silently truncating history.

## Coverage semantics

V1 distinguishes two claims:

```text
candidate_symbol_trade_history_complete
account_wide_trade_history_complete
```

The first may be true after all candidate symbols are fully queried.

The second remains **false in V1** because Binance myTrades is per-symbol and a
bounded discovery process cannot prove that it found every historical symbol.

Explicit limitations are persisted:

- an intraday round-trip may leave no balance in a daily snapshot;
- a delisted symbol may not be present in current exchange info;
- a non-default quote pair may be missed unless explicitly seeded or visible in
  current open orders;
- full account-wide trade history therefore cannot be claimed yet.

A4 must not treat V1 as complete account-wide realized-PnL evidence unless
symbol coverage is independently completed.

## Fill identity

Immutable event identity:

```text
SPOT_TRADE:<symbol>:<trade_id>
```

Same identity + same normalized content:

```text
dedupe / idempotent
```

Same identity + conflicting normalized content:

```text
EVENT_ID_CONFLICT
=> FAIL CLOSED
```

Normalized fill fields include:

- symbol;
- base/quote asset when known;
- trade id;
- order id / order-list id;
- BUY / SELL;
- price;
- base quantity;
- quote quantity;
- commission + commission asset;
- maker/best-match flags;
- Binance epoch-ms timestamp normalized to UTC + Asia/Jakarta.

## Fees and realized PnL

Commission is preserved at fill level exactly as Binance reports it.

A3.2 intentionally writes:

```text
realized_pnl = null
realized_pnl_method = DEFERRED_TO_P6_A4_ACCOUNTING_RECONCILIATION
```

No FIFO/average-cost/other cost-basis rule is inferred here.

## Dependency contract

Every live run requires:

```text
A1 strict read-only permission = PASS
A2 current account artifact    = PASS_A2_CURRENT_SPOT_AND_FLEXIBLE_EARN_NAV
A3.1 cashflow artifact         = PASS_A3_1_CASHFLOW_LEDGER
```

A1 is rechecked live before history ingestion.

## Privacy boundary

The runtime artifact may contain:

- traded symbols;
- fill quantities;
- fill prices;
- fees;
- order/trade identifiers.

These details remain runtime-private and are not copied into Git documentation.

Canonical artifact:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_binance_account_trade_fill_ledger_v1/latest.json
```

Terminal output prints counts/status/coverage only.

## Safety boundary

```text
decision_authority = NONE
execution_effect   = NONE

ORDER_CREATE    = FORBIDDEN
ORDER_CANCEL    = FORBIDDEN
TRANSFER_CREATE = FORBIDDEN
WITHDRAW_CREATE = FORBIDDEN

READY/PAPER/Telegram/BE/LIVE mutation = NONE
realized PnL computation              = false
```

## Source validation

Initial source validation:

```text
focused tests       = 11/11 PASS
py_compile          = PASS
root wrapper syntax = PASS
git diff --check    = PASS
```

## Live gate

After exact-SHA deployment, run:

```bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_trade_fill_ledger_v1.sh --lookback-days 29
```

Target:

```text
status=PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER
FINAL_STATUS=PASS_P6_A3_2_ACCOUNT_TRADE_FILL_LEDGER
```

A4 Accounting Reconciliation must not begin until the first live A3.2 artifact
is reviewed, especially:

- candidate-symbol count;
- fill count;
- candidate-symbol coverage;
- request budget;
- explicit coverage limitations.


## First live-run finding — 2026-10-03

The first production query failed before any `myTrades` call with:

```text
SYMBOL_BUDGET_EXCEEDED:103>40
```

This was a local V1 budget failure, not a Binance permission or endpoint
failure.

The 40-symbol cap was incorrectly applied to the **discovered universe**.
For an account with long-lived/dust historical holdings, the bounded daily
snapshot evidence can legitimately discover more than 40 candidate pairs.

Repair contract:

```text
discovered universe hard cap = 200
per-run query batch           = 40
myTrades request cap/run      = 80
window                        = frozen across partial resume
```

A partial run writes:

```text
status = PARTIAL_A3_2_SYMBOL_BACKLOG
completed_symbols
remaining_symbols
```

The next invocation resumes the same frozen window and skips already-completed
symbols. A new moving 29-day window starts only after completion or explicit
`--reset-progress`.

`candidate_symbol_trade_history_complete` becomes true only when the backlog
is zero. `account_wide_trade_history_complete` remains false by design.


## Backlog repair exact-SHA runtime cutover — 2026-10-03

```text
PR = 663
DEPLOY_SHA = 98cacb56885c2b42ca0f874866ab30c4d645fbac
previous live error = SYMBOL_BUDGET_EXCEEDED:103>40

source/runtime parity = 3/3 PASS
focused tests = 13/13 PASS
runtime py_compile = PASS
root wrapper syntax = PASS
root wrapper mode = 0755
service restart = NO
scheduler change = NO

live root rerun = PENDING_OPERATOR
P6 A4 = BLOCKED
```

Runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_P6_A3_2_SYMBOL_BACKLOG_FIX-98cacb56-20261002T231911Z/
deploy.receipt.json
```

Expected first repaired live result may be either:

```text
PARTIAL_A3_2_SYMBOL_BACKLOG
```

or, if the discovered universe fits in one batch:

```text
PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER
```

For PARTIAL, rerun the same wrapper. The runner reuses the frozen original
window and skips completed symbols. Do not use `--reset-progress` while
closing the current backlog.


## Final live acceptance — 2026-10-03

```text
FINAL_STATUS=PASS_P6_A3_2_ACCOUNT_TRADE_FILL_LEDGER
candidate symbols = 103
completed = 103
remaining = 0
candidate_symbol_trade_history_complete = true
account_wide_trade_history_complete = false
fills = 516
buy fills = 233
sell fills = 283
event identity uniqueness = 516/516 PASS
mutation safety = PASS
```

The account-wide flag remains false by design because Binance `myTrades` is
symbol-scoped and bounded discovery cannot prove every historical symbol ever
used by the account.

Functional runtime SHA:

```text
98cacb56885c2b42ca0f874866ab30c4d645fbac
```

Final acceptance receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/audits/
SPOT_V4_P6_A3_2_FINAL_ACCEPTANCE-20261003T000232Z/
final_acceptance.receipt.json
```

Next Account Intelligence tranche:

```text
P6 A4 Accounting Reconciliation
```

A4 must not infer realized PnL until opening cost basis and non-trade asset
flows are reconciled.
