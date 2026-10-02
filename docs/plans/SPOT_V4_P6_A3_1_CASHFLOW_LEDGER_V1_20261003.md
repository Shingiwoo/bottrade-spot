# Spot V4 — P6 A3.1 Binance Cashflow Ledger V1

Status: COMPLETE / LIVE ACCEPTANCE PASS
Date: 2026-10-03
Parent: docs/BINANCE_READ_ONLY_ACCOUNT_INTELLIGENCE_V1.md

## Scope

A3.1 is a bounded read-only historical cashflow tranche. It ingests:

- account-wide deposit history;
- account-wide withdrawal history;
- Spot-adjacent universal/internal transfer history.

It intentionally does not ingest Spot fills/trades yet because Binance Spot
trade history is queried per symbol. Full-symbol trade backfill is a separate
A3.2 problem and must not be implemented as an unbounded sweep of the exchange.

## Official Binance sources rechecked

A3.1 uses signed USER_DATA GET endpoints only:

- GET /sapi/v1/account/apiRestrictions
- GET /sapi/v1/capital/deposit/hisrec
- GET /sapi/v1/capital/withdraw/history
- GET /sapi/v1/asset/transfer

Current documented constraints frozen into V1:

- deposit and withdrawal query windows must be less than 90 days;
- deposit/withdraw page size max 1000;
- universal transfer history supports only the last 6 months;
- transfer history requires a transfer type and page size max 100;
- the read endpoint is distinct from POST /sapi/v1/asset/transfer;
- A3.1 never implements the POST mutation endpoint.

## Permission gate

Every A3.1 run re-checks A1 before any history read.

If a forbidden API-key permission appears:

FAIL_A3_1_A1_PERMISSION_RECHECK

and history ingestion stops.

## Event identity

Normalized primary keys:

DEPOSIT:<Binance deposit id>
WITHDRAWAL:<Binance withdrawal id>
INTERNAL_TRANSFER:<tranId>:<transfer type>

Duplicate events with identical payloads collapse idempotently.

The same event id with conflicting normalized content is a hard error:

EVENT_ID_CONFLICT

This prevents silent historical rewrites.

## External versus internal flow

Deposits and withdrawals are classified:

flow_scope = EXTERNAL

Spot-adjacent universal transfers are classified:

flow_scope = INTERNAL
effective_for_external_flow = false

Therefore a Spot→Funding or Funding→Spot transfer is not a trading gain/loss
and not an external deposit/withdrawal.

No realized PnL is computed in A3.1.

## Withdrawal time caution

Deposit insertTime and universal-transfer timestamp are epoch milliseconds and
are normalized to UTC + Asia/Jakarta.

The current Binance withdrawal response documents applyTime/completeTime as
strings without an explicit timezone contract on the endpoint page. A3.1
therefore preserves those source strings and sets:

time_basis = BINANCE_STRING_TIME_TZ_UNSPECIFIED
event_time_wib = null

until a verified timezone rule is frozen in A4.

## Current transfer coverage

A3.1 queries only current documented universal transfer types crossing the
Spot MAIN wallet boundary, including Spot↔Futures, Spot↔Margin,
Spot↔Funding, Spot↔Options, and Spot↔Portfolio Margin.

Non-Spot-to-non-Spot transfers are intentionally excluded because they do not
change Spot capital.

## Incremental/idempotent storage

The runner reads the existing ledger artifact, merges new events by immutable
event id, and writes the normalized union.

This permits repeated bounded window reads without duplicated events.

Default run:

lookback_days = 30

Allowed one-run range:

1..89 days

Older external cashflow can be backfilled by explicit non-overlapping windows.
Universal-transfer API history remains limited by Binance to its documented
six-month support horizon.

## Privacy boundary

The runtime artifact may contain account cashflow amounts and asset names.
Those values are runtime-private and must not be copied into Git documentation.

Canonical artifact:

/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_binance_account_cashflow_ledger_v1/latest.json

## Safety boundary

decision_authority = NONE
execution_effect = NONE

ORDER_CREATE = FORBIDDEN
ORDER_CANCEL = FORBIDDEN
TRANSFER_CREATE = FORBIDDEN
WITHDRAW_CREATE = FORBIDDEN

trade_history_ingestion_enabled = false

READY/PAPER/Telegram/BE/LIVE mutation = NONE

## Validation

focused tests = 10/10 PASS
py_compile = PASS
root wrapper bash syntax = PASS
git diff --check = PASS

