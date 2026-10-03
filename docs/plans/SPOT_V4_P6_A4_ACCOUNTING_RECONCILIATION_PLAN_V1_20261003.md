# Spot V4 — P6 A4 Accounting Reconciliation Plan V1

Status: A4.1 DEPLOYED / LIVE ROOT ACCEPTANCE PENDING
Date: 2026-10-03

## Identity

This phase is explicitly named:

~~~text
P6 A4 Accounting Reconciliation
~~~

It is unrelated to historical/research components elsewhere in the repository
that also use the label A4.

Upstream Account Intelligence gates:

~~~text
P6 A1 Security/Permission           COMPLETE
P6 A2 Current Spot+Flexible NAV     COMPLETE / LIVE PASS
P6 A3.1 Historical Cashflow Ledger COMPLETE / LIVE PASS
P6 A3.2 Account Trade/Fill Ledger  COMPLETE / LIVE PASS
P6 A4 Accounting Reconciliation    THIS PHASE
~~~

## Objective

Freeze accounting semantics and verify:

~~~text
trade/fill ledger
+
cashflow ledger
+
current Spot/Flexible holdings
+
opening inventory/basis
+
non-trade asset flows
        ↓
period reconciliation
        ↓
realized result only where evidence is complete
~~~

A4 has no decision or execution authority.

## Current Binance reference semantics

Binance Spot exposes two different reference concepts which must not be
silently mixed:

1. Spot Wallet PNL uses account-value change adjusted for transfers/deposits.
2. Pair Trade Analysis uses period buy/sell aggregates and explicitly excludes
   deposits, withdrawals and transfers.

Those are useful reference views, but P6 accounting must keep:

~~~text
EXTERNAL_FLOW_ADJUSTED_ACCOUNT_RESULT
!=
FILL_BASED_REALIZED_TRADING_RESULT
~~~

Binance Trade Analysis is reference-only and is not adopted as an
accounting-grade opening-cost-basis substitute.

## Internal cost-basis rule

For managerial/performance accounting, not tax reporting:

~~~text
method = MOVING_WEIGHTED_AVERAGE_COST
quote currency = USDT for current cohort
~~~

The method is applied only after an asset has a known opening quantity and known
opening carrying cost.

If opening cost is unknown:

~~~text
REALIZED_PNL_STATUS = BLOCKED_OPENING_COST_BASIS_UNKNOWN
~~~

A4 must never assign zero cost to unknown opening inventory.

## Fill fee treatment

For a BUY fill:

~~~text
base received = qty - base-asset commission
quote cost    = quote_qty + quote-asset commission
~~~

For a SELL fill:

~~~text
base disposed = qty + base-asset commission
net proceeds  = quote_qty - quote-asset commission
~~~

Third-asset commission requires an explicit fee-valuation method and provenance.
It must not be silently converted using current price.

## A4 preflight from final A3.2 cohort

Window:

~~~text
2026-09-03T23:42:53.491Z
→
2026-10-02T23:42:53.491Z
~~~

Aggregate evidence:

~~~text
candidate symbols        = 103
symbols with fills       = 50
fills                    = 516
quote-asset count        = 1
all fill quotes USDT     = YES

commission in base       = 232 fills
commission in quote      = 282 fills
third-asset commission   = 0 fills

external deposit events  = 0
external withdraw events = 0
~~~

Diagnostic reconstruction from current economic holdings minus known trade
quantity changes produced:

~~~text
opening quantity near zero = 2 assets
opening quantity positive  = 9 assets
opening quantity negative  = 39 assets
~~~

This is a high-severity data-completeness finding.

The negative reconstructed opening quantities prove that A2+A3.1+A3.2 are not
yet sufficient to claim full realized PnL. Likely missing categories include
opening inventory and non-trade asset movements/rewards.

No nominal account amounts or symbol-level private holdings are recorded here.

## A4.0 — reconciliation gate

First implementation must be evidence-only.

Per base asset classify:

~~~text
SELF_CONTAINED_ZERO_OPENING
OPENING_QUANTITY_PRESENT_COST_UNKNOWN
UNRECONCILED_NEGATIVE_OPENING_RESIDUAL
NONTRADE_FLOW_REQUIRED
THIRD_ASSET_FEE_VALUATION_REQUIRED
RECONCILED_READY_FOR_COST_BASIS
~~~

