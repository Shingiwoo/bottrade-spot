# Spot V4 — P6 A1 Binance Account Intelligence Security Gate V1

Status: **SOURCE READY / CREDENTIAL CONNECTION NOT YET ACCEPTED**
Date: **2026-10-02**
Parent design: `docs/BINANCE_READ_ONLY_ACCOUNT_INTELLIGENCE_V1.md`

## 1. Scope

P6 begins with A1 only:

```text
backend credential contract
+
signed USER_DATA permission verification
+
strict fail-closed read-only acceptance
```

No balance, trade-history, deposit, withdrawal, transfer, or accounting
ingestion is permitted until A1 returns:

```text
PASS_A1_READ_ONLY_CONNECTION
```

## 2. Current official Binance contract checked

Current Binance Wallet REST documentation exposes:

```text
GET /sapi/v1/account/apiRestrictions
security = USER_DATA / SIGNED
IP weight = 1
```

The documented permission response includes:

```text
ipRestrict
enableReading
enableWithdrawals
enableInternalTransfer
enableMargin
enableFutures
permitsUniversalTransfer
enableVanillaOptions
enableFixApiTrade
enableFixReadOnly
enableSpotAndMarginTrading
enablePortfolioMarginTrading
```

SIGNED requests require timestamp and signature. A1 V1 supports HMAC-SHA256
credentials only and uses a bounded `recvWindow=5000`.

## 3. Strict permission policy

Required:

```text
enableReading = true
```

Must be false:

```text
enableWithdrawals
enableInternalTransfer
enableMargin
enableFutures
permitsUniversalTransfer
enableVanillaOptions
enableFixApiTrade
enableSpotAndMarginTrading
enablePortfolioMarginTrading
```

Allowed true:

```text
enableReading
enableFixReadOnly
```

A future/unknown boolean field that looks permission-like and is true fails
closed:

```text
UNKNOWN_TRUE_PERMISSION:<field>
```

IP restriction is strongly recommended. In A1 V1:

```text
ipRestrict=false
→ warning
→ not sufficient by itself to fail the read-only permission proof
```

This keeps permission safety and network hardening as distinct controls while
still surfacing missing IP restriction explicitly.

## 4. Narrow client boundary

The A1 client has exactly two request capabilities:

```text
GET /api/v3/time
GET /sapi/v1/account/apiRestrictions
```

There are no generic mutation helpers and no methods for:

```text
POST order
DELETE order
transfer
withdrawal
balance history
trade history
deposit history
withdrawal history
```

The permission endpoint must pass before A2 can read current balances.

## 5. Secret contract

Environment variable names:

```text
BINANCE_ACCOUNT_INTELLIGENCE_API_KEY
BINANCE_ACCOUNT_INTELLIGENCE_SECRET_KEY
BINANCE_ACCOUNT_INTELLIGENCE_AUTH_SCHEME=HMAC_SHA256
```

Planned secret file:

```text
/data/binance/account-intelligence.env
owner = root:root
mode  = 0600
```

The installer:

```text
ops/install_spot_v4_binance_account_intelligence_key_v1.sh
```

reads API key and secret with terminal echo disabled. Values are never printed,
committed, included in JSON output, telemetry, or receipts.

Safe output contains only:

```text
configured boolean
auth scheme
12-character SHA256 API-key fingerprint
permission booleans
warnings/failures
```

The API secret is never fingerprinted or returned.

## 6. Current validation before merge

```text
focused tests = 8 / 8 PASS
py_compile = PASS
bash -n installer = PASS

config-only dry run:
status = A1_NOT_CONFIGURED
credential_pair_complete = false
secret_value_exposed = false
permission_contract = NOT_RUN
```

This is the expected state before the operator creates a dedicated Binance
read-only key.

## 7. Safety boundary

```text
decision_authority = NONE
execution_effect = NONE

ORDER_CREATE = FORBIDDEN
ORDER_CANCEL = FORBIDDEN
TRANSFER = FORBIDDEN
WITHDRAW = FORBIDDEN

balance_ingestion_enabled = false
history_ingestion_enabled = false

READY mutation = false
PAPER mutation = false
Telegram mutation = false
BE mutation = false
LIVE order change = false
```

## 8. Acceptance states

```text
A1_NOT_CONFIGURED
A1_CONFIGURED_UNVERIFIED
A1_CONFIGURATION_INVALID
FAIL_A1_CONNECTION_VERIFICATION
FAIL_A1_PERMISSION_CONTRACT
PASS_A1_READ_ONLY_CONNECTION
```

Only the final state permits work to proceed to A2 current-balance ingestion.

## 9. Implementation files

```text
screener_v33/spot_v4/binance_account_intelligence_security_v1.py
scripts/spot_v4_binance_account_intelligence_security_v1.py
ops/install_spot_v4_binance_account_intelligence_key_v1.sh
tests/test_spot_v4_binance_account_intelligence_security_v1.py
```