## Live gate

After exact-SHA runtime deployment:

sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_cashflow_ledger_v1.sh --lookback-days 30

The output summary prints only counts/coverage/status; detailed cashflow rows
remain in the protected JSON artifact.

A3.2 trade/fill ingestion does not begin until A3.1 live behavior is reviewed.


## Exact-SHA runtime cutover — 2026-10-03

FINAL_STATUS:
PASS_P6_A3_1_SOURCE_EXACT_SHA_CUTOVER_LIVE_QUERY_PENDING_ROOT

DEPLOY_SHA:
b9f7ca80b43fee8210bbff2f1d9192ef1b86ead4

Validation:
- source/runtime parity: 3/3 PASS
- focused tests: 10/10 PASS
- runtime py_compile: PASS
- root wrapper bash syntax: PASS
- service restart: NO
- scheduler change: NO

Runtime receipt:

/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_P6_A3_1_CASHFLOW_LEDGER-b9f7ca80-20261002T210708Z/
deploy.receipt.json

Live A3.1 history read remains pending the explicit root wrapper because the
canonical credential is root-owned mode 0600.

A3.2 Spot fill/trade ingestion remains NOT STARTED.


## Live acceptance defect found — 2026-10-03

The first bounded live root run returned:

```text
status=FAIL_A3_1_CASHFLOW_LEDGER
error=TRANSFER_ROWS_NOT_LIST
FINAL_STATUS=FAIL_P6_A3_1_CASHFLOW_LEDGER
```

Diagnosis:

- A1 permission recheck completed before the failure.
- deposit/withdraw history did not surface as the failing contract.
- the failure occurred while decoding `GET /sapi/v1/asset/transfer`.
- V1 checked `rows` before interpreting `total`, so an empty response represented
  as `total=0` with `rows=null` or omitted was rejected.
- Official Binance documentation still defines `rows` as an array and `total`
  as an integer. The compatibility repair therefore accepts a missing/null
  `rows` only when `total == 0`; every other non-list shape remains fail-closed.

A3.2 remains NOT STARTED until the repaired A3.1 live root run passes.


## Empty-transfer compatibility runtime cutover — 2026-10-03

```text
DEPLOY_SHA=b7f6eb79bc1977febfa64064c6fc8b6824849ee9
PR=656
SOURCE_RUNTIME_PARITY=3/3 PASS
RUNTIME_FOCUSED_TESTS=13/13 PASS
RUNTIME_PY_COMPILE=PASS
ROOT_WRAPPER_SYNTAX=PASS
SERVICE_RESTART=NO
SCHEDULER_CHANGE=NO
LIVE_ROOT_RERUN=PENDING_OPERATOR
A3_2=NOT_STARTED
```

Runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_P6_A3_1_EMPTY_TRANSFER_ROWS-b7f6eb79-20261002T215602Z/
deploy.receipt.json
```

Next gate remains the same bounded live read:

```bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_cashflow_ledger_v1.sh --lookback-days 30
```

Do not begin A3.2 until this rerun is reviewed and A3.1 reaches
`PASS_A3_1_CASHFLOW_LEDGER`.


## Final live acceptance — 2026-10-03

The repaired bounded 30-day live run completed successfully:

```text
status=PASS_A3_1_CASHFLOW_LEDGER
FINAL_STATUS=PASS_P6_A3_1_CASHFLOW_LEDGER
event_count=1
deposits=0
withdrawals=0
internal_transfers=1
FUNDING_MAIN=1
```

Post-run artifact checks:

```text
ARTIFACT_STATUS=PASS
UNIQUE_EVENT_IDS=1
SOURCE_COUNT_RECONCILIATION=PASS
PERMISSION_RECHECK=PASS
INTERNAL_TRANSFER_CLASSIFICATION=PASS
TRADE_HISTORY_INGESTION_DISABLED=PASS
```

The internal transfer remains classified as `flow_scope=INTERNAL` and
`effective_for_external_flow=false`; it does not count as trading profit or
external cash flow.

No account amount, balance, NAV, or live holding list is recorded in Git.

Final A3.1 verdict:

```text
P6_A3_1=COMPLETE
LIVE_ACCEPTANCE=PASS
```

The next account-intelligence tranche must be named explicitly:

```text
P6 A3.2 Account Trade/Fill Ledger
```

to avoid confusion with the pre-existing research component named
`A3.2 Expected Move`.
