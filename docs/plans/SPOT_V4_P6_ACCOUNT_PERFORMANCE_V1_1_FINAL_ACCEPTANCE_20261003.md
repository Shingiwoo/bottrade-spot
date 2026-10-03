# Spot V4 P6 Account Performance V1.1 — Final Acceptance

Date: 2026-10-03
Status: FINAL PASS

## Runtime acceptance

~~~text
artifact_status = PASS_ACCOUNT_PERFORMANCE_V1
schema = 1.1.0
result_scope = COMPLETE_FOR_REPORT_SELL_SYMBOLS
report_symbols = 22
included_symbols = 22
blocked_symbols = 0

/account = HTTP 200
/api/v2/account/performance = HTTP 200
API status = FRESH
~~~

## Corrected semantics

- Closed trade realized PnL is not filtered by current asset price.
- Low-priced assets are included when a closed trade exists in the report period and cost basis is provable.
- Deposit remains external capital in, not trading profit.
- Crypto withdrawal remains external capital out, not trading loss.
- Successful Binance Fiat sell is cash-out / WD-equivalent, not trading loss.
- Internal transfer is not external deposit/withdrawal.

## Period acceptance

Daily, weekly, and monthly realized-trading scopes are complete with no blocked sold symbols.

The daily period now contains the closed-trade loss that was omitted by the old sub-$1 admission filter.

The monthly period contains one successful Binance Fiat cash-out. Week-to-date contains two.

Private account amounts and symbol-level fill details are intentionally omitted from Git documentation.

## Deployment

~~~text
Account Performance V1.1 deploy SHA:
c0c89bfda96c637f5502edbd56b2f9ac84033274

Empty-history compatibility deploy SHA:
a4875a891108f6968c7153472c696985e157c05d

runtime tests = 8/8 PASS
source/runtime parity = 1/1 PASS
service restart = NO
scheduler change = NO
decision_authority = NONE
execution_effect = NONE
~~~

Runtime receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_P6_ACCOUNT_PERFORMANCE_V1_1_EMPTY_FIAT-a4875a89-20261003T034253Z/
deploy.receipt.json

status = ACTIVE_ACCEPTANCE_PASS
final_acceptance = PASS_ACCOUNT_PERFORMANCE_V1_1
~~~