Output must include completeness status:

~~~text
COMPLETE
PARTIAL
UNAVAILABLE
REQUIRES_EXTERNAL_VERIFICATION
~~~

Unknown data is never inferred as fact.

## A4.1 — missing-flow / opening-basis evidence

Before full realized PnL, inspect bounded read-only evidence for:

- historical Spot balance snapshots near the period boundary;
- Simple Earn Flexible subscription history;
- Simple Earn Flexible redemption history;
- Simple Earn Flexible reward history;
- older per-symbol Spot fills needed to establish opening cost basis;
- any other documented non-trade quantity source that materially explains the
  reconciliation residual.

Current Binance Simple Earn documentation continues to expose read-only
Flexible subscription/redemption/reward history endpoints.

No subscribe/redeem/mutation endpoint is authorized.

## Acceptance gates

A4 may calculate realized PnL for an asset only if:

~~~text
opening quantity known
AND
opening carrying cost known
AND
in-window trade fills complete for the bounded symbol
AND
relevant non-trade quantity flows reconciled
AND
fee treatment complete
~~~

Otherwise:

~~~text
realized_pnl = null
status = explicit blocked/incomplete reason
~~~

## Non-goals

A4 must not:

- alter BS selection;
- create READY;
- change PAPER lifecycle;
- change Telegram;
- place/cancel orders;
- transfer/withdraw funds;
- create tax-accounting claims;
- use a monthly profit target to encourage more trading.

## Next implementation step

Implement **P6 A4.0 Reconciliation Gate V1** against the current private
A2/A3.1/A3.2 artifacts.

A4.0 should produce reconciliation statuses and aggregate evidence first.
Do not implement a full realized-PnL number until opening-basis completeness is
proven.


## A4.0 source checkpoint — 2026-10-03

Implemented model:

~~~text
SPOT_V4_BINANCE_ACCOUNT_ACCOUNTING_RECONCILIATION_GATE_V1
schema = 1.0.0
~~~

The A4.0 gate consumes only the already-accepted private runtime artifacts:

~~~text
A2 current economic Spot + Flexible holdings
A3.1 cashflow ledger
A3.2 account trade/fill ledger
~~~

No Binance mutation endpoint is called.

Mechanical reconciliation:

~~~text
reconstructed_opening_residual_quantity
=
current_economic_quantity
- known_trade_base_delta
- known_account_scope_cashflow_delta
~~~

Classification:

~~~text
SELF_CONTAINED_ZERO_OPENING
OPENING_QUANTITY_PRESENT_COST_UNKNOWN
UNRECONCILED_NEGATIVE_OPENING_RESIDUAL
THIRD_ASSET_FEE_VALUATION_REQUIRED
~~~

Every A4.0 asset remains:

~~~text
realized_pnl_ready = false
realized_pnl = null
~~~

until A4.1 establishes explicit non-trade-flow coverage and opening carrying
cost where required.

Source validation:

~~~text
focused tests = 9/9 PASS
py_compile = PASS
wrapper syntax = PASS
git diff --check = PASS

live-input predeploy dry-run:
status = PASS_A4_0_ACCOUNTING_RECONCILIATION_GATE
overall_completeness = PARTIAL
realized_pnl_ready = false
asset_count_with_fills = 50
fill_count = 516
base-fee fills = 232
quote-fee fills = 282
third-fee fills = 0
zero-opening diagnostic = 2
positive opening/basis unknown = 9
negative residual = 39
~~~

No account nominal quantities, prices, order IDs, trade IDs, balances or NAV
values are copied into Git.


## A4.0 exact-SHA runtime acceptance — 2026-10-03

~~~text
PR = 666
DEPLOY_SHA = f8d32e237c4398e2d0537833ce1b03366843bb30

source/runtime parity = 3/3 PASS
focused tests = 9/9 PASS
runtime py_compile = PASS
wrapper syntax = PASS
service restart = NO
scheduler change = NO

FINAL_STATUS = PASS_P6_A4_0_RECONCILIATION_GATE
artifact integrity = PASS
~~~

Live gate result:

