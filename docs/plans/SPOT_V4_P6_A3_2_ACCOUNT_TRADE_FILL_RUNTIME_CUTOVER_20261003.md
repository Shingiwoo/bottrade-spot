# P6 A3.2 Account Trade/Fill Ledger — Runtime Cutover

Date: 2026-10-03
Status: EXACT-SHA DEPLOYED / LIVE ROOT ACCEPTANCE PENDING

## Identity

```text
MODEL=SPOT_V4_BINANCE_ACCOUNT_TRADE_FILL_LEDGER_V1
SCHEMA=1.0.0
PR=661
DEPLOY_SHA=d52f8d0659320cd4a366f8358af3d65ef634e17b
```

This component is **P6 A3.2 Account Trade/Fill Ledger**, not the unrelated
research component named **A3.2 Expected Move**.

## Runtime cutover validation

```text
source/runtime parity = 3/3 PASS
focused tests         = 11/11 PASS
runtime py_compile    = PASS
root wrapper syntax   = PASS
root wrapper mode     = 0755

service restart       = NO
scheduler change      = NO
```

Runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_P6_A3_2_ACCOUNT_TRADE_FILL-d52f8d06-20261002T224407Z/
deploy.receipt.json
```

## Safety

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

## Bounded retrieval limits

```text
max candidate symbols = 40
max myTrades requests = 80
max lookback          = 29 days
default derived quote = USDT
```

V1 does not claim account-wide trade-history completeness.

## Live acceptance gate

Run only the read-only root wrapper:

```bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_trade_fill_ledger_v1.sh --lookback-days 29
```

Expected terminal target:

```text
status=PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER
FINAL_STATUS=PASS_P6_A3_2_ACCOUNT_TRADE_FILL_LEDGER
```

The runtime artifact remains private:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_binance_account_trade_fill_ledger_v1/latest.json
```

Do not copy symbols, fill prices, fill quantities, fees, order IDs or trade IDs
from the live artifact into Git.

P6 A4 Accounting Reconciliation remains blocked until the first live A3.2
artifact is reviewed.
