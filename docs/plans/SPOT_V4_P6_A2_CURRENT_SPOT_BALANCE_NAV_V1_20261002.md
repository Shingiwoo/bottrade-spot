# Spot V4 — P6 A2 Current Binance Spot Balance/NAV V1

Status: **SOURCE READY / LIVE SNAPSHOT PENDING EXACT-SHA DEPLOY**
Date: **2026-10-02**
Parent: `docs/BINANCE_READ_ONLY_ACCOUNT_INTELLIGENCE_V1.md`

## 1. Scope

P6 A2 answers only:

```text
what assets are currently held in Binance Spot?
what is free USDT available cash?
what USDT is locked?
what is the current marked Spot NAV in USDT?
is valuation complete?
```

It does not ingest history and cannot mutate Binance.

## 2. Hard prerequisite

Every A2 live run re-checks A1 directly against Binance:

```text
GET /sapi/v1/account/apiRestrictions
```

A2 does not rely only on a stale prior A1 artifact. If the API key later gains
a forbidden permission, the run fails before account balances are read:

```text
FAIL_A2_A1_PERMISSION_RECHECK
balance_ingestion_enabled = false
```

Current accepted operator key fingerprint:

```text
85e4ba0b444d
```

The fingerprint is identification only; no secret value is emitted.

## 3. Binance endpoints

Official Binance Spot documentation was rechecked on 2026-10-02.

A2 uses:

```text
GET /api/v3/time
GET /sapi/v1/account/apiRestrictions   signed USER_DATA
GET /api/v3/account                    signed USER_DATA
GET /api/v3/ticker/price               public market data
```

Current official semantics:

```text
GET /api/v3/account
IP weight = 20
omitZeroBalances=true supported
source = Memory => Database

GET /api/v3/ticker/price
all symbols when symbol(s) omitted
IP weight = 4
source = Memory
```

No order, cancel, transfer, withdrawal, deposit-history, trade-history, or
open-order endpoint is added.

## 4. Balance parsing

A2 requires:

```text
accountType = SPOT
balances = array
asset unique
free >= 0
locked >= 0
decimal finite
```

Zero-total assets are omitted from the normalized current snapshot.

The following account fields are descriptive account capabilities and are not
API-key permissions:

```text
canTrade
canDeposit
canWithdraw
```

In particular:

```text
account canWithdraw=true
!=
API key enableWithdrawals=true
```

The A1 key-permission contract remains authoritative for mutation safety.

## 5. USDT valuation

Canonical quote currency:

```text
USDT
```

Valuation path order:

```text
1. USDT asset
   -> price 1.0

2. ASSETUSDT ticker exists
   -> direct mark

3. ASSETBTC and BTCUSDT exist
   -> BTC bridge

4. otherwise
   -> UNVALUED
```

NAV is the sum of valued current Spot balances.

If any nonzero asset cannot be valued:

```text
status = PARTIAL_A2_CURRENT_SPOT_BALANCE_NAV
valuation_complete = false
unvalued_assets = [...]
```

The system must not label that NAV as complete.

## 6. Snapshot output

Minimum output:

```text
model
schema_version
evaluated_at
credential fingerprint
permission recheck

account_scope = BINANCE_SPOT
account_type
account capabilities
permissions
account update time

available_cash_usdt
locked_usdt
nav_usdt
asset_count
valuation_complete
unvalued_assets

per asset:
asset
free
locked
total
valuation_status
valuation_path
valuation_price_usdt
value_usdt
```

Amounts remain decimal strings to avoid binary floating-point drift.

## 7. Safety boundary

```text
decision_authority = NONE
execution_effect = NONE

ORDER_CREATE = FORBIDDEN
ORDER_CANCEL = FORBIDDEN
TRANSFER = FORBIDDEN
WITHDRAW = FORBIDDEN

history_ingestion_enabled = false

READY mutation = false
PAPER mutation = false
Telegram mutation = false
BE mutation = false
LIVE order change = false
```

Account Intelligence balance facts are observational. They cannot relabel a BS
signal or cause an execution.

## 8. Source files

```text
screener_v33/spot_v4/binance_account_current_snapshot_v1.py
scripts/spot_v4_binance_account_current_snapshot_v1.py
tests/test_spot_v4_binance_account_current_snapshot_v1.py
ops/run_spot_v4_binance_account_current_snapshot_v1.sh
```

## 9. Validation

```text
focused tests = 10 / 10 PASS
py_compile = PASS
git diff --check = PASS
```

Covered cases include:

```text
zero-balance filtering
duplicate balance rejection
non-SPOT rejection
decimal price parsing
USDT direct valuation
BTC bridge valuation
unvalued partial NAV
A1 permission drift block
secret-safe output
account capability vs API-key permission separation
```

## 10. Live acceptance gate

After exact-SHA deployment, root/operator must source:

```text
/data/binance/account-intelligence.env
```

and run the A2 snapshot runner.

Full acceptance requires:

```text
A1 live recheck = PASS
accountType = SPOT
snapshot parse = PASS
valuation_complete = true

status = PASS_A2_CURRENT_SPOT_BALANCE_NAV
```