~~~text
asset_count_with_fills = 50
fill_count = 516
SELF_CONTAINED_ZERO_OPENING = 2
OPENING_QUANTITY_PRESENT_COST_UNKNOWN = 9
UNRECONCILED_NEGATIVE_OPENING_RESIDUAL = 39
nontrade_flow_coverage = UNAVAILABLE
overall_completeness = PARTIAL
realized_pnl_ready_asset_count = 0
realized_pnl_ready = false
~~~

The PASS means the reconciliation gate executed successfully and classified all
known evidence gaps. It does **not** mean realized accounting is complete.

Final acceptance receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/audits/
SPOT_V4_P6_A4_0_RECONCILIATION_GATE-20261003T001138Z/
final_acceptance.receipt.json
~~~

Next exact tranche:

~~~text
P6 A4.1 Opening Basis + Non-Trade Flow Evidence
~~~

A4.1 must remain read-only and bounded. It should ingest/verify Simple Earn
Flexible subscription/redemption/reward history and older per-symbol fills only
where needed to explain opening residuals and establish carrying cost.


## A4.1 source + runtime cutover — 2026-10-03

Implementation:

~~~text
PR = 668
DEPLOY_SHA = 62e9106ad77f9c912cd6face5b35936effa9d2fc
model = SPOT_V4_BINANCE_ACCOUNT_OPENING_BASIS_EVIDENCE_V1@1.0.0
focused tests = 6/6 PASS
source/runtime parity = 3/3 PASS
runtime py_compile = PASS
wrapper syntax = PASS
service restart = NO
scheduler change = NO
~~~

A4.1 uses bounded read-only evidence:

~~~text
older Spot myTrades recent probe:
  max target symbols = 60
  max trade requests = 60
  limit per symbol = 1000

Simple Earn Flexible history:
  subscriptionRecord
  redemptionRecord
  rewardsRecord
  size = 100
  max pages per endpoint = 20
~~~

Accounting semantics:

~~~text
subscription/redemption = provenance-only internal Spot<->Flexible movement
reward                  = potential economic quantity inflow
older Spot fills         = primary opening-inventory / carrying-cost evidence
~~~

No realized PnL is authorized by A4.1. Every asset remains fail-closed until
opening basis and non-trade evidence are reconciled.

Live root run is pending because the canonical credential env is root-only and
SentinelX sudo allowlist rejected the wrapper.

Deployment receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_P6_A4_1_OPENING_BASIS_EVIDENCE-62e9106a-20261003T003021Z/
deploy.receipt.json
~~~

Operator command:

~~~bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_opening_basis_evidence_v1.sh
~~~


## A4 temporal-alignment repair — 2026-10-03

Live A4.1 evidence triggered a forensic review of A4.0 source timestamps.

Observed source times:

~~~text
A2 evaluated_at     = 2026-10-02T20:33:35.903047Z
A3.1 window end     = 2026-10-02T22:17:37.131000Z
A3.2 window end     = 2026-10-02T23:42:53.491000Z
~~~

Therefore the earlier A4.0 residuals were not accounting-grade: holdings were
captured more than three hours before the end of the trade window.

Repair PR #670 / deploy SHA:

~~~text
bafd13ee9d6df990afc15baafefc991e7a0fc271
~~~

A4.0 schema is now `1.1.0` and enforces:

~~~text
abs(A2 evaluated_at - A3.2 window end) <= 5 minutes
A3.1 coverage must enclose A3.2 window
A3.1 events are filtered strictly to A3.2 window
~~~

The stale cohort now correctly fails:

~~~text
TEMPORAL_ALIGNMENT_A2_A3_2_EXCEEDED:-11357588ms>300000ms
~~~

This invalidates the earlier 39-negative-residual count as an accounting
conclusion. It remains historical diagnostic evidence only.

To prevent recurrence, PR #671 adds a root-only aligned refresh wrapper at
exact SHA:

~~~text
09c471589c3cace2ed4d312305e92e960db0c54d
~~~

Flow:

~~~text
A2 current snapshot
-> freeze A2 evaluated_at
-> A3.1 exact 29-day window
-> A3.2 reset/resume exact same 29-day window
-> A4.0 temporal gate
-> A4.1 opening-basis evidence
~~~

Runtime validation:

~~~text
A4.0 focused tests = 12/12 PASS
aligned refresh focused tests = 5/5 PASS
aligned refresh source/runtime parity = 1/1 PASS
service restart = NO
scheduler change = NO
~~~