## 10. Next gate

After exact-SHA source deployment:

```text
1. runtime config-only check must remain secret-safe
2. operator installs a dedicated Binance API key with read-only permissions
3. live apiRestrictions verification must PASS
4. only then P6 A2 current balance / NAV work may begin
```


## 11. Governance evidence note

```text
RESEARCH_EVIDENCE:
official Binance permission endpoint semantics rechecked 2026-10-02
focused tests = 8 / 8 PASS
config-only runtime state = A1_NOT_CONFIGURED
A2 balance/history ingestion = BLOCKED UNTIL LIVE A1 PASS
```

This note exists to keep the security-gate evidence explicit in both the PR
manifest and the durable implementation document.


## 12. Exact-SHA runtime closeout

```text
FINAL_STATUS =
PASS_P6_A1_SOURCE_EXACT_SHA_CUTOVER_CREDENTIAL_PENDING

DEPLOY_SHA =
e380bc0d6fc9ea7aa27070540416a53cbfc57557

DEPLOYED_AT =
2026-10-02T09:18:55Z

source parity = 3 / 3 PASS
focused tests = 8 / 8 PASS
runtime py_compile = PASS
installer bash syntax = PASS
service restart = NO
scheduler change = NO
```

Runtime config-only acceptance:

```text
status = A1_NOT_CONFIGURED

api_key_configured = false
secret_key_configured = false
credential_pair_complete = false
secret_value_exposed = false

permission_contract = NOT_RUN

balance_ingestion_enabled = false
history_ingestion_enabled = false

ORDER_CREATE = FORBIDDEN
ORDER_CANCEL = FORBIDDEN
TRANSFER = FORBIDDEN
WITHDRAW = FORBIDDEN
```

This is the correct pre-credential state. A2 remains blocked.

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_P6_A1_ACCOUNT_SECURITY_V1-e380bc0d-20261002T091855Z/
deploy.receipt.json
```

## 13. Operator gate before A2

A dedicated Binance API key must be created with reading enabled and all
write/trade/transfer/withdrawal permissions disabled.

The root-only installation command is:

```bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/install_spot_v4_binance_account_intelligence_key_v1.sh
```

The installer prompts interactively with echo disabled, writes only to the
root-owned mode-0600 secret file, and immediately runs the live
`apiRestrictions` verifier.

Required final result:

```text
FINAL_STATUS=PASS_BINANCE_ACCOUNT_INTELLIGENCE_A1_READ_ONLY_CONNECTION
```

A2 current balance/NAV ingestion remains forbidden until that exact PASS state.


## 14. Canonical secret-path normalization — 2026-10-02

The operator moved the dedicated Account Intelligence credential from the
temporary A1 path into the existing Binance secret zone:

```text
OLD = /etc/bottrade-spot/spot-v4-account-intelligence.env
NEW = /data/binance/account-intelligence.env
```

Migration acceptance reported by the operator:

```text
MOVE_STATUS = PASS
OLD_PATH_EXISTS = NO
NEW_PATH_EXISTS = YES
mode = 0600
uid = 0
gid = 0
size = 260 bytes
```

This normalization keeps Binance credentials under one host secret boundary
without sharing BE execution credentials:

```text
/data/binance/binance-api.md
= BE credential store

/data/binance/account-intelligence.env
= dedicated Account Intelligence read-only credential
```

The A1 installer must not chmod/chown or recreate the existing
`/data/binance` directory. It may only create/replace
`account-intelligence.env` as root:root mode 0600.

Live permission acceptance remains a separate gate. The move itself does not
prove the new key is read-only.


## 15. Canonical secret-path runtime cutover closeout

```text
FINAL_STATUS = PASS_P6_A1_CANONICAL_SECRET_PATH_CUTOVER

DEPLOY_SHA =
435d8586b08f8e87b0ac82037fce9236414e7144

runtime installer =
/home/coin_screener_v4_0_0_rc1_1/app/ops/
install_spot_v4_binance_account_intelligence_key_v1.sh

runtime installer SHA256 =
536d0963120271d15fab12d3bd068003b76fac218044e35b587950036b68ff15

canonical secret =
/data/binance/account-intelligence.env

legacy /etc path in installer = NO

focused tests = 9/9 PASS
installer bash syntax = PASS
service restart = NO
scheduler change = NO
credential value read/logged during cutover = NO
```

Runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_P6_A1_SECRET_PATH-435d8586-20261002T104745Z/
deploy.receipt.json
```

The operator-moved mode-0600 credential is intentionally not readable by the
SentinelX runtime user. Live permission verification therefore remains an
explicit root/operator step. P6 A2 stays blocked until
`PASS_A1_READ_ONLY_CONNECTION`.