If valuation is partial, A2 remains operationally incomplete until the
unvalued asset path is resolved. A3 history ingestion does not begin from an
unreviewed partial A2 snapshot.


## 11. Operator live-run command

After exact-SHA runtime deployment:

```bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_current_snapshot_v1.sh
```

The wrapper sources only:

```text
/data/binance/account-intelligence.env
```

for the process lifetime, unsets credential variables afterward, and writes the
sanitized current snapshot to:

```text
/home/coin_screener_v4_0_0_rc1_1/research/
spot_v4_binance_account_current_snapshot_v1/latest.json
```

No credential value is written to the snapshot.


## 12. Governance impact note

```text
INDIRECTLY_AFFECTED:
- future P6 A3 historical ledger may consume accepted A2 account identity/current balance evidence
- future Account UI may display accepted A2 snapshot fields

CURRENT AUTHORITY CHANGE:
NONE
```


## 13. Exact-SHA runtime cutover — 2026-10-02

```text
FINAL_STATUS =
PASS_P6_A2_SOURCE_EXACT_SHA_CUTOVER_LIVE_SNAPSHOT_PENDING_ROOT

DEPLOY_SHA =
fd52096e8f54ca2955553c034acced7fd7091f59

source parity = 3 / 3 PASS
focused tests = 10 / 10 PASS
runtime py_compile = PASS
root wrapper bash syntax = PASS

service restart = NO
scheduler change = NO
history ingestion = DISABLED
ORDER/CANCEL/TRANSFER/WITHDRAW = FORBIDDEN
```

Runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_P6_A2_CURRENT_SPOT_NAV-fd52096e-20261002T112640Z/
deploy.receipt.json
```

A2 live acceptance is pending only because the canonical credential remains
root-owned mode 0600. The next command is:

```bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_current_snapshot_v1.sh
```

A3 must not start until the live A2 output is reviewed.


## 14. Live partial snapshot forensic — 2026-10-02

The first live A2 run completed the account read but correctly returned PARTIAL:

```text
evaluated_at = 2026-10-02T12:50:44.145376Z
status = PARTIAL_A2_CURRENT_SPOT_BALANCE_NAV

raw nonzero account rows = 22
available_cash_usdt = 242.13414666
locked_usdt = 0
currently valued subtotal = 508.6244506267783

unvalued rows = 17
```

All 17 unvalued symbols shared the `LD*` shape:

```text
LDAPE
LDBNB
LDDOGE
LDETH
LDLUNA
LDLUNC
LDNEAR
LDPENDLE
LDQI
LDTRX
LDUSDC
LDUSDT
LDUSTC
LDWLFI
LDXLM
LDXRP
LDZEC
```

The existing A2 price-only model was therefore incomplete for this real account.

The repair does **not** assume that stripping `LD` is always valid. Current
official Binance Simple Earn documentation exposes the read-only signed endpoint:

```text
GET /sapi/v1/simple-earn/flexible/position
IP weight = 150
page size max = 100
response fields include:
  asset
  totalAmount
  productId
  canRedeem
  collateralAmount
```

A2 schema `1.1.0` now uses that endpoint as the authoritative underlying
position source.

Receipt classification is fail-closed:

```text
LD-prefixed Spot row
AND no real Spot USDT/BTC mark
AND matching Simple Earn underlying asset exists
→ SIMPLE_EARN_FLEXIBLE_RECEIPT
→ exclude receipt from Spot economic NAV
→ value Binance Simple Earn underlying totalAmount instead
```

If no matching Simple Earn position exists, the LD row remains unvalued and A2
stays PARTIAL. A real market asset such as `LDO` is not classified as a receipt
when its Spot market mark exists.

The output is separated into:

```text
spot_nav_usdt
flexible_earn_nav_usdt
account_nav_usdt
available_cash_usdt

spot.balances
simple_earn_flexible.positions
ld_receipt_reconciliation.receipts
```

This prevents:

```text
LD receipt + Earn position double-count
heuristic LD prefix stripping
Earn balance being mistaken for tradeable Spot cash
```

Validation:

```text
schema = 1.1.0
focused tests = 11/11 PASS
py_compile = PASS
wrapper bash syntax = PASS
git diff --check = PASS
```

A3 remains blocked until the repaired live A2 snapshot is rerun and reviewed.


## 15. A2 v1.1 exact-SHA runtime closeout — 2026-10-02

```text
FINAL_STATUS =
PASS_P6_A2_LD_SIMPLE_EARN_RECON_SOURCE_CUTOVER_LIVE_RERUN_PENDING_ROOT

DEPLOY_SHA =
6221a0bf2c9e9accc5356fba4cfd51546da43c72

schema = 1.1.0
source parity = 3/3 PASS
focused tests = 11/11 PASS
runtime py_compile = PASS
root wrapper bash syntax = PASS

service restart = NO
scheduler change = NO
history ingestion = DISABLED
ORDER/CANCEL/TRANSFER/WITHDRAW = FORBIDDEN
```

Runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_P6_A2_LD_EARN_RECON-6221a0bf-20261002T130352Z/
deploy.receipt.json
```

The live repaired snapshot remains pending the existing root wrapper. A3 remains
blocked until the resulting LD receipt reconciliation and combined NAV are
reviewed.