Aligned refresh receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_P6_A4_ALIGNED_REFRESH-09c47158-20261003T004212Z/
deploy.receipt.json
~~~


## Aligned cohort live acceptance — 2026-10-03

The canonical aligned refresh completed successfully.

~~~text
A2/A3.2 temporal alignment = 0 ms
A3.1 covers A3.2 window = YES
A3.2 candidate-symbol coverage = 103/103
A3.2 fill event identity = 516/516 unique
A4.0 = PASS
A4.1 = PASS
~~~

Aligned A4.0 classifications:

~~~text
SELF_CONTAINED_ZERO_OPENING = 3
OPENING_QUANTITY_PRESENT_COST_UNKNOWN = 8
UNRECONCILED_NEGATIVE_OPENING_RESIDUAL = 39
~~~

Aligned A4.1 evidence:

~~~text
target assets = 47
older trade events = 236
NO_PREWINDOW_TRADE_EVIDENCE = 36
PRIOR_OR_NONTRADE_INVENTORY_STILL_REQUIRED = 1
TRADE_DERIVED_BASIS_AVAILABLE_NONTRADE_PROOF_PENDING = 10
~~~

Strict A4.2 diagnostic:

~~~text
trade-derived basis candidates = 10
quantity reconciled = 0
trade-basis residual mismatch = 10
realized-PnL-ready assets = 0
~~~

Therefore the next tranche is **P6 A4.2 Reconciliation Root-Cause Forensic**.
Do not compute realized PnL yet.

Acceptance receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/audits/
SPOT_V4_P6_A4_ALIGNED_COHORT_ACCEPTANCE-20261003T004845Z/
final_acceptance.receipt.json
~~~


## A4.1.1 deterministic fromId prefix repair — 2026-10-03

Current Binance `myTrades` semantics distinguish an unconditioned recent-trade
query from a `fromId` query. The previous A4.1 implementation incorrectly
treated a recent probe with fewer than 1000 rows as proof of historical
completeness.

Repair:

~~~text
PR = 674
DEPLOY_SHA = 7236180deba83ab7da8ec76b7e1441ec9b760838
schema = 1.1.0
focused tests = 9/9 PASS
source/runtime parity = 2/2 PASS
runtime py_compile = PASS
wrapper syntax = PASS
service restart = NO
scheduler change = NO
~~~

New bounded algorithm:

~~~text
fromId = 0
↓
query myTrades(limit=1000)
↓
if accounting-window start reached:
    prefix coverage PASS
elif fewer than 1000 rows:
    fromId-zero prefix exhausted -> prefix coverage PASS
else:
    fromId = last_trade_id + 1
    continue
~~~

Safety budgets:

~~~text
max target symbols = 60
max trade requests = 120
max prefix pages per symbol = 10
~~~

A4.1 no longer emits the misleading `history_complete_symbol_count`.
Replacement fields:

~~~text
prefix_coverage_complete_symbol_count
prefix_coverage_incomplete_symbol_count
symbol_coverage[*].prefix_coverage_to_window_start
symbol_coverage[*].coverage_reason
~~~

This is coverage to the accounting-window boundary, not a claim that Binance
guarantees infinite-retention lifetime history.

Realized PnL remains disabled.

Deployment receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_P6_A4_1_1_PREFIX_FIX-7236180d-20261003T005819Z/
deploy.receipt.json
~~~


## P6 A4.2 alternate-pair forensic — 2026-10-03

A4.1.1 live acceptance proved deterministic prefix coverage for 47/47 target
symbols. Strict residual analysis still showed 10/10 trade-basis candidates
with residual quantity below the USDT-derived trade basis.

Public current Spot topology check:

~~~text
trade-basis candidates = 10
candidates with alternate active base pairs = 10/10
alternate active pair count = 27
candidate current quote-role pairs = 0
A3.2 default quote assets = USDT only
~~~

This makes alternate non-USDT Spot trades a higher-priority root-cause test
than adding broad non-trade history immediately.

Implementation:

~~~text
PR = 676
DEPLOY_SHA = 3612d1ad95e5fc218c0c1a4c72254e5d0270eabd
model = SPOT_V4_BINANCE_ACCOUNT_RECONCILIATION_ROOT_CAUSE_V1@1.0.0
focused tests = 3/3 PASS
source/runtime parity = 3/3 PASS
runtime py_compile = PASS
wrapper syntax = PASS
service restart = NO
scheduler change = NO
~~~

The collector enumerates currently-active alternate Spot pairs for the 10
unresolved assets, scans each from `fromId=0` through the accounting-window
end, separates pre-window versus in-window base-quantity deltas, and compares
the adjusted quantity against the A4.0 residual.

Budgets:

~~~text
max alternate symbols = 40
max trade requests = 80
max pages per symbol = 10
~~~

This phase is quantity-forensic only. Non-USDT quote cost basis is not converted
to USDT in A4.2 V1, and realized PnL remains disabled.

If quantity gaps remain after alternate-pair evidence, the next source family is
bounded non-trade flow evidence such as Asset Dividend and Dust conversion
history; those sources must remain explicit and fail-closed.

Deployment receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_P6_A4_2_ALTPAIR_FORENSIC-3612d1ad-20261003T011105Z/
deploy.receipt.json
~~~


## A4.2 four-character Spot symbol repair — 2026-10-03

The first live A4.2 run failed on:

~~~text
TradeFillLedgerError: INVALID_SYMBOL:ARBU
~~~

Binance current public exchange metadata confirms:

~~~text
symbol = ARBU
status = TRADING
baseAsset = ARB
quoteAsset = U
isSpotTradingAllowed = true
~~~

Root cause was the shared parser constraint:

~~~text
SYMBOL_RE = ^[A-Z0-9]{5,30}$
~~~

which incorrectly rejected valid four-character Spot symbols.

Repair:

~~~text
PR = 678
DEPLOY_SHA = 3b40c21fe7bf5e9d6cfc73aaa14b45d2c1041e3e
shared symbol regex = ^[A-Z0-9]{4,30}$
focused tests = 18/18 PASS
source/runtime parity = 2/2 PASS
runtime py_compile = PASS
wrapper syntax = PASS
service restart = NO
scheduler change = NO
~~~

A4.2 runner also catches `TradeFillLedgerError` and emits controlled
fail-closed output instead of an uncaught traceback.

Deployment receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_P6_A4_2_SYMBOL_VALIDATOR_FIX-3b40c21f-20261003T011704Z/
deploy.receipt.json
~~~


## A4.2 canonical Binance symbol normalization — 2026-10-03

The second live A4.2 run failed in controlled mode with:

~~~text
ERROR = INVALID_SYMBOL:REU
~~~

Current Binance Spot metadata confirms `REU` is a valid TRADING symbol with
base `RE` and quote `U`.

A full current exchangeInfo validation also showed that a fixed ASCII regex is
not a correct Binance symbol contract:

~~~text
TRADING Spot symbols = 1372
minimum symbol length = 3
maximum symbol length = 15
3-character symbols present = YES
4-character symbols present = YES
current non-ASCII alphanumeric symbols present = YES
~~~

The previous regex-based policy has therefore been replaced by bounded
Unicode-alphanumeric normalization:

~~~text
2 <= len(symbol) <= 30
AND symbol.isalnum()
~~~

Pair metadata still comes from Binance `exchangeInfo`; arbitrary separators
such as `AAA/USDT` remain invalid.

Repair:

~~~text
PR = 681
DEPLOY_SHA = b8cb20d95c415558c77e758fa3ab44cf9d12189f
current Spot universe validation = 1372/1372 PASS
focused/runtime tests = 22/22 PASS
source/runtime parity = 1/1 PASS
service restart = NO
scheduler change = NO
~~~

Regression coverage includes four-character, three-character, Unicode
alphanumeric, and invalid-separator symbols.

Deployment receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_P6_A4_2_CANONICAL_SYMBOL_FIX-b8cb20d9-20261003T013151Z/
deploy.receipt.json
~~~


## P6 A4.2.1 pre-window cashflow forensic — 2026-10-03

Live A4.2 alternate-pair forensic passed:

~~~text
alternate symbols = 27/27 complete
alternate trade events = 0
candidate assets = 10
NO_ALT_PAIR_TRADE_EVIDENCE_GAP_REMAINS = 10
~~~

Therefore alternate Spot pairs are ruled out for the current cohort.

The 10 candidates' pre-window trade history extends as far as 162.85 days
before the accounting-window start. A3.1 canonical only supplies the aligned
accounting-window cashflow, so a separate pre-window forensic is required
before interpreting the remaining quantity gap as unexplained.

Implementation:

~~~text
model = SPOT_V4_BINANCE_ACCOUNT_PREWINDOW_CASHFLOW_FORENSIC_V1@1.0.0
PR = 684
DEPLOY_SHA = ef93606a0a784070f334ae003c5a3881fa9e1b0e
focused/runtime tests = 3/3 PASS
source/runtime parity = 3/3 PASS
service restart = NO
scheduler change = NO
~~~

Coverage contract:

~~~text
requested pre-window lookback = 179 days
deposit/withdraw segment size = 89 days
universal-transfer recency cap = 180 days from run time
overall completeness = PARTIAL
~~~

Only successful deposits, completed withdrawals, and CONFIRMED Spot-adjacent
universal transfers contribute quantity deltas. Non-success events remain
evidence but contribute zero.

This stage is forensic-only; it does not mutate A3.1 canonical and does not
enable realized PnL.

Deployment receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_P6_A4_2_1_PREWINDOW_CASHFLOW-ef93606a-20261003T014345Z/
deploy.receipt.json
~~~


## P6 A4.2.2 Asset Dividend + Dust forensic — 2026-10-03

Live A4.2.1 acceptance:

~~~text
status = PASS_A4_2_1_PREWINDOW_CASHFLOW_FORENSIC
candidate assets = 10
all pre-window cashflow events = 6
candidate pre-window cashflow events = 0
NO_PREWINDOW_CASHFLOW_EVIDENCE_GAP_REMAINS = 10
realized_pnl_ready = false
~~~

The six observed universal-transfer rows were unrelated to the 10 unresolved
candidate assets, and no candidate deposit or withdrawal rows were present.

A4.2.2 therefore adds the next bounded read-only evidence sources:

~~~text
GET /sapi/v1/asset/assetDividend
GET /sapi/v1/asset/dribblet
~~~

Implementation:

~~~text
model = SPOT_V4_BINANCE_ACCOUNT_DIVIDEND_DUST_FORENSIC_V1@1.0.0
PR = 688
DEPLOY_SHA = e294b614e379b969c46701281b077a9ebad68d10
focused/runtime tests = 4/4 PASS
source/runtime parity = 3/3 PASS
service restart = NO
scheduler change = NO
~~~

Semantics are deliberately conservative:

- Asset Dividend is queried per unresolved asset in 89-day segments with
  `limit=500`.
- Dividend `direction` values are retained as source evidence but are not
  converted into quantity deltas because the current endpoint documentation
  exposes the field without defining its numeric semantics sufficiently for
  accounting use.
- Dust applies only explicit source-asset outflow:
  `fromAsset.amount`.
- Dust target-side fields are preserved but not promoted into net target
  quantity.
- Dust history is explicitly PARTIAL because the endpoint returns only the
  latest 100 records.
- Realized PnL remains disabled even when Dust evidence numerically matches a
  quantity gap.

Deployment receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/
SPOT_V4_P6_A4_2_2_DIVIDEND_DUST-e294b614-20261003T015341Z/
deploy.receipt.json
~~~


## Scope pivot — Account Performance V1

Operator priority changed after A4.2/A4.2.1 forensic work.

The goal is no longer to reconstruct every sub-$1 asset before exposing useful
account reporting. The canonical reporting path is now:

~~~text
fresh A2 NAV
+
aligned A3.1/A3.2
+
current-price >= $1 detailed trade accounting
+
deposit / withdrawal separated from trade PnL
↓
DAILY / WEEKLY / MONTHLY ACCOUNT PERFORMANCE
~~~

Coin price policy:

~~~text
current price < $1:
    exclude from detailed realized trade-PnL
    keep inside NAV

current price >= $1:
    full fromId=0 trade-history scan
    moving weighted average cost
    realized SELL-fill PnL
    fail/exclude symbol if basis cannot be proven
~~~

A4.2.2 Dividend/Dust remains available as forensic research but is
`NOT_BLOCKING_ACCOUNT_PERFORMANCE_V1`.

Implementation PR #692; deployed SHA
`e43a40f3bff688ee03492ed0f8d30b49919934d7`.
