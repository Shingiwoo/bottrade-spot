## P6 A5 ACCOUNT UI DEPLOYED — RESTART PENDING

~~~text
PR = 694
DEPLOY_SHA = babdfd7a964d1726a994a3c8540b9bea6e437aa8
source/runtime parity = 5/5 PASS
web regression = 17/17 PASS
static account page = HTTP 200
service restart = NO
~~~

New surfaces after service activation:

~~~text
/account
/api/v2/account/performance
~~~

Canonical service:

~~~text
fresh-rotation-web.service
port 8877
working directory:
/home/coin_screener_v4_0_0_rc1_1/presentation/current
~~~

The FastAPI process still has the pre-deploy route table in memory; current
pre-restart checks correctly return 404 for the new route/API.

## P6 ACCOUNT PERFORMANCE V1 DEPLOYED

Operator scope is now:

~~~text
current NAV
deposit
withdrawal / WD
daily realized trade result
weekly realized trade result
monthly realized trade result
~~~

Detailed PnL only includes symbols with current USDT price >= $1.
Sub-$1 coins remain in NAV but do not block reporting.

~~~text
PR = 692
DEPLOY_SHA = e43a40f3bff688ee03492ed0f8d30b49919934d7
tests = 5/5 PASS
source/runtime parity = 3/3 PASS
~~~

Run:

~~~bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_performance_v1.sh
~~~

The wrapper refreshes A2 + aligned A3.1/A3.2 first, then emits the performance
artifact. Deposit and withdrawal never modify trading PnL.

## P6 A4.2.2 DIVIDEND + DUST FORENSIC DEPLOYED

A4.2.1 live acceptance:

~~~text
10 candidate assets
0 candidate deposit/withdraw/transfer events
10/10 gaps remain
~~~

Next deployed stage:

~~~text
PR = 688
DEPLOY_SHA = e294b614e379b969c46701281b077a9ebad68d10
tests = 4/4 PASS
source/runtime parity = 3/3 PASS
~~~

Run:

~~~bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_dividend_dust_forensic_v1.sh
~~~

Dividend direction is evidence-only; Dust source amount is the only applied
quantity outflow. Realized PnL remains blocked.

## P6 A4.2.1 PRE-WINDOW CASHFLOW FORENSIC DEPLOYED

A4.2 alternate-pair live acceptance:

~~~text
27/27 alternate pairs complete
0 alternate trade events
10/10 gaps remain
~~~

Next deployed stage:

~~~text
PR = 684
DEPLOY_SHA = ef93606a0a784070f334ae003c5a3881fa9e1b0e
tests = 3/3 PASS
source/runtime parity = 3/3 PASS
~~~

Run:

~~~bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_prewindow_cashflow_forensic_v1.sh
~~~

This stage scans bounded pre-window deposits, withdrawals and Spot-adjacent
universal transfers. Realized PnL remains blocked.

## P6 A4.2 CANONICAL SYMBOL NORMALIZER DEPLOYED

The second live A4.2 attempt failed cleanly on valid Binance symbol `REU`.
The shared ASCII-length regex was the root cause.

~~~text
PR = 681
DEPLOY_SHA = b8cb20d95c415558c77e758fa3ab44cf9d12189f
current Spot universe = 1372/1372 validator PASS
runtime tests = 22/22 PASS
source/runtime parity = 1/1 PASS
~~~

Rerun exactly:

~~~bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_reconciliation_root_cause_v1.sh
~~~

Do not use either failed pre-fix A4.2 run as accounting evidence.

## P6 A4.2 FOUR-CHAR SYMBOL FIX DEPLOYED

The first A4.2 live run failed on valid Binance Spot symbol `ARBU` because the
shared parser required symbol length >= 5.

~~~text
PR = 678
DEPLOY_SHA = 3b40c21fe7bf5e9d6cfc73aaa14b45d2c1041e3e
runtime tests = 18/18 PASS
source/runtime parity = 2/2 PASS
~~~

Rerun:

~~~bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_reconciliation_root_cause_v1.sh
~~~

No accounting conclusion should be drawn from the failed pre-fix run.

## P6 A4.2 ALTERNATE-PAIR FORENSIC DEPLOYED

~~~text
PR = 676
DEPLOY_SHA = 3612d1ad95e5fc218c0c1a4c72254e5d0270eabd
tests = 3/3 PASS
source/runtime parity = 3/3 PASS
service restart = NO
scheduler change = NO
~~~

Root-cause rationale:

~~~text
10/10 unresolved trade-basis assets have alternate current Spot base pairs
27 alternate active pairs total
A3.2 discovery is USDT-only
~~~

Run:

~~~bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_reconciliation_root_cause_v1.sh
~~~

Inspect `forensic_status_counts` before adding broader non-trade-flow
collectors. Realized PnL remains blocked.

## P6 A4.1.1 DEPLOYED — ROOT ACCEPTANCE REQUIRED

~~~text
PR = 674
DEPLOY_SHA = 7236180deba83ab7da8ec76b7e1441ec9b760838
schema = 1.1.0
tests = 9/9 PASS
source/runtime parity = 2/2 PASS
~~~

A4.1 no longer claims `len(recent myTrades) < 1000` means historical
completeness. It now scans deterministically from `fromId=0` until the
accounting-window start or query exhaustion.

Run:

~~~bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_opening_basis_evidence_v1.sh
~~~

After the run, inspect prefix coverage and rerun strict A4.2 quantity
reconciliation. Realized PnL remains blocked until then.

## P6 A4 ALIGNED COHORT ACCEPTED — 2026-10-03

~~~text
temporal alignment = 0 ms
A3.1 covers A3.2 = YES
A3.2 = 103/103 symbols, 516/516 unique fills
A4.0 = PASS
A4.1 = PASS
~~~

But accounting remains blocked:

~~~text
A4.2 trade-basis candidates = 10
quantity reconciled = 0
trade-basis mismatch = 10
realized-PnL-ready assets = 0
~~~

Next task: P6 A4.2 Reconciliation Root-Cause Forensic. Do not emit realized PnL until that gate resolves the mismatch.

## P6 A4 TEMPORAL REPAIR — ROOT REFRESH REQUIRED

The prior A4.0/A4.1 cohort is temporally inconsistent and must not be used for
PnL reconciliation.

~~~text
A4.0 repair SHA = bafd13ee9d6df990afc15baafefc991e7a0fc271
aligned refresh SHA = 09c471589c3cace2ed4d312305e92e960db0c54d
A4.0 tests = 12/12 PASS
refresh tests = 5/5 PASS
~~~

Run exactly:

~~~bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_aligned_accounting_inputs_v1.sh
~~~

The wrapper refreshes A2/A3.1/A3.2 on one frozen timestamp, then reruns A4.0
and A4.1. Do not use the old 39-negative-residual result after this repair.

## P6 A4.1 DEPLOYED / ROOT REQUIRED — 2026-10-03

~~~text
implementation PR = 668
deploy SHA = 62e9106ad77f9c912cd6face5b35936effa9d2fc
source/runtime parity = 3/3 PASS
focused tests = 6/6 PASS
runtime compile = PASS
wrapper syntax = PASS
service restart = NO
scheduler change = NO
~~~

Live Binance acceptance has not run yet because SentinelX sudo allowlist rejected
the root wrapper. Run exactly:

~~~bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_opening_basis_evidence_v1.sh
~~~

Do not compute realized PnL until the A4.1 artifact is inspected and the next
basis-reconciliation gate explicitly authorizes it.

## P6 A4.0 FINAL — 2026-10-03

~~~text
P6 A4.0 Accounting Reconciliation Gate = COMPLETE / LIVE PASS
DEPLOY_SHA = f8d32e237c4398e2d0537833ce1b03366843bb30
source/runtime parity = 3/3 PASS
focused tests = 9/9 PASS
artifact integrity = PASS
service restart = NO
scheduler change = NO
~~~

Result is intentionally fail-closed:

~~~text
overall completeness = PARTIAL
realized PnL ready assets = 0
realized PnL claim = BLOCKED
~~~

Aggregate classifications:

~~~text
SELF_CONTAINED_ZERO_OPENING = 2
OPENING_QUANTITY_PRESENT_COST_UNKNOWN = 9
UNRECONCILED_NEGATIVE_OPENING_RESIDUAL = 39
~~~

Next exact task:

~~~text
P6 A4.1 Opening Basis + Non-Trade Flow Evidence
~~~

Do not calculate account-wide realized PnL before A4.1 resolves the missing
opening basis / non-trade quantity evidence.

## P6 A3.2 FINAL — 2026-10-03

```text
P6 A3.2 Account Trade/Fill Ledger = COMPLETE
FINAL_STATUS = PASS_P6_A3_2_ACCOUNT_TRADE_FILL_LEDGER
candidate coverage = 103/103
fills = 516
event IDs unique = 516/516
functional deploy SHA = 98cacb56885c2b42ca0f874866ab30c4d645fbac
```

`account_wide_trade_history_complete=false` remains intentional because
historical symbol discovery is bounded.

Next:

```text
P6 A4 Accounting Reconciliation
```

A4 preflight must resolve opening inventory/cost basis and non-trade asset-flow
coverage before claiming realized trading PnL.

## P6 A3.2 symbol-backlog repair deployed — 2026-10-03

First live A3.2 query failed locally with:

```text
SYMBOL_BUDGET_EXCEEDED:103>40
```

Repair is deployed at exact SHA:

```text
98cacb56885c2b42ca0f874866ab30c4d645fbac
```

Validation:

```text
source/runtime parity = 3/3 PASS
focused tests = 13/13 PASS
py_compile = PASS
wrapper syntax = PASS
service restart = NO
scheduler change = NO
```

New bounded behavior:

```text
discovered universe <= 200
query batch/run <= 40
myTrades requests/run <= 80
partial window = FROZEN
next run = RESUME remaining symbols
```

Live root rerun remains pending. P6 A4 remains blocked until A3.2 reaches
`PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER`.

## P6 A3.2 Account Trade/Fill Ledger source — 2026-10-03

A3.1 is COMPLETE. The next Account Intelligence tranche is now source-ready:

```text
P6 A3.2 Account Trade/Fill Ledger
model = SPOT_V4_BINANCE_ACCOUNT_TRADE_FILL_LEDGER_V1@1.0.0
status = SOURCE READY / LIVE ROOT RUN PENDING
focused tests = 11/11 PASS
```

Bounded discovery only; no exchange-wide brute-force:

```text
A2 account assets/valuation paths
+ A3.1 cashflow assets
+ <=29d SPOT daily account snapshots
+ current open orders
+ existing ledger
+ operator explicit symbols
        ↓
max 40 candidate symbols
        ↓
myTrades recent probe
        ↓
<=24h fallback windows only when needed
max 80 myTrades requests
```

V1 does not claim full account-wide symbol coverage. Realized PnL remains
deferred to P6 A4.

Live gate after exact-SHA deployment:

```bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_trade_fill_ledger_v1.sh --lookback-days 29
```

## P6 A3.1 final live acceptance — 2026-10-03

```text
PASS_A3_1_CASHFLOW_LEDGER
FINAL_STATUS=PASS_P6_A3_1_CASHFLOW_LEDGER
event_count=1
deposit_count=0
withdrawal_count=0
internal_transfer_count=1
artifact_integrity=PASS
permission_recheck=PASS
```

A3.1 is COMPLETE. Exact live account amounts remain runtime-private.

Naming rule for the next tranche:

```text
P6 A3.2 Account Trade/Fill Ledger
```

This name is mandatory in handoff/docs because `A3.2 Expected Move` already
exists as a separate research component.


## P6 A3.1 operator gate — 2026-10-03

A3.1 first live run failed at universal-transfer decoding with
`TRANSFER_ROWS_NOT_LIST`. Compatibility repair PR #656 is deployed at exact
SHA `b7f6eb79bc1977febfa64064c6fc8b6824849ee9`.

Validation: source/runtime parity 3/3 PASS, focused tests 13/13 PASS,
py_compile PASS, wrapper syntax PASS. No restart or scheduler change.

Remaining operator gate:

```bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_cashflow_ledger_v1.sh --lookback-days 30
```

A3.1 live artifact has now been reviewed and passes. P6 A3.2 Account Trade/Fill Ledger remains NOT STARTED.

# Spot V4 — Active Strategy Workflow & Handoff

**Status:** ACTIVE_CANONICAL_WORK_PLAN  
**Date:** 2026-09-26  
**Repository:** `Shingiwoo/bottrade-spot`  
**Purpose:** starting point for the next engineering chat/session.

New sessions must first read:

1. `README.md`;
2. `docs/canonical/PRIMARY_SYSTEM_OBJECTIVE_V1.md`;
3. `docs/canonical/SYSTEM_CONTRACT.md`;
4. `docs/plans/SPOT_V4_PRIMARY_OBJECTIVE_RESEARCH_ROADMAP_V1_20261002.md`;
5. this Active Strategy Workflow handoff;
6. the relevant SGT/research/release documents and canonical registry.

Current program priority is to make research and observation converge into measurable BS decision improvement. Every continuing research stream must map to a declared decision target and end in `PROMOTE_CANDIDATE`, `REPAIR`, `KEEP_COLLECTING_UNTIL_DECLARED_GATE`, `RETIRE`, or `CONSOLIDATE_WITH_EXISTING_RESEARCH`. Technical freshness alone is not a reason to keep a research stream indefinitely.

### P1.4 SEB manual review closeout — 2026-10-02

```text
P1.4 gate >=30 resolved6h = PASSED
frozen review resolved6h = 39

+4% 6h = 15 / 39 = 38.46%
+8% 6h = 3 / 39 = 7.69%
false attention = 24 / 39 = 61.54%

internal match = 178 / 181 = 98.34%
median external lead = 3.8516 min

VERDICT = KEEP_SHADOW_AS_ATTENTION_ONLY
BS/READY/Entry authority change = NONE
automatic promotion = NO
```

Persistence at registration is a future hypothesis only: 6/8 +4% within 6h,
but n=8 and same-cohort validation forbid promotion.

Canonical review:
`docs/plans/SPOT_V4_P1_4_SEB_MANUAL_REVIEW_20261002.md`

Next core-BS task: refresh P1.3 consumed-plan exact Binance 1m forensic against
the advanced comparison cohort.


### P1.3 consumed-plan forensic refresh — 2026-10-02

```text
exact Binance 1m rows audited = 50

PRIMARY = 12 TP1 / 12 STOP / 6 OPEN
REPEAT  = 5 TP1 / 13 STOP / 2 OPEN

holdout watermark = 2026-10-02T05:19:29.953264Z
PRIMARY independent decisive = 2 / 30
REPEAT independent decisive  = 1 / 30

HUMA holdout:
observer = OPEN
exact 1m = STOP_FIRST
first stop = 2026-10-02 07:51 UTC

policy gate = KEEP_COLLECTING
canonical retry/stop/risk mutation = NONE
```

P1.3 evidence refresh is complete and no longer blocks engineering. P1.4 manual
review is also closed. P3/R5/P4 remain forward-evidence collecting.

Next core-BS implementation phase: **P6 Account Intelligence / actual capture
attribution**, beginning read-only and preserving the BS/BE authority boundary.


### P6 A1 Account Intelligence security gate — 2026-10-02

```text
source = READY
credential connection = NOT_CONFIGURED

permission endpoint = /sapi/v1/account/apiRestrictions
permission authority = SECURITY GATE ONLY

balance/history ingestion = false
order/cancel/transfer/withdraw = FORBIDDEN

A2 must not start until:
PASS_A1_READ_ONLY_CONNECTION
```

Credential installation is a separate explicit operator action because the
secret file is root-owned 0600. No credential value belongs in Git/chat/logs.


### P6 A1 runtime closeout — 2026-10-02

```text
DEPLOY_SHA = e380bc0d6fc9ea7aa27070540416a53cbfc57557
runtime source parity = 3/3 PASS
tests = 8/8 PASS

current status = A1_NOT_CONFIGURED
live Binance permission verification = PENDING

A2 balance/NAV ingestion = BLOCKED
history ingestion = BLOCKED
ORDER/CANCEL/TRANSFER/WITHDRAW = FORBIDDEN
```

Operator root action required before P6 can continue:

`sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/install_spot_v4_binance_account_intelligence_key_v1.sh`


### P6 A1 canonical secret path — 2026-10-02

```text
/data/binance/account-intelligence.env
owner = root
mode = 0600

old /etc/bottrade-spot/spot-v4-account-intelligence.env = REMOVED
operator move = PASS
```

The Account Intelligence key remains separate from
`/data/binance/binance-api.md` used by BE. Live A1 permission verification is
still required before A2.


### P6 A1 canonical secret-path runtime closeout — 2026-10-02

```text
DEPLOY_SHA = 435d8586b08f8e87b0ac82037fce9236414e7144
/data/binance/account-intelligence.env = CANONICAL
/etc/bottrade-spot/spot-v4-account-intelligence.env = RETIRED
runtime path regression = 9/9 PASS
live read-only permission = PENDING ROOT VERIFICATION
A2 = BLOCKED
```

### P6 A2 current Spot balance/NAV — 2026-10-02

```text
A1 = PASS_A1_READ_ONLY_CONNECTION
key fingerprint = 85e4ba0b444d

A2 source = READY
live exact-SHA snapshot = PENDING

GET /api/v3/account = read only
GET /api/v3/ticker/price = public valuation
history = NOT ENABLED
execution authority = NONE
```

### P6 A2 runtime cutover — 2026-10-02

```text
DEPLOY_SHA = fd52096e8f54ca2955553c034acced7fd7091f59
A2 source/runtime = ACTIVE
live balance/NAV snapshot = PENDING ROOT RUN
A3 history = NOT STARTED
```

### P6 A2 LD / Simple Earn reconciliation — 2026-10-02

```text
first live A2 = PARTIAL
raw rows = 22
LD unvalued = 17

repair source = READY
schema = 1.1.0
Simple Earn flexible position = read-only source
LD receipt heuristic stripping = FORBIDDEN
double-count = BLOCKED
focused tests = 11/11 PASS

live repaired snapshot = PENDING
A3 = BLOCKED
```

### P6 A2 v1.1 runtime closeout — 2026-10-02

```text
DEPLOY_SHA = 6221a0bf2c9e9accc5356fba4cfd51546da43c72
schema = 1.1.0
LD receipt reconciliation = ACTIVE
Simple Earn Flexible Position read = ACTIVE
live rerun = PENDING ROOT
A3 = BLOCKED
```

### P6 A3.1 cashflow ledger — 2026-10-03

A3.1 source = READY
deposits/withdrawals = account-wide read-only
internal transfers = Spot-adjacent read-only
trade fills = deferred A3.2
idempotent event ledger = YES
account values in Git = NO
live exact-SHA run = PENDING

### P6 A3.1 runtime cutover — 2026-10-03

DEPLOY_SHA = b9f7ca80b43fee8210bbff2f1d9192ef1b86ead4
A3.1 runtime source = ACTIVE
live root history query = PASS
A3.1 final status = COMPLETE
P6 A3.2 Account Trade/Fill Ledger = NOT STARTED

### Primary-objective research roadmap audit — 2026-10-02

The current roadmap is now frozen in:

`docs/plans/SPOT_V4_PRIMARY_OBJECTIVE_RESEARCH_ROADMAP_V1_20261002.md`

Immediate order:

```text
P1.1 FAST Admission review
P1.2 consolidated FAST False-Negative 2h/6h/12h review
P1.3 consumed-plan PRIMARY STOP forensic
P1.4 SEB keep until declared >=30 resolved 6h gate

P2   A4 Strategy/Profile research integration from A3.2
P3   Expected Move / R4.1 target-depth integration
P4   R5 forward promotion + early FAST_PULLBACK repair diagnostic
P5   bounded MI capability, starting with MI-R0/MI-R1 audit/design
P6   Account Intelligence / actual capture attribution
P7   final presentation
```

Market Intelligence verdict at this checkpoint:

```text
MI_CAPABILITY_NEEDED         = YES
LEGACY_MI_STACK_REACTIVATION = NO
FULL_MI_REACTIVATION_NOW     = NO
```

The standalone `/home/market-intelligence` services remain disabled. MI should return only as a bounded read-only capability under current `bottrade-spot` ownership and exact opportunity/generation identity; the Phase-9 retired external dependency must not be restored.

For Micro Sonar / Market-Mover forward repair after PR #474/#475, read:

`docs/plans/SPOT_V4_MICRO_SONAR_FORWARD_REPAIR_HANDOFF_20260928.md`

Current repair scope R1–R6 is now deployed and runtime-verified at merge SHA `76e3a18cee697d8a8a5762a55dcd175d1cbf3692`; the old duplicate-paper R7 remains superseded by the existing FAST_STRENGTH canonical PAPER path. Deployment evidence: `docs/releases/SPOT_V4_SONAR_FORWARD_REPAIR_R1_R6_RUNTIME_CLOSEOUT_20260928.md`.

### Live UI trading decision-support implementation plan — 2026-09-30

Before changing the root Live trading UI, Candidate Detail, Sonar presentation semantics, or Top Gainer/Top Loser freshness path, read:

`docs/plans/SPOT_V4_LIVE_UI_TRADING_DECISION_SUPPORT_PLAN_20260930.md`

This is the implementation-ready handoff agreed with the operator. **Revision 2 (2026-09-30)** now defines the Live page as a horizon-aware human trading decision console: FAST ranks likely ignition/reacceleration over 15/30/60m, MEDIUM ranks multi-hour build over 2/4/8h, HOLD/FRESH covers 8/24h healthy same-day opportunities, and Rotation Review compares stalled positions against stronger new opportunities without automatic execution. It also preserves universal click-to-detail, conditional Signal/Risk sections, Sonar Current Pulse vs Recent Strong Detections, Binance-speed market movers, lazy loading, desktop/mobile reading order, human-readable Copy Detail, and <=20-minute staged implementation sessions. The redundant Live-root Observation Monitoring card / duplicate Observation CTA shown in the operator screenshot must be removed while the Observation page/navigation remains intact. It is a plan only until separately implemented, tested, deployed from exact Git SHA, runtime-verified, and documented.
**Implementation checkpoint 2026-09-30 (UI-0 / UI-1):** baseline audit selesai dari
`d0dc164762048b5dfff7e911fe819490c0be3aba`, dan source root Live sudah menghapus
hanya card Observation Monitoring redundant. Runtime production **belum berubah**
dan masih memakai immutable presentation release
`5755d12cfb3351c2c3a5bd4047563f49a2bf5f19`. Universal click-to-detail selection shell sekarang juga selesai di source untuk
Rotation, Market Movers, Sonar Current Pulse, dan Open PAPER Positions, dengan Clear
yang tidak mereset mover window serta fail-closed source-only detail untuk simbol
yang bukan current Rotation candidate. Focused UI-1 gate = 9/9 PASS.

**UI-2 source checkpoint juga selesai** dari base
`f7631959599339a4e32cdd5b540bbdaac5863cad`: Live root sekarang memiliki
read-only `UI_DECISION_PROJECTION_V1` untuk FAST 15–60m, MEDIUM 2–8h, dan
HOLD/FRESH 8–24h. Expected Start, current room/potential, capture horizon,
trigger/next condition, RS, flow/Sonar, capital velocity, dan freshness tetap
dipisahkan. Tidak ada synthetic Entry/SL/TP/READY dan tidak ada browser-side
Binance connection baru. Focused combined gate = 13/13 PASS.

**UI-3 Candidate Detail Revision 2 source checkpoint juga selesai** dari base
`5cb5213887c50d95637febee540b4e143ac11c26`. Detail sekarang memakai order
01 Current Condition → 02 Sonar → 03 Actionability → 04 Next Condition, dengan
05 Signal Plan dan 06 Risk/Target hanya bila current OPEN plan mempunyai geometry
nyata. Sonar per-symbol memakai existing read-only endpoint dan stale response
dilindungi request sequence. Peak-memory historis tidak diinferensikan karena source
belum menyediakannya; itu tetap pekerjaan UI-4. Focused combined gate = 19/19 PASS.

**UI-4 Sonar Current Pulse + Recent Strong Detections source checkpoint juga selesai**
dari base `b875657b444883cbe2154bd29337eeb3953354ab`. Live root sekarang membedakan
Current Pulse Top 8 dari bounded 24H Recent Strong memory. Historical peak diambil
dari existing `pulse_events.jsonl`, current detector/capacity tidak berubah, dan
Candidate Detail dapat membedakan detected-current-top, detected-gate-blocked,
detected-no-longer-top, current-position, serta no-detection-in-current-24H-memory.
Lightweight recent endpoint memakai latest-only cache 60 detik; focused gate =
27/27 PASS dan ephemeral loopback HTTP acceptance PASS.

**UI-5 Binance-speed Market Mover source checkpoint juga selesai** dari base
`07682b3566b362519deb1564f0fd5254b03332c9`. Presentation backend sekarang punya
single combined Binance Spot rolling-window stream untuk 1h/4h/1d, stateful cache,
producer-snapshot bootstrap/fallback, async `exchangeInfo` TRADING/USDT/Spot filter,
5s stale failover, dan root polling 3s tanpa browser Binance fan-out. Top-10 parity
terhadap REST rolling ticker = 10/10 pada 1H/4H/24H; live endpoint ~76.5 KB / ~11.6ms,
stream event age final acceptance ~36–287ms. Focused gate = 34/34 PASS.

**UI-6 Rotation / Replacement Review source checkpoint juga selesai** dari base
`391d2b309a7f21bf1090b3b1f958026110358bfb`. Review membandingkan OPEN position
vs current Rotation candidate memakai lane capture budget, TP progress, flow,
1H/4H movement, RS24, room, freshness, Expected Start, dan anti-chase. Priority
HIGH/MEDIUM/LOW adalah opportunity-cost review only; current BS blocker tetap
authoritative dan tidak ada auto SELL/BUY. Exact capital nominal tidak tersedia,
jadi UI hanya menyatakan `1 OPEN SLOT`. Current snapshot pada sesi ini memiliki
0 OPEN PAPER positions sehingga natural live pair tidak tersedia; empty state tetap
fail-closed. Focused gate = 42/42 PASS.

**UI-7 lazy deep detail + human-readable Copy Detail source checkpoint juga selesai**
dari base `3c2c282a77a86ec0a7556c24ad0d9e365c7b39f7`. Candidate Detail sekarang punya
on-demand Detection Evidence, Full Structure, Extended Targets, dan Cache/Version
Identity. Initial Live load tidak melakukan deep fetch; superseded symbol/generation
dilindungi AbortController + sequence/source guards; Expand All maksimum 4 sections.
Extended Targets hanya dari current OPEN plan dan dibatasi TP10; PRE-READY tetap
`NO_CURRENT_PLAN_GEOMETRY`. Real deep payload ~3KB, first post-snapshot fetch ~180ms,
warm same-generation ~4ms. Copy Detail sekarang plain human-readable text, bukan
JSON. Focused gate = 50/50 PASS. Runtime belum dideploy. Langkah berikutnya hanya
UI-8 pre-cutover validation is complete: broad presentation regression 115/115 PASS, isolated feature/performance acceptance PASS, and root-only exact-SHA cutover script exists at `deploy/live_ui_r2_ui8/cutover.sh`. SentinelX is UID 994 and cannot mutate production release/service state, so production remains on `5755d12cfb3351c2c3a5bd4047563f49a2bf5f19` until the operator runs the exact merged-SHA sudo command. First root attempt at `ce4da6f514e66661445c92ee55fc4a7a3f884d06` failed safely before symlink cutover because the release hardening line used invalid chmod mode `a+rH`; runtime remained on `5755d12cfb3351c2c3a5bd4047563f49a2bf5f19`. The corrected exact-SHA cutover then PASSED at `a8bd30547b60aa578d748b1ee6e1d6a563f93504`. Production `presentation/current` now points to that immutable release, HTTP UI-8 acceptance and 17/17 parity passed, Unified BS/PAPER were not restarted, BE timers remain disabled, and rollback receipt is stored under `SPOT_V4_LIVE_UI_R2_UI8-a8bd3054-20260930T220328Z`. Live UI Revision 2 UI-0..UI-8 is complete.

### Final Live UI simplification plan — 2026-10-01

The next scoped phase is now canonicalized in:

`docs/plans/SPOT_V4_FINAL_LIVE_UI_SIMPLIFICATION_PLAN_20261001.md`

Operator goal: keep the data system complex but make root Live simple. FUI-0 audit is complete with no runtime mutation. Current root key first-load footprint is ~4.82MB before cache/compression; `/api/latest` alone is ~4.55MB, with full `market_movers` + `signal_history` accounting for ~93.5%. Current `rotation_candidates` is PRE-SIGNAL only, so ENTRY authority still cannot come from the Rotation list alone; `active_signals` remains forbidden as ENTRY authority because it is an observation-compatible cohort that can contain economically closed rows. FUI-1 Simplify Root is source-complete from base `3f7fbab794ffb666c760addafa19172d13e4cfea`: standalone Current Sonar, Recent Strong, Decision Horizons, and Rotation Review were removed from root while their read models/endpoints remain available. Focused compatibility gate = 68/68 PASS and isolated root preview = PASS. Runtime production remains `a8bd30547b60aa578d748b1ee6e1d6a563f93504`.

**Revision 3 operator freeze — one-screen comparison:** the desktop root must now let the operator compare **Top Gainers + Top Losers + Trade Decision Board + Rotation Candidates in one screen**. The four former decision tables (FAST 15–60m, MEDIUM 2–8h, HOLD/FRESH 8–24h, Rotation/Replacement Review) are merged into one compact **Trade Decision Board** with `ALL / FAST / MEDIUM / HOLD / ROTATION` and `ALL / ENTRY / NEAR / WATCH / WAIT` filters. Open PAPER Positions and Candidate Detail remain below this comparison area. Detailed contract:

`docs/plans/SPOT_V4_LIVE_UI_ONE_SCREEN_COMPARISON_BOARD_V3_20261001.md`

FUI-2A One-Screen Comparison Layout is source-complete from base `fdfb034c35430bc7b1deabb2ed996219bfb8e45d`: Market Movers stays first, then a desktop comparison row with a fail-closed Trade Decision Board shell beside a compact Rotation Candidates source panel, followed by Open PAPER Positions and Candidate Detail. Trade Decision Board controls are intentionally disabled until FUI-2B, so no synthetic decision row/ENTRY authority exists. Rotation Candidates remains a distinct broader source pool, top 10 by current source order, with compact Stage/Flow/Freshness/Move-Room columns and row-click detail. Focused gate = 74/74 PASS; isolated HTTP acceptance = PASS. Production remains `a8bd30547b60aa578d748b1ee6e1d6a563f93504`. FUI-2B Trade Decision Board read-model is source-complete from base `667699b508f7d5d20036ed32b4fb882fa62bbbfb`. Board modes ALL/FAST/MEDIUM/HOLD/ROTATION and actions ALL/ENTRY/NEAR/WATCH/WAIT are active. `ENTRY NOW` requires a current `ready_pending_positions` row with `position_state=READY` plus valid entry/invalidation/target geometry and exclusion from economic OPEN; `active_signals` is never referenced as entry authority. PRE-SIGNAL rows map only to NEAR/WATCH/WAIT/EXTENDED/INVALID from current causal evidence and anti-chase. Ranking is lexicographic, not a new magic score. OPEN rows appear only as ROTATION context; no auto sell/buy. READY selection clears on refresh if current READY disappears. Focused regression = 84/84 PASS; isolated HTTP/source acceptance = PASS. Production remains `a8bd30547b60aa578d748b1ee6e1d6a563f93504`. FUI-2C Compact Rotation Candidates/source-view hardening is source-complete from base `4b21fa80499500c20cea3227c0bd64b9b3b51fa4`. Rotation Candidates now consumes only validated `rotation_candidates` rows and preserves its distinct PRE-SIGNAL source identity. Valid source scopes are `UNIFIED_OPPORTUNITY` (canonical identity + opportunity_id) and `FRESH_ROTATION_RESERVE` (no canonical identity/opportunity_id); invalid source rows are excluded fail-closed. No generic `candidates` fallback remains for source rendering or symbol lookup. Presentation order is never re-sorted; `presentation_rank` is screen order while `source_rotation_rank` remains provenance and may have valid gaps. Rows expose compact UNIFIED/RESERVE + source-rank provenance and retain scope/opportunity metadata for detail. Source selection/refresh uses `ROTATION_SOURCE` and the same validated contract. Focused regression = 94/94 PASS; isolated source acceptance = PASS. Production remains `a8bd30547b60aa578d748b1ee6e1d6a563f93504`. FUI-3 Universal Click / stale-selection protection is source-complete from base `f88b8f690c75a0b642b603a3befb05b09e739b22`. Top Gainers, Top Losers, Trade Decision Board, Rotation Candidates, and Open PAPER all route to one Candidate Detail; dedicated mover-copy/PAPER-pin/PAPER-copy controls stop propagation. Selection identity now includes source + symbol + opportunity/generation/signal/plan identifiers where available, Market Mover window context, and a monotonic selection version. Refresh reconciliation is centralized and fail-closed: same symbol with a new opportunity/generation is cleared instead of rebound, external rows never fall back to stale snapshots, and late Sonar/deep-detail responses require request sequence + selectionVersion + current identity. Focused regression = 104/104 PASS; isolated HTTP/source acceptance = PASS. Production remains `a8bd30547b60aa578d748b1ee6e1d6a563f93504`. FUI-4 Candidate Detail compact is source-complete from rebased main `1758e54c526c7b4dfe91dcb90528abd5686924e5` (includes Live Monitor V2 / External Intelligence Shadow PR #543). Default detail is now compact 01 CURRENT CONDITION / 02 SONAR / 03 ACTIONABILITY / 04 NEXT CONDITION. Section 05 appears only for a current real READY/OPEN plan identity and renders only fields that actually exist; section 06 additionally requires valid entry/invalidation/target geometry. PRE-READY/WAIT/INVALID cannot open 05/06 even if geometry-like fields are present in a synthetic fixture. Current plan lookup includes economic OPEN first and current valid READY second. Natural lifecycle changed INITUSDT READY→OPEN during the session without UI mutation; final acceptance had 3 OPEN and 0 READY. Rebased focused regression including upstream Live Monitor V2/External Intelligence compatibility = 117/117 PASS; isolated HTTP/source acceptance = PASS. Production remains `a8bd30547b60aa578d748b1ee6e1d6a563f93504`. FUI-5 Deep lazy detail V3 alignment is source-complete from base `a791e9acac43c41a2afc64c865d113879ec891f2`. Candidate Detail now exposes only three explicit deep actions: Detection Evidence, Full Structure, Extended Targets. Initial root and normal row selection issue zero deep-detail request; the first explicit action performs one bounded per-symbol fetch and later actions reuse the current identity-bound cache. The operator-facing Cache/Version Identity section is removed while identity remains internal for stale guards. Extended Targets now supports current OPEN or READY real plans, requires valid entry/invalidation/target geometry, caps at TP10, and falls back to current plan opportunity/generation identity when the symbol is no longer a Rotation candidate. WAIT/PRE-SIGNAL remains `NO_CURRENT_PLAN_GEOMETRY` with no fake entry/SL/targets. Focused regression = 127/127 PASS; isolated HTTP/source acceptance = PASS. Production remains `a8bd30547b60aa578d748b1ee6e1d6a563f93504`. FUI-6 Copy Detail + Clear V3 alignment is source-complete from base `1d24e1f386923484086bb7d0e8f2d9f6e1795a4d`. Copy Detail now uses `BOTTRADE SPOT — CANDIDATE DETAIL`, current validated selection only, omits unavailable/placeholder fields, keeps 05 real-plan and 06 valid-geometry gates separate, and includes only the explicitly loaded deep section. Stale external snapshots cannot be copied. Clear now only invalidates selected coin and rerenders visible selection-dependent surfaces; mover window, Decision Board mode, and action filter remain unchanged. Client target geometry now requires positive target prices and MFE/MAE is omitted unless both metrics really exist. Focused regression = 136/136 PASS; isolated HTTP/source acceptance = PASS. Production changed independently via Live Monitor V2 cutover to `4388badf404322f3072fd3e8878c0c29f17acc40` with receipt `PASS_LIVE_MONITOR_V2_EXACT_SHA_CUTOVER`; FUI-6 did not deploy or restart anything. Production root remains app.js 10a29/app.css 10a28, while FUI-2B..FUI-6 remain source-only. FUI-7 Performance/mobile acceptance is source-complete from base `d8b0a4d9e4f2af91a04077e74089f4b38f18ab9d`. Root bootstrap now uses `/api/v3/live-root` (`SPOT_V4_LIVE_ROOT_COMPACT_V1`) instead of the full `/api/latest`: measured 153,004 bytes / 11.89ms p50 versus ~4.51MB / ~1.21s p50 for the full snapshot. Heavy signal history, observation payload and Market Mover rank_index are excluded; initial API footprint is 4 requests / 265,020 bytes with zero deep-detail request. Candidate Detail p50 was 1.37–2.06ms for five symbols. Production warm mover freshness was connected/non-stale with 113ms event age, backend connection=1, browser Binance connection=0; isolated source reached steady-state at T+4s. Rapid-switching guards remain intact. Desktop internal-overflow and responsive mobile source contracts PASS; Candidate Detail mobile header/actions were hardened at <620px. No browser binary exists on VPS, so mobile acceptance is source-contract rather than screenshot/pixel-level. Regression = 144/144 PASS. Production remains Live Monitor V2 release `4388badf404322f3072fd3e8878c0c29f17acc40`; FUI-2B..FUI-7 remain source-only. FUI-8 pre-cutover is source-ready from base `e07102f00678686fdfc295f4b7dcb41d4b1b85dc`. New root-only `deploy/final_live_ui_v3_fui8/cutover.sh` stages only exact Git blobs, verifies script provenance + per-file SHA256 parity, creates immutable `presentation/releases/<SHA>`, atomically moves `presentation/current`, restarts only `fresh-rotation-web.service`, performs Final V3 HTTP/compact-root/deep-detail/Live Monitor V2/External Intelligence/mover freshness acceptance, and auto-rolls back on failure. Old UI-R2 acceptance and the prior port-877 typo are not reused. Release permissions use explicit 0755 directories / 0644 files. Focused gate = 150/150 PASS; isolated acceptance + non-root rc77 guard PASS. Production remains `4388badf404322f3072fd3e8878c0c29f17acc40`. After merge, detached exact-SHA validation is required, then root cutover command; final Git closeout happens only after receipt/runtime verification. Hard gates remain: ENTRY NOW requires real current plan geometry; Sonar/horizon/mover rank never create READY; OPEN positions are rotation context only; `active_signals` is never ENTRY authority.


### Sonar Early Evidence Bridge repair plan — 2026-10-01

Before changing Sonar visibility, early-detection handoff, Trade Decision Board early-attention sources, or Candidate Detail early-detection semantics, read:

`docs/plans/SPOT_V4_SONAR_EARLY_EVIDENCE_BRIDGE_REPAIR_PLAN_V1_20261001.md`

Operator fixtures HEMIUSDT and MOVRUSDT exposed a specific gap: useful early-mover evidence exists in External Intelligence / CoinSonar V2 and internal Sonar layers, but the main Live workflow may surface it too late, lose the earlier peak/first-detection story when current state becomes NORMAL/WATCH/DECAY/EXTENDED, or fail to carry it into the Trade Decision Board at all.

The repair target is therefore:

~~~
early detection
→ bounded first/peak/persistence memory
→ causal join to current BS
→ operator-visible Trade Decision Board / Candidate Detail
~~~

It is **not**:

~~~
external Sonar -> READY
external Sonar -> PAPER
external Sonar -> Telegram signal
external Sonar -> BE / LIVE
~~~

Existing PR #551 safety remains authoritative: CoinSonar V2 / External Intelligence is evidence-only with `decision_authority=NONE` and `execution_effect=NONE`.

Required first session is **SEB-0 read-only timeline audit** only. Reconstruct HEMI and MOVR from raw causal timestamps, identify the exact handoff point where operator visibility is lost, and do not change thresholds, READY authority, anti-chase, or canonical gates in that session.


### Candidate Workspace CW-1 implementation checkpoint — 2026-10-02

Status:

~~~text
CW-0 = PASS_READ_ONLY_AUDIT
CW-1 = PRODUCTION_ACTIVE
DEPLOY_SHA = ce12d9d0273c8d752d8bcd33fb678436fc14f69e
PRODUCTION_DEPLOY = PASS_EXACT_SHA_CUTOVER
~~~

CW-1 supersedes the older root 50/50 comparison layout only at presentation level:

~~~text
Trade Decision Board = full width / compact
Rotation Candidates  = full width / detailed
~~~

Preserved unchanged:

~~~text
Candidate Detail remains on root until CW-6
no /candidate route yet
no chart/OHLC endpoint yet
no alert subsystem yet
no BS/READY/PAPER/Telegram/BE/LIVE-order mutation
SEB forward cohort/watermark unchanged
~~~

Validation source: isolated Git archive of the implementation branch on the VPS; 8 zero-fixture static regression functions PASS. System Python on the host does not include pytest, so this checkpoint does not claim a full pytest suite run.

CW-1 exact-SHA production cutover is accepted and post-deploy health/root-marker verification passed.

Next Candidate Workspace step: **CW-2 — Candidate Workspace shell**.

### Candidate Workspace CW-2 source checkpoint — 2026-10-02

Status:

~~~text
CW-1 = PRODUCTION_ACTIVE
CW-2 = PRODUCTION_ACTIVE
DEPLOY_SHA = f39917e0d9e7ce87f57e31d53d0ce0da9c7555f2
PRODUCTION_DEPLOY = PASS_EXACT_SHA_CUTOVER
~~~

Implemented:

~~~text
/candidate?symbol=
workspace header with BTC + USDT.D
backend-only Binance Spot USDT symbol validation
MOVR -> MOVRUSDT normalization
universal symbol search
collapsed Candidate Detail / BS Plan
chart-only symbol semantics:
  CURRENT BS CANDIDATE = NO when absent
  CURRENT PLAN = NONE when absent
stale request sequence guard
transitional root Open Chart action
~~~

Explicitly not implemented:

~~~text
CW-3 candle/chart backend
CW-4 three-chart grid
CW-5 SnR + HH/HL/LH/LL overlays
CW-6 root row click cutover
ALERT-1..3
P6 Account Intelligence
~~~

Validation on isolated VPS Git archive:

~~~text
Python compile = PASS
Node syntax = PASS
CW-2 + CW-1 + FUI-3 static/regression = 19 PASS
app import + symbol status = PASS
live backend validation:
  BTC -> BTCUSDT supported
  MOVR -> MOVRUSDT supported / current BS candidate YES / plan AVAILABLE
  nonexistent pair -> 404 fail closed
browser Binance connections = 0
decision_authority = NONE
execution_effect = NONE
~~~

Project venv does not currently contain pytest, so no full pytest-suite claim is made.

CW-2 exact-SHA production cutover is accepted. Post-deploy health, route, MOVR validation, invalid-pair fail-closed behavior, zero browser Binance connections, and SEB watermark preservation all PASS.

Next P7 step: **CW-3 — backend chart endpoint + one 5M chart**.

### Candidate Workspace CW-3 source checkpoint — 2026-10-02

Status:

~~~text
CW-1 = PRODUCTION_ACTIVE
CW-2 = PRODUCTION_ACTIVE
CW-3 = PRODUCTION_ACTIVE
DEPLOY_SHA = 3c107e966e91bbc56a7f5ecf680d6b7f19470c46
PRODUCTION_DEPLOY = PASS_EXACT_SHA_CUTOVER
~~~

Implemented:

~~~text
/api/v2/candidate-chart/{symbol}
Binance Spot REST /api/v3/klines
5M only
default candles = 180
bounded candles = 60..240
backend cache = 5s
backend-only market fetch
same CW-2 Spot-USDT symbol validation
one 5M candlestick chart
manual Refresh 5M
stale request + AbortController protection
no BS Entry/SL/TP lines
no SnR / HHHL overlays
browser Binance connections = 0
~~~

Official Binance Spot documentation rechecked 2026-10-02: `GET /api/v3/klines` supports 5m, has request weight 2, maximum limit 1000, and returns the canonical 12-field OHLCV tuple. CW-3 deliberately caps the presentation endpoint to 240 candles and enables only 5m.

Validation:

~~~text
Python compile = PASS
Node syntax = PASS
CW3/CW2/CW1/FUI3 zero-fixture regression = 25 PASS
live direct MOVR 5M = PASS / 60 candles
15M blocked in CW-3 = PASS
limit >240 blocked = PASS
ephemeral HTTP /candidate = PASS
ephemeral HTTP MOVR 5M = PASS / 180 candles
browser Binance connections = 0
decision_authority = NONE
execution_effect = NONE
~~~

No full pytest-suite claim: the presentation venv currently has no pytest module.

CW-3 exact-SHA production cutover is accepted. Post-deploy health, MOVR 5M/180 candle response, 15M block, candle-limit guard, invalid-pair fail-closed behavior, zero browser Binance connections, and SEB watermark preservation all PASS.

Next P7 step: **CW-4 — full 3-chart workspace (5M / 15M / 1H + independent selectors)**.

### Candidate Workspace CW-4 source checkpoint — 2026-10-02

Status:

~~~text
CW-1 = PRODUCTION_ACTIVE
CW-2 = PRODUCTION_ACTIVE
CW-3 = PRODUCTION_ACTIVE
CW-4 = PRODUCTION_ACTIVE
DEPLOY_SHA = 113730b5a21e6a6dac1e85eb02b8dc705b7fa4fd
PRODUCTION_DEPLOY = PASS_EXACT_SHA_CUTOVER
~~~

Implemented:

~~~text
same-symbol Chart A default 5M
same-symbol Chart B default 15M
same-symbol Chart C default 1H

independent selectors on every chart:
5M / 15M / 30M / 1H / 4H / 1D

backend endpoint remains:
/api/v2/candidate-chart/{symbol}

bounded candles:
default = 180
min = 60
max = 240
backend cache = 5s

per-chart request version
per-chart AbortController
workspace selection-version guard
responsive desktop 3-column / mobile 1-column
browser Binance connections = 0
~~~

CW-4 explicitly does not add:

~~~text
SnR
HH / HL / LH / LL
BS Entry / SL / TP chart lines
alerts
root Candidate Detail removal
BS/READY/PAPER/Telegram/BE/LIVE authority
~~~

Latest official Binance Spot REST documentation was rechecked before implementation. `GET /api/v3/klines` currently supports all frozen selector intervals used by CW-4 (`5m`, `15m`, `30m`, `1h`, `4h`, `1d`), has IP request weight 2, and maximum limit 1000. BOTTRADE remains stricter at 60..240 candles.

Validation after merge-forward with concurrent P4 main changes:

~~~text
Python compile = PASS
Node syntax = PASS
CW4/CW3/CW2/CW1/FUI3 scoped regression = 32 PASS
backend all 6 intervals / 60 candles = PASS
ephemeral Candidate Workspace page = PASS
default triple HTTP:
  5M / 180 = PASS
  15M / 180 = PASS
  1H / 180 = PASS
decision_authority = NONE
execution_effect = NONE
browser Binance connections = 0
~~~

The presentation venv still does not include pytest, so no full pytest-suite claim is made.

CW-4 exact-SHA production cutover is accepted. The canonical production-changing receipt is `SPOT_V4_CANDIDATE_WORKSPACE_CW4-113730b5-20261002T071540Z`; the later `072429Z` run is an idempotent verification because CW-4 was already active. Post-deploy health, all six intervals, fail-closed guards, zero browser Binance connections, and SEB watermark preservation all PASS.

Next P7 step: **CW-5 — SnR + HH/HL/LH/LL presentation overlays only**.

### Candidate Workspace CW-5 source checkpoint — 2026-10-02

Status:

~~~text
CW-1 = PRODUCTION_ACTIVE
CW-2 = PRODUCTION_ACTIVE
CW-3 = PRODUCTION_ACTIVE
CW-4 = PRODUCTION_ACTIVE
CW-5 = PRODUCTION_ACTIVE
DEPLOY_SHA = b78c028d9e45f5e09bb909a24281de9602d6e1a8
PRODUCTION_DEPLOY = PASS_EXACT_SHA_CUTOVER
~~~

Overlay contract:

~~~text
model = PRESENTATION_CANDLE_PROJECTION_V1
source = CHART_CANDLES_ONLY
provenance = PRESENTATION_ONLY_NOT_BS_STRUCTURE
decision_authority = NONE
execution_effect = NONE
overlay_bs_authority = false
~~~

Method:

~~~text
confirmed pivot span = 2 candles left + 2 candles right
HH/LH compare confirmed pivot highs
HL/LL compare confirmed pivot lows

SnR lookback = 120 candles
tolerance = max(current close * 0.25%, median candle range * 0.75)
max = 3 support + 3 resistance
multi-touch clusters preferred
~~~

Boundary:

~~~text
chart overlay != BS structure_1h / structure_4h
chart overlay != Entry / SL / TP
chart overlay != READY decision
chart overlay is never consumed by BS/BE
~~~

Validation:

~~~text
Python compile = PASS
Node syntax = PASS
CW5/CW4/CW3/CW2/CW1/FUI3 scoped regression = 38 PASS
MOVR live 5M/15M/1H = PASS
HH / HL / LH / LL observed
SnR observed
browser Binance connections = 0
decision_authority = NONE
execution_effect = NONE
~~~

CW-5 exact-SHA production cutover is accepted. Post-deploy verification confirms all six chart intervals, SnR + HH/HL/LH/LL projection provenance, fail-closed guards, zero browser Binance connections, and SEB watermark preservation. Forward evidence has independently reached manual review sufficiency but remains KEEP_SHADOW with no automatic promotion.

Next P7 step: **CW-6 — final root navigation cutover**.

### Candidate Workspace CW-6 source checkpoint — 2026-10-02

Status:

~~~text
CW-1 = PRODUCTION_ACTIVE
CW-2 = PRODUCTION_ACTIVE
CW-3 = PRODUCTION_ACTIVE
CW-4 = PRODUCTION_ACTIVE
CW-5 = PRODUCTION_ACTIVE
CW-6 = PRODUCTION_ACTIVE
DEPLOY_SHA = c2d939a76ada7086ecf7dac9e6865631a13f3b78
PRODUCTION_DEPLOY = PASS_EXACT_SHA_CUTOVER
~~~

Root navigation contract:

~~~text
all candidate-context row clicks
→ /candidate?symbol=<SYMBOL>&source=<PRESENTATION_SOURCE>

root Candidate Detail panel = removed
root Open Chart transition button = removed
root deep-detail action buttons = removed
root candle preload = none
~~~

Covered root surfaces:

~~~text
Sonar Current Pulse
Sonar Recent Strong
Market Gainers
Market Losers
Rotation Source
Trade Decision Board READY / OPEN_CONTEXT / CANDIDATE / EARLY_EVIDENCE
Open PAPER Positions
FAST / MEDIUM / HOLD horizon projection
Rotation Review replacement candidate
~~~

Dedicated row controls preserve stopPropagation, so copy/pin operations do not navigate.

Candidate Workspace keeps CW-5 state:

~~~text
3 charts
5M / 15M / 1H defaults
independent TF selectors
SnR + HH/HL/LH/LL presentation overlays
decision_authority = NONE
execution_effect = NONE
browser Binance connections = 0
~~~

Validation:

~~~text
Node syntax = PASS
CW6/CW5/CW4/CW3/CW2/CW1/FUI3 scoped regression = 45 PASS
isolated root HTTP = PASS
Candidate Workspace CW-5 preservation = PASS
health decision_authority = NONE
~~~

Binance Spot changelog was rechecked before CW-6. CW-6 adds no Binance endpoint, websocket, market-data, account, or execution contract.

CW-6 exact-SHA production cutover is accepted. Root Candidate Detail is retired, candidate-context rows route to the dedicated Candidate Workspace, CW-5 charts/overlays remain preserved, browser Binance connections remain 0, and SEB watermark/authority remain unchanged.

Next P7 stage: **ALERT-1 — Price/Move + BS Entry alert**.

### ALERT-1 source checkpoint — 2026-10-02

Status:

~~~text
CW-1..CW-6 = PRODUCTION_ACTIVE
ALERT-1 = PRODUCTION_ACTIVE
DEPLOY_SHA = a6d54b473fd57d931aa26f71b6a6522b9c828abc
PRODUCTION_DEPLOY = PASS_EXACT_SHA_CUTOVER
~~~

Alert types:

~~~text
PRICE: ABOVE / BELOW / ENTER_ZONE
MOVE: UP_PCT / DOWN_PCT, baseline captured at ARM
BS_ENTRY: READY only, reads canonical ready_pending_positions
~~~

Lifecycle:

~~~text
explicit ARM required
one-shot default
repeat explicit only
repeat uses re-cross latch
CANCEL manual
EXPIRED by TTL
TRIGGERED one-shot terminal
~~~

Storage / notification:

~~~text
browser localStorage only
engine runs while Candidate Workspace tab is open
web Notification permission requested only on ARM
permission denied/unsupported -> lifecycle remains visible in-page
no service worker
no Telegram delivery
~~~

Market source:

~~~text
backend GET /api/v3/ticker/price
single-symbol IP weight = 2
Binance data source = Memory
BOTTRADE cache TTL = 2s
stale after = 10s
stale market cannot trigger PRICE/MOVE
browser Binance connections = 0
~~~

BS Entry:

~~~text
canonical snapshot only
supported target = READY
stale BS source cannot trigger
already-READY at ARM is rejected
alert never creates or mutates READY
~~~

Authority:

~~~text
decision_authority = NONE
execution_effect = NONE
bs_mutation = false
ready_mutation = false
paper_mutation = false
telegram_mutation = false
be_mutation = false
live_order_mutation = false
~~~

Validation:

~~~text
Python compile = PASS
Node syntax = PASS
ALERT1/CW6/CW5/CW4/CW3/CW2/CW1/FUI3 scoped regression = 54 PASS
live MOVR alert snapshot = PASS
workspace alerts_active = PASS
invalid Spot symbol fail closed = PASS
~~~

ALERT-1 exact-SHA production cutover is accepted. Post-deploy verification confirms fresh backend price snapshots, READY-only canonical BS alert contract, fail-closed invalid-symbol handling, browser Binance connections 0, CW-6 root preservation, CW-5 workspace preservation, and unchanged SEB authority.

Next P7 stage: **ALERT-2 — Custom Plan import / strict JSON validation / preview / explicit ARM**.

### ALERT-2 source checkpoint — 2026-10-02

Status:

~~~text
CW-1..CW-6 = PRODUCTION_ACTIVE
ALERT-1 = PRODUCTION_ACTIVE
ALERT-2 = PRODUCTION_ACTIVE
DEPLOY_SHA = 79a61731cdad77d8b49acc41007e12970254d47d
PRODUCTION_DEPLOY = PASS_EXACT_SHA_CUTOVER
~~~

Custom plan model:

~~~text
SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1
authority = USER_MANUAL_ALERT
decision_authority = NONE
execution_effect = NONE
canonical_ready = false
automatic_promotion = false
ready_mutation = false
paper_mutation = false
canonical_telegram_signal_mutation = false
be_mutation = false
live_order_change = false
~~~

V1 geometry:

~~~text
side = LONG / SHORT
timeframe = 5M / 15M / 30M / 1H / 4H / 1D
entry.type = ZONE
LONG invalidation < entry.low
SHORT invalidation > entry.high
targets = 1..10 and monotonic in trade direction
expires_in_hours = 0.25..72
repeat = boolean
note <= 500 chars
~~~

Enabled conditions:

~~~text
PRICE_IN_ZONE
PRICE_ABOVE
PRICE_BELOW
CANDLE_CLOSE_ABOVE
CANDLE_CLOSE_BELOW
MOVE_UP_PCT
MOVE_DOWN_PCT
HH_CONFIRMED
HL_CONFIRMED
LH_CONFIRMED
LL_CONFIRMED
BS_STATUS_IN
~~~

Explicitly rejected in V1:

~~~text
SNR_BREAK
SNR_RECLAIM
SNR_RETEST
BLOCKER_CLEARED
unknown conditions
unknown object keys
free-form expressions/code
~~~

Causal rules:

~~~text
PRICE_IN_ZONE required exactly once
MOVE baseline captured at ARM
CANDLE_CLOSE uses latest fully closed candle only
HH/HL/LH/LL uses confirmed CW-5 projection
within_bars = 1..20, default 6
BS_STATUS_IN reads current canonical BS state
stale market / stale BS / unavailable chart = no trigger
~~~

Operator flow:

~~~text
paste JSON
→ Validate Import
→ normalized strict JSON preview
→ explicit ARM CUSTOM PLAN
→ fresh internal source verification
→ browser-local ARMED lifecycle
~~~

Editing JSON after validation clears validation and disables ARM.

ALERT-1 limits remain:

~~~text
poll = 5s
max armed = 20
max active symbols = 8
max retained rows = 50
one-shot default / repeat explicit
CANCEL / EXPIRED preserved
~~~

ALERT-2 adds no Binance endpoint and no browser Binance connection; it reuses BOTTRADE internal alert-snapshot and chart endpoints.

Validation:

~~~text
Node syntax = PASS
ALERT2/ALERT1/CW6/CW5/CW4/CW3/CW2/CW1/FUI3 scoped regression = 62 PASS
isolated Candidate Workspace ALERT-2 page = PASS
live internal alert source = PASS
live internal 15M chart source = PASS
custom-plan metadata = PASS
browser Binance connections = 0
~~~

ALERT-2 exact-SHA production cutover is accepted. Post-deploy verification confirms Custom Plan UI and internal read-only sources live, ALERT-1/CW-6/CW-5 preserved, invalid-symbol fail-closed behavior intact, browser Binance connections 0, and unchanged SEB authority.

ALERT-3 is **HOLD BY OPERATOR** until Candidate Workspace visual refinement is completed and accepted.

### Candidate Workspace UI Refinement V1 — production closeout — 2026-10-03

Status:

~~~text
CW-1..CW-6 = PRODUCTION_ACTIVE
ALERT-1 = PRODUCTION_ACTIVE
ALERT-2 = PRODUCTION_ACTIVE
ALERT-3 = HOLD

UI_REFINEMENT_V1 = PRODUCTION_ACTIVE
STATIC_VALIDATION = PASS
RENDERED_VISUAL_QA = PASS_CHROMIUM_DESKTOP_MOBILE
PRODUCTION_DEPLOY = PASS_EXACT_SHA_4ec279660cfb5f07843e7e757dcd8cb72c6736e3
~~~

User-supplied annotated screenshots are the visual source of truth.

UI contract implemented:

~~~text
top symbol command bar = compact
visible SYMBOL label = removed
large Open Candidate button = removed
symbol helper = tooltip
five market-context metrics = preserved

Selected Symbol:
  provenance = visually hidden
  Binance validation = symbol-adjacent
  BS Candidate = compact
  Current Plan = compact
  redundant Charts card = removed
  redundant Alerts card = removed

Alerts:
  main-page alert panel = removed
  bell icon + saved-alert counter = added
  Create Alert = modal tab
  Custom Plan = modal tab
  Saved Alerts = modal tab
  ARMED = Cancel only
  TRIGGERED/CANCELLED/EXPIRED = deletable from browser localStorage

Candidate Detail / BS Plan:
  old inline disclosure = removed
  compact Candidate Detail trigger = added
  detail content = modal

Charts:
  3 same-symbol charts preserved
  chart viewport enlarged
  native timeframe select = removed
  custom dark timeframe button/menu = added
  5M / 15M / 30M / 1H / 4H / 1D preserved
~~~

The alert Type / Condition / Expiry controls now use a custom dark select surface while preserving the original native select as hidden state. This avoids Chromium/Linux native option popup styling that rendered a light gray menu against the dark workspace.

Local icon assets use Bootstrap Icons upstream SVG files:

~~~text
bell
chevron-down
x-lg
trash3
info-circle
~~~

Safety / authority:

~~~text
BS_CHANGE = NO
READY_CHANGE = NO
PAPER_CHANGE = NO
TELEGRAM_CHANGE = NO
BE_CHANGE = NO
LIVE_ORDER_CHANGE = NO
ALERT_SEMANTICS_CHANGE = NO
browser Binance connections = 0
~~~

Validation:

~~~text
candidate-workspace.js node --check = PASS
py_compile = PASS
UI1/ALERT2/ALERT1/CW6/CW5/CW4/CW3/CW2/CW1/FUI3 scoped regression = 72/72 PASS

isolated HTTP:
  Candidate Workspace markers = PASS
  icon assets = PASS
  ALERT-2 source preserved = PASS
  CW-5 chart source preserved = PASS
  browser Binance connections = 0
~~~

Rendered QA status:

~~~text
Playwright = 1.63.0
Chromium = INSTALLED FOR QA
desktop 1600x1000 = PASS
mobile 390x844 = PASS
Alert modal = PASS
dark custom dropdown = PASS
Candidate Detail modal = PASS
Saved Alerts delete = PASS
chart timeframe menu = PASS
browser interaction suite = 2/2 PASS
~~~

Unicode symbol compatibility was also repaired during QA:

~~~text
币安人生 -> 币安人生USDT
Binance live exchangeInfo = TRADING
workspace endpoint = 200
alert snapshot endpoint = 200
chart endpoint = 200
Chromium search = VALID
~~~

One UI refactor ReferenceError (CHART_LABELS) was found by browser QA and corrected; 72/72 scoped regression remained PASS.

Next exact action:
- merge UI Refinement V1 after latest-main parity check;
- prepare exact-SHA presentation cutover with rollback;
- keep ALERT-3 HOLD unless operator explicitly resumes it.

ALERT-3 remains HOLD after this UI work unless the operator explicitly resumes it.

### Candidate Workspace Chart Layout Correction V1 — production closeout — 2026-10-03

Operator-approved desktop geometry:

~~~text
5M left-top + 15M left-bottom
1H right full-height
left:right width = 1:2
~~~

Implementation is presentation-only CSS grid.

Rendered Chromium 1600x1000:

~~~text
A = 497.3 x 351.5
B = 497.3 x 351.5
C = 994.7 x 711.0
C:A width ratio = 2.00003
alignment = PASS
~~~

Mobile <=1000px remains vertical A -> B -> C.

Validation:

~~~text
scoped regression = 77/77 PASS
desktop rendered geometry = PASS
mobile rendered geometry = PASS
default 5M/15M/1H = PASS
~~~

No BS/READY/PAPER/Telegram/BE/LIVE or alert-semantic mutation.
ALERT-3 remains HOLD.
Production deploy = PASS_EXACT_SHA_95c89ca34e4b2a62c7d834d2bc58ffa7f250bd59.

First cutover attempt reached stage/release parity 32/32 and all preflight gates, then timed out on the first post-restart Unicode Candidate Workspace request at 45s. Rollback restored UI Refinement V1 successfully.

Cold probe evidence:

~~~text
first workspace call = 28.133s
second = 0.010s
third = 0.007s

BTC warm-up = 32.922s
Unicode workspace after warm-up = 0.005s
5M/15M/1H chart fetch = ~0.26-0.28s
~~~

Retry policy:

~~~text
same DEPLOY_SHA = 95c89ca34e4b2a62c7d834d2bc58ffa7f250bd59
V2 cutover adds BTCUSDT cold warm-up
timeout = 120s
attempts = 2
then original Unicode acceptance
~~~

No strategy/runtime code change; production remains 4ec279660cfb5f07843e7e757dcd8cb72c6736e3 until V2 passes.


Production closeout:

~~~text
FINAL_STATUS = PASS_UI_REFINEMENT_V1_EXACT_SHA_CUTOVER
DEPLOY_SHA = 4ec279660cfb5f07843e7e757dcd8cb72c6736e3
CURRENT_PRESENTATION = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/4ec279660cfb5f07843e7e757dcd8cb72c6736e3
ROLLBACK_TARGET = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/79a61731cdad77d8b49acc41007e12970254d47d
RECEIPT = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_UI_REFINEMENT_V1-4ec27966-20261002T202620Z/deploy.receipt.txt
STAGE_PARITY = 32/32 PASS
RELEASE_PARITY = 32/32 PASS
UNICODE_SYMBOL_WORKSPACE = PASS
UNICODE_SYMBOL_ALERT_SOURCE = PASS
UNICODE_SYMBOL_CHARTS_5M_15M_1H = PASS
SEB_WATERMARK_PRESERVED = PASS
~~~


### Candidate Workspace / multi-chart / alert UI freeze — 2026-10-02

Before any new root Live layout work, Rotation Candidates presentation work, Candidate Detail routing, chart implementation, or user alert implementation, read:

docs/plans/SPOT_V4_CANDIDATE_WORKSPACE_MULTICHART_ALERT_PLAN_V1_20261002.md

This 2026-10-02 operator freeze supersedes the older V3 visual requirement where Trade Decision Board and Rotation Candidates share a 50/50 comparison row and Candidate Detail remains on the root.

Final target:

~~~text
HEADER
BTC | USDT.D | MARKET | BS | OPEN

MARKET MOVERS
Top Gainers | Top Losers

TRADE DECISION BOARD
full-width / compact

ROTATION CANDIDATES
full-width / detailed

OPEN PAPER
compact
~~~

Selected-coin analysis moves to a dedicated Candidate Workspace. Final root Candidate Detail is removed after workspace acceptance. The fastest transitional cut may keep current Candidate Detail only long enough to add Open Chart.

Candidate Workspace requirements:

~~~text
/candidate?symbol=SYMBOL

BTC + USDT.D remain visible
candidate search accepts COIN or COINUSDT
Candidate Detail / BS Plan is collapsed by default

3 same-symbol charts:
A = 5M
B = 15M
C = 1H

each chart independently selectable:
5M / 15M / 30M / 1H / 4H / 1D

chart overlays:
SnR + HH / HL / LH / LL only

canonical BS Entry / SL / TP remain in dropdown only
and are never drawn on chart
~~~

Create Alert is also frozen into this plan with three separate classes:

~~~text
PRICE / MOVE ALERT
BS ENTRY ALERT
CUSTOM ENTRY ALERT
~~~

Custom ChatGPT/manual plans use the planned SPOT_V4_USER_CUSTOM_ENTRY_ALERT_V1 import contract, require strict validation + explicit ARM, are labeled CUSTOM PLAN, and cannot mutate READY/PAPER/canonical Telegram/BE/LIVE.

This UI/chart/alert work must not reset or alter the active SEB forward cohort or its activation watermark.

Implementation is staged CW-0..CW-6 then ALERT-1..ALERT-3, maximum 20 minutes per engineering session. The required next session is CW-0 read-only audit only.


### Mandatory Lane semantics for new repair work — 2026-09-29

Before changing Lane, Strategy, Profile, Expected Move, Market Mover/Sonar admission, Target, or Exit, read:

`docs/canonical/LANE_CAPTURE_OBJECTIVES_V2.md`

New target semantics are:

```text
FAST   = 2–12h  / capture ~+4% to +10%
MEDIUM = 1–2d   / capture ~+20% to +40%
SWING  = <=7d   / capture ~+50% to +100%+
```

BTC regime dependence increases with holding horizon: FAST may trade relative leaders across regimes; MEDIUM is mainly bullish-regime; SWING LONG is normally bullish-regime and bearish continuation is default-disabled. Do not use the older A1 +20–50 / +80–150 / +300–500 bands as new implementation objectives. Preserve them only for historical research provenance.

This is a documentation-only semantic freeze. Current runtime authority remains unchanged until separately implemented, tested, promoted, deployed from exact Git SHA, and verified.



## Current Phase-B execution checkpoint — 2026-09-26

The Phase-B priority is now actively in progress, but the cohort is **not yet frozen**.

```text
PHASE_B_40_STATUS = IN_PROGRESS_SAFE_CHECKPOINT
COHORT_FREEZER_IMPLEMENTED = YES
COHORT_INVARIANT_TESTS = 6/6 PASS
CURRENT_PAIRLIST_USED = NO
COHORT_FROZEN = NO
NEW_PHASE_B_1M_DOWNLOAD = NOT_STARTED
```

The first full archive probe was stopped on the operational resource guard.
No partial result may be used as the frozen cohort.

Canonical checkpoint details:

```text
docs/releases/SPOT_V4_PHASE_B_40_DATA_FOUNDATION_V1.md
```


---

## 1. Business boundary

BOTTRADE remains split into:

```text
BS
determines what is worth trading
and produces the complete immutable trading plan

BE
executes that immutable BS plan on the exchange
```

Current work is on BS research and production-paper. Nothing in this plan grants live-order authority.

---

## 2. Current canonical baseline

```text
Lane authority  = CANONICAL_ACTIVE
Strategy/Profile = RESEARCH_ONLY / UNPROMOTED
Expected Move   = PRECALIBRATION
Target          = default lane ladder; TP1 >= max(4%, 2R)
Exit            = FULL_TP1_V1; 100% TP1; no runner; no trailing; no stop widening
```

The prior Final Production Review remains valid for the evidence available at that time:

```text
PASS_FINAL_PRODUCTION_REVIEW_ZERO_PROMOTION
```

Subsequent SGT-1/2/3 work did not invalidate the production safety decision. It changed the diagnosis of why Strategy evidence looked weak.

---

## 3. Why Strategy validation was reopened

H4-H7 produced 323 historical anchors:

```text
PULLBACK        = 301
BREAKOUT        = 21
MOMENTUM        = 1
TREND_FOLLOWING = 0
```

This distribution was inconsistent with obvious 2024-2026 expansion periods.

SGT-1 replayed the current Strategy Matrix before Discovery/Admission and before single-owner arbitration.

```text
pre-admission multi-label MATCH_START events = 18,090
post-admission H6 anchors                    =    323
```

Selected pre-admission lane-horizon MFE diagnostics:

```text
MEDIUM_BREAKOUT        +4% = 61.01%
MEDIUM_MOMENTUM        +4% = 66.73%
MEDIUM_TREND_FOLLOWING +4% = 60.83%

SWING_BREAKOUT         +4% = 74.46%
SWING_MOMENTUM         +4% = 78.20%
SWING_TREND_FOLLOWING  +4% = 74.03%
```

These are detection-potential MFE diagnostics, not trade win rates.

Key conclusion:

```text
the Strategy Matrix does see expansion strategies historically
but many are lost or relabelled before H6 freezes Strategy identity
```

---

## 4. Root causes already identified

### 4.1 Strategy origin was classified too late

Old effective order:

```text
Discovery
-> Opportunity
-> Generation / Retest
-> Phase-5 entryability
-> Strategy Matrix recomputation
-> freeze Strategy/Profile
```

A move could start as BREAKOUT / MOMENTUM / TREND_FOLLOWING, then be frozen later as PULLBACK when the entry occurs on retest.

This conflates `origin Strategy` with `entry state`.

### 4.2 Discovery can admit after the origin move has started

SGT-1 found many successful Medium/Swing expansion matches begin before the H3 historical Fresh Rotation approximation becomes eligible.

Approximate share of successful +4% events beginning before historical Fresh Rotation eligibility:

```text
MEDIUM_BREAKOUT        72.07%
MEDIUM_MOMENTUM        78.72%
MEDIUM_TREND_FOLLOWING 71.41%
SWING_BREAKOUT         68.61%
SWING_MOMENTUM         74.37%
SWING_TREND_FOLLOWING  68.51%
```

H3 Fresh Rotation is only `CLOSED_BAR_PHASE_A_APPROXIMATION_V1` with `full_market_parity=false`, so these percentages diagnose the historical H4 path, not the exact live miss rate.

### 4.3 Strategy semantics were mixed with RS-vs-BTC selection

All 11 current reviewable Strategy cells include positive RS-vs-BTC rules.

SGT-2 separated existing rules without inventing new thresholds.

RS-vs-BTC materially improves precision and must remain a selection filter.

Examples:

```text
FAST_BREAKOUT
pattern-only +4% =  6.77%
full Matrix +4%  = 31.27%
RS overlay lift  = +24.50 pp

MEDIUM_BREAKOUT
pattern-only +4% = 37.32%
full Matrix +4%  = 61.01%
RS overlay lift  = +23.69 pp

SWING_BREAKOUT
pattern-only +4% = 61.83%
full Matrix +4%  = 74.46%
RS overlay lift  = +12.62 pp
```

Correct semantic direction:

```text
TECHNICAL STRATEGY PATTERN
↓
SELECTION OVERLAYS
├─ RS vs BTC
├─ BTC regime
├─ USDT.D
├─ flow
└─ liquidity
↓
SETUP / ENTRY LIFECYCLE
```

---

## 5. Required Origin Strategy vs Entry State architecture

Preserve both layers.

Origin fields:

```text
origin_strategy_matches[]
origin_strategy_first_seen_at
origin_strategy_valid_until
origin_pattern_snapshot
```

Selection overlays:

```text
selection_overlays.relative_strength_vs_btc
selection_overlays.btc_regime
selection_overlays.usdt_d
selection_overlays.flow
selection_overlays.liquidity
```

Later entry state:

```text
entry_state_strategy
entry_state_observed_at
entry_mode / retest / pullback / continuation / reclaim
```

A later Pullback/retest may improve execution geometry but must not overwrite an earlier valid Breakout/Momentum/Trend origin.

SGT-2 causal lineage result:

```text
H6 Pullback anchors = 301
Pullback anchors with valid pre-entry Breakout/Momentum/Trend origin = 153 / 301 = 50.83%
```

---

## 6. Strategy families not yet resolved

### Momentum

After extracting RS-vs-BTC, benchmark-neutral Momentum is under-specified.

```text
FAST_MOMENTUM   = UNDER_SPECIFIED_AFTER_RS_SPLIT
MEDIUM_MOMENTUM = UNDER_SPECIFIED_AFTER_RS_SPLIT
SWING_MOMENTUM  = UNDER_SPECIFIED_AFTER_RS_SPLIT
```

Do not invent Momentum thresholds by fitting future winners.

Design from technical semantics first, predeclare thresholds, then validate causally.

### Reversal

Current Reversal cells remain under-specified and deferred until an explicit testable technical definition exists.

---

## 7. SGT-3 current forward state

SGT-3 is an active research-only forward Origin Strategy shadow.

Runtime script:

```text
/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_sgt3_forward_origin_strategy_shadow_v1.py
```

State:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_sgt3_forward_origin_strategy_shadow_v1
```

Scheduler:

```text
owner = sentinelx
cron = every 5 minutes
flock = enabled
max source age = 20 minutes
```

Inputs:

```text
Fresh Rotation flow-admitted pool
Fresh Rotation flow-rejected rows
Early Spot Expansion candidates
```

Causal candle boundary:

```text
close_time <= Fresh Rotation captured_at_utc
```

At handoff creation, latest observed forward state was:

```text
SGT3 = ACTIVE_FORWARD_SHADOW_NATURAL_CYCLE_PASS
source snapshot = 2026-09-26T08:48:39.265671Z
SGT3 observed   = 2026-09-26T08:50:02.374617Z
source symbols  = 52
feature errors  = 0
new origins in latest cycle = 16
persisted origin events = 88
persisted READY lineage rows = 1
```

Early cycles already showed expansion-origin matches while Fresh Rotation was still flow-rejected, including BBUSDT and FLOWUSDT.

SGT-3 is not intended to remain the long-term laboratory.

---

# 8. NEW WORKFLOW POLICY

The preferred workflow is now:

```text
IDEA / FIX
↓
HISTORICAL CAUSAL REPLAY
↓
NO-LOOKAHEAD + TEMPORAL VALIDATION
↓
SHORT SHADOW VERIFICATION
↓
PAPER_PROMOTED
↓
PRODUCTION-PAPER LAB
↓
NATURAL MARKET EVIDENCE
↓
FORENSIC REVIEW / ITERATION
```

Live promotion is a separate later decision.

Long-running shadow is no longer the default place to collect edge evidence.

---

## 9. Role of Historical Causal Replay

Historical replay is the primary tool for:

```text
Strategy design
threshold screening
positive-control sanity checks
causal feature verification
lookahead detection
temporal stability
failure-mode discovery
```

It should answer:

1. Does the Strategy detect the move before the outcome?
2. Does the definition work across development/validation/OOS periods?
3. Does the result survive no-lookahead reconstruction?
4. Is the event distribution plausible?
5. Does the Strategy work before Discovery/Admission?
6. What is lost separately at Discovery, Entry, and Arbitration?

Historical replay is not the final proof of production-paper behavior.

---

## 10. Explicit promotion states

Use:

```text
RESEARCH_DESIGN
↓
HISTORICAL_VALIDATED
↓
SHADOW_VERIFIED
↓
PAPER_PROMOTED
↓
LIVE_PROMOTED
```

Do not use one ambiguous word `promotion` for both paper and live.

### RESEARCH_DESIGN

Logic is still being designed. No PAPER authority.

### HISTORICAL_VALIDATED

Minimum requirements:

```text
causal features only
no future candle
no current-pairlist leakage
no outcome used in feature/Strategy selection
temporal validation / OOS available
positive-control sanity checks pass
Strategy/event distribution plausible
```

Numerical edge thresholds must be predeclared per Strategy/lane before promotion evaluation.

### SHADOW_VERIFIED

Shadow is for implementation/runtime verification only.

Default target:

```text
2–5 natural cycles
```

Required checks:

```text
0 causal timestamp violations
0 duplicate identity
0 unexpected state reset
0 scheduler overlap
exact Git/runtime parity
source freshness fail-safe works
expected Strategy/origin fields appear
no unintended READY/PAPER/Telegram/BE mutation
```

Shadow should not become a permanent holding area.

### PAPER_PROMOTED

After historical and short-shadow gates pass:

```text
PAPER authority = new contract enabled
LIVE authority  = unchanged / blocked
```

Production-paper becomes the main experimental laboratory.

### LIVE_PROMOTED

Separate later change-control. Not the current priority.

---

# 11. Production-Paper is the main forward laboratory

After PAPER promotion, the new BS logic should participate in the natural market decision path.

Main questions:

```text
Does BS find the right symbols early enough?
Is Strategy origin correct?
Does RS overlay improve selection?
Does Discovery reject good expansion?
Does entry wait too long?
Does Pullback represent entry state rather than origin Strategy?
Does the plan have enough room?
Does TP1 occur before invalidation?
```

Paper is allowed to be experimental. Live is not.

---

## 12. Data Production-Paper must persist

Discovery:

```text
source
source_at
symbol
candidate rank
flow state
Early Expansion state
market context
```

Origin Strategy:

```text
origin_strategy_matches[]
origin_strategy_first_seen_at
origin_strategy_valid_until
technical-pattern facts
```

Selection overlays:

```text
RS vs BTC
BTC regime
USDT.D
flow
liquidity
room
anti-chase
```

Setup lifecycle:

```text
generation_id
opportunity_id
requalification
retest / pullback / continuation state
```

Entry state:

```text
entry_state_strategy
entry_state_observed_at
entry mode
entry geometry
```

Immutable PAPER plan:

```text
plan_hash
lane
entry
SL / invalidation
targets
target ladder
exit policy
```

Outcome only after plan freeze:

```text
MFE
MAE
TP1-first
SL/INVALID-first
time-to-TP1
time-to-invalidation
peak move
final paper outcome
```

Rejected / waiting opportunities must also persist:

```text
FLOW_REJECT
ROOM_REJECT
ANTI_CHASE
WAIT_RETEST
WAIT_GEOMETRY
WAIT_THESIS_RESET
STRATEGY_FAIL
UNVERIFIED
```

This is required to answer: `coin moved +20%, but BS rejected it — at which gate?`

---

# 13. Shadow retirement policy

Once a contract is PAPER_PROMOTED and production-paper has completed a clean natural cutover:

1. Freeze the last shadow artifact and receipt.
2. Preserve Git SHA and hashes.
3. Disable/retire the shadow scheduler.
4. Keep the data read-only for forensic comparison.
5. Use production-paper as the ongoing evidence source.

Shadow may be re-enabled temporarily for a new implementation change or parity investigation.

SGT-3 therefore should not remain active for weeks merely to accumulate edge.

---

# 14. PRIORITY ROADMAP

## Priority 1 — Phase-B 40 historical data foundation

Phase-A analysis is complete enough to unblock Phase-B.

Old state:

```text
DEFER_UNTIL_PHASE_A_ANALYSIS
```

New planning state:

```text
UNBLOCKED_NOT_STARTED
```

Important: Phase-B data is not yet complete. Historical archive/normalize foundation is complete only for Phase-A Top-10.

Before Phase-B replay:

1. Freeze the exact Phase-B 40-symbol cohort.
2. Never derive the Phase-B cohort from the current pair list.
3. Document how symbols were selected.
4. Download/verify Binance historical 1m archive to the same historical end.
5. Verify checksums.
6. Normalize timestamps.
7. Derive 5m / 15m / 1h / 4h / 1d / W1.
8. Verify missing-bar status or document exceptions.
9. Build an H3-style point-in-time historical universe.
10. Preserve `current_pairlist_used=false`.

Do not start Strategy conclusions on a partially populated 40-symbol dataset.

## Priority 2 — Phase-B 40 Strategy Ground-Truth Replay

Run SGT before Discovery/Admission:

```text
technical pattern
+
RS selection overlay
+
multi-label full Strategy match
```

Keep lane horizons:

```text
FAST   = 6h
MEDIUM = 48h
SWING  = 7d
```

Keep development, validation, holdout and OOS separate.

Outputs should include:

```text
per-cell event count
MFE / MAE
+4 / +8 / +10 / +20 / +30 / +50
Fresh Rotation admitted vs rejected at origin
Early Expansion origin
origin-to-entry lineage
```

## Priority 3 — Finalize Strategy definitions

Breakout / Trend Following: use Phase-A + Phase-B evidence to determine whether current technical semantics are sufficiently specific.

Momentum: highest unresolved priority. Build benchmark-neutral technical Momentum without copying winners. Candidate dimensions may include impulse/acceleration, EMA acceptance/slope, HH-HL/BOS progression, relative volume/volume acceleration, range expansion and anti-exhaustion. Thresholds must be predeclared before validation.

Reversal remains deferred until explicitly defined.

## Priority 4 — No-lookahead / temporal validation

Before paper promotion, compare:

```text
full history logically truncated at t
vs
dataset physically ending at t
```

Any difference in pattern facts, origin Strategy match, selection overlay or lineage timestamps is `LOOKAHEAD_FAIL`.

## Priority 5 — Short shadow verification

Use SGT-3 or successor for only 2–5 natural cycles after the selected contract is implemented.

Verify runtime integrity, not long-term edge.

## Priority 6 — PAPER_PROMOTION

If historical + no-lookahead + short-shadow pass:

```text
PAPER_TRADING / paper BS uses new contract
LIVE / BE live authority unchanged
```

Do not wait for weeks of shadow data.

## Priority 7 — Production-Paper evidence loop

Review natural market evidence:

```text
Discovery misses
origin Strategy
entry-state Strategy
READY rate
reject reasons
TP1-first
invalid-first
MFE / MAE
time-to-target
room
anti-chase
```

Iteration loop:

```text
paper evidence
→ hypothesis
→ historical causal replay
→ short shadow
→ paper update
```

## Priority 8 — Expected Move / Target / Exit after Strategy stabilizes

Do not calibrate downstream sectors against a Strategy identity that is still changing.

Current baseline remains:

```text
Expected Move = PRECALIBRATION
Target = default lane ladder
Exit = FULL_TP1_V1
```

---

# 15. Exact next-session checklist

### Step 1 — Read current truth

Read:

```text
docs/plans/SPOT_V4_ACTIVE_STRATEGY_WORKFLOW_HANDOFF.md
docs/releases/SPOT_V4_SGT1_HISTORICAL_STRATEGY_GROUND_TRUTH_V1.md
docs/releases/SPOT_V4_SGT2_ORIGIN_STRATEGY_LINEAGE_V1.md
docs/releases/SPOT_V4_SGT3_FORWARD_ORIGIN_STRATEGY_SHADOW_V1.md
docs/canonical/canonical_registry.json
```

Do not rely only on chat memory.

### Step 2 — Verify runtime

Use Frix Ops first if available; SentinelX fallback.

Verify:

```text
Git main SHA
SGT-3 cron active
source freshness
no process overlap
no feature errors
production baseline unchanged
```

### Step 3 — Freeze Phase-B cohort

Find the intended Phase-B Total-40 cohort contract. If the exact list is not already frozen in Git, freeze it before downloading.

Do not invent a 40-symbol list from live Binance rankings.

### Step 4 — Build Phase-B historical data

Reuse H2.2/H2.3 patterns with resource guards. Work incrementally.

### Step 5 — Phase-B Strategy replay

Do not route Phase-B through old post-entry Strategy attribution. Run pre-admission, multi-label SGT first.

### Step 6 — Strategy design decision

Only after Phase-B evidence decide:

```text
keep / adjust Breakout
keep / adjust Trend
design Momentum
defer or design Reversal
```

### Step 7 — Causal/no-lookahead test

Mandatory before paper authority.

### Step 8 — Short natural shadow

2–5 cycles.

### Step 9 — PAPER_PROMOTE

If gates pass, enable the Strategy contract in production-paper, then retire the long-running Strategy shadow after clean cutover and frozen receipt.

---

# 16. What new chats must NOT do

Do not:

```text
conclude Strategy is bad from H6 301-Pullback distribution
delete RS-vs-BTC
treat RS-vs-BTC as Strategy identity itself
overwrite origin Strategy with entry-state Pullback
invent Momentum thresholds from future winners
use current pair list for historical Phase-B
use future candles in Strategy selection
keep a verified change in shadow for weeks by default
promote paper evidence directly to live
recalibrate Target/Exit before Strategy semantics stabilize
```

---

# 17. Operational rules

Project engineering remains Git-first.

For repairs:

```text
read Git docs
verify latest implementation
check Binance documentation/source when exchange semantics matter
Frix Ops first when available
SentinelX fallback
exact Git SHA
tests
runtime parity
receipt
Git documentation update
```

If root is required, provide the exact command to the user.

VPS Git CLI auth and Git SSH are already available.

Work incrementally, maximum roughly 20 minutes per repair session.

At session end report:

```text
DONE
NOT DONE
CURRENT SHA
RUNTIME STATUS
NEXT EXACT TASK
```

---

# 18. Current roadmap summary

Completed:

```text
H2 Phase-A historical data    COMPLETE
H3 historical universe       COMPLETE
H4 causal replay              COMPLETE
H5 no-lookahead               COMPLETE
H6 outcomes                   COMPLETE
H7 temporal validation        COMPLETE
A3.2 Expected Move research   COMPLETE
A4 research integration       COMPLETE
Final Production Review       COMPLETE / zero promotion
SGT-1 Strategy diagnosis      COMPLETE
SGT-2 origin lineage          COMPLETE
SGT-3 forward shadow          ACTIVE / natural-cycle PASS
```

Next:

```text
1. Phase-B 40 data foundation
2. Phase-B 40 Strategy replay
3. finalize Strategy definitions
4. no-lookahead / temporal gate
5. short shadow verification
6. PAPER_PROMOTION
7. production-paper as main forward lab
8. retire temporary Strategy shadow after paper cutover
9. downstream Expected Move / Target / Exit recalibration later
```

This sequence supersedes the earlier assumption that long-running shadow evidence is the main path to promotion.


---

# 19. Phase-B monthly chunk audit update — 2026-09-26

The Phase-B full-window acceptance requirement remains 998/998 calendar days,
but execution is now monthly-chunked and resumable.

```text
33 atomic periods per symbol
= 2024-01 .. 2026-08
+ 2026-09-partial

default max period tasks / invocation = 3
resource guard = before every period task
resume = exact next missing period
final median = all 998 daily values concatenated, then one global median
```

Do not interpret "998-day audit" as one long-running 998-day process.

Current next task:

```text
finish archive-only prefilter from existing cache
↓
run monthly chunked full audit
↓
require exact 998/998 daily coverage
↓
fail-closed finalizer
↓
freeze exact Phase-B total-40 cohort
↓
only then begin bounded raw 1m collection
```


---

# 20. Phase-B monthly audit checkpoint — 225 tasks

Current canonical data-foundation state:

```text
prefilter = COMPLETE 676/676
prefilter top cohort = 120 symbols
prefilter digest = 3b38d4e0da6c9d956ea5a4655bbeb1d9cdcdb3581daf6a765af42a48f68171d6

monthly audit cached = 225 / 3960 period tasks
completed 998/998 symbols = 6
BTC, ETH, SOL, XRP, BNB, PEPE
transient errors = 0
cohort frozen = NO
raw Phase-B 1m = NOT STARTED
```

Continue only while resource guard passes. Do not repeat prefilter and do not
use current Binance membership to alter the historical cohort.


---

# 21. Phase-B monthly audit checkpoint — 314 tasks

Current canonical state:

```text
prefilter = COMPLETE 676/676
monthly audit cached = 314 / 3960 period tasks
completed 998/998 symbols = 9
BTC, ETH, SOL, XRP, BNB, PEPE, DOGE, SUI, ADA
transient errors = 0
cache tmp files = 0
bad cache JSON = 0
cohort frozen = NO
raw Phase-B 1m = NOT STARTED
```

The last cycle stopped on the frozen load guard at load1 1.8218. Resume from
the existing 314 period-task cache only when the resource guard passes.


---

# 22. Phase-B monthly audit checkpoint — 317 tasks

Current canonical state:

```text
prefilter = COMPLETE 676/676
monthly audit cached = 317 / 3960 period tasks
completed 998/998 symbols = 9
BTC, ETH, SOL, XRP, BNB, PEPE, DOGE, SUI, ADA
transient errors = 0
cohort frozen = NO
raw Phase-B 1m = NOT STARTED
```

Only three new period tasks were accepted in this session because production
load repeatedly crossed the frozen load1 <= 1.5 guard. Resume from 317 only
when the guard passes; do not relax the threshold or restart prefilter.


---

# 23. Phase-B monthly audit checkpoint — 320 tasks

Current canonical state:

```text
prefilter = COMPLETE 676/676
monthly audit cached = 320 / 3960 period tasks
completed 998/998 symbols = 9
BTC, ETH, SOL, XRP, BNB, PEPE, DOGE, SUI, ADA
transient errors = 0
cache tmp files = 0
bad cache JSON = 0
cohort frozen = NO
raw Phase-B 1m = NOT STARTED
```

Only one 3-task bounded cycle was accepted in this session because production
load repeatedly crossed the frozen load1 <= 1.5 guard. Resume from 320 only
when the guard passes. Do not relax the threshold and do not restart prefilter.


---

# 24. Phase-B persistent guarded monthly daemon

Monthly full-audit continuation no longer requires manual sessions.

```text
daemon stays alive
↓
load1 > 1.5        -> WAIT only
load1 <= 1.5       -> invoke canonical runner
canonical runner   -> max 3 period tasks
resource/transient -> pause and retry
terminal COMPLETE  -> daemon exits
```

The daemon must stop at monthly audit COMPLETE. Finalizer, exact cohort freeze,
raw 1m, H2.3, and Strategy replay remain explicit later checkpoints.

Nominal task ceiling is 3960. Structural absence can produce legitimate
terminal COMPLETE below 3960 cached files.


---

# 25. Phase-B guarded daemon deployed

Manual monthly-audit cycles are now retired while the daemon is active.

```text
deploy SHA = b1915e912c45653fec880102e8309a167a78af23
daemon = RUNNING
detached PPID = 1
reboot cron = INSTALLED
root = NOT REQUIRED

live progress authority:
phase_b_40_monthly_guarded_daemon_state.json
```

Do not launch additional manual monthly runners while this daemon is active.
Read its state file for progress. At terminal COMPLETE, verify the audit output
before any finalizer/cohort freeze/raw-1m action.


---

# 26. Phase-B total-40 cohort frozen

Monthly historical cohort design is complete.

```text
monthly audit = COMPLETE
full-window PASS symbols = 116
canonical selected total = 40
Phase-A prefix = exact frozen 10
Phase-B additions = 30
all selected coverage = 998 / 998 days
symbol digest = 46ae23c0484a7ae136746a3e78e9d2c9c0ac300939991ba372d230f7a13dd684
config = config/spot_v4_phase_b_40_cohort_v1.json
status = FROZEN
```

The daemon reboot entry has been retired because the monthly audit is terminal.

Next:

```text
bounded H2.2 raw 1m archive collection for exact frozen 40
↓
checksum verification
↓
H2.3 timestamp normalization / derived TFs
↓
only after all 40 complete: Phase-B Strategy Ground-Truth Replay
```

Do not alter membership using current pairlist/exchangeInfo.


---

# 27. Phase-B H2.2 raw-1m collection active

Canonical total-40 is frozen. Raw 1m collection has started:

```text
completed = 5 / 40
remaining = 35
first reconciled new symbol = XRPUSDT
XRP archive files = 56 SKIP_VALID, 0 ERROR
```

Use the guarded H2.2 daemon to continue one symbol per cycle. It must stop at
H2.2 COMPLETE. H2.3 remains a separate explicit checkpoint.


---

# 28. Phase-B H2.2 guarded daemon deployed

Manual H2.2 cycles are retired while the guarded daemon is active.

```text
deploy SHA = ac944e9b1cb69e09bd217bc28145e4b185acc55a
immutable deploy root = /mnt/spot/ext/tmp/phaseb-h22-daemon-ac944e9b
current checkpoint = 8 / 40 complete
remaining = 32
reboot resilience = installed
root = not required
```

Read the daemon state file for live progress. Start H2.3 only after terminal
H2.2 COMPLETE has been independently verified.


---

# 29. H2.2 bounded-progress fix

Do not treat a successful bounded downloader batch as a symbol failure merely
because the complete archive plan has not yet been visited.

```text
PASS + ERROR=0 + visited<planned + work_attempted>0
=> IN_PROGRESS_BOUNDED
=> resume same symbol next cycle
```

A genuine no-progress or downloader error remains fail-closed.

Checkpoint before redeploy:

```text
H2.2 complete = 10 / 40
remaining = 30
blocked symbol = SUIUSDT
raw data already downloaded remains immutable/reusable
```


---

# 30. H2.2 bounded-progress fix deployed

The false PARTIAL_ERROR loop is resolved.

Runtime evidence:

```text
SUI 48/56 -> IN_PROGRESS_BOUNDED
SUI 56/56 -> COMPLETE
ERROR = 0
```

Current H2.2 checkpoint:

```text
complete = 11 / 40
remaining = 29
daemon = guarded + persistent
manual H2.2 cycles = DO NOT RUN
```

Continue reading the daemon state until H2.2 terminal COMPLETE. H2.3 remains
blocked until all 40 are complete and receipts are independently verified.


---

# 31. Phase-B H2.2 complete / H2.3 ready

H2.2 is terminal:

```text
complete = 40 / 40
remaining = 0
failures = 0
target end = 2026-09-24 for all 40
H2.2 reboot cron = retired
```

H2.3 preflight:

```text
existing valid = 10 / 40
invalid = 0
missing = 30
tests = 14 / 14 PASS
resource guard = PASS
critical workload guard = PASS
```

Deploy the guarded H2.3 daemon from exact merged Git SHA. It must reuse the
existing Phase-A 10, process only the 30 missing symbols, and stop at terminal
H2.3 40/40. Do not start H3 automatically.


---

# 32. Phase-B H2.3 guarded daemon deployed

H2.3 is now active from exact merged Git SHA:

```text
90c1ddcf7eabbdb81d045ad8efcc3ed1562eb212
```

Current validated progress:

```text
complete = 11 / 40
remaining = 29
invalid manifests = 0
latest completed Phase-B symbol = SUIUSDT
SUI missing 1m bars = 0
SUI normalized partitions = 33
SUI derived files = 198
```

Manual H2.3 runs are retired while the guarded daemon is active. Read the
daemon state until terminal 40/40. At terminal H2.3 COMPLETE, retire its reboot
entry and independently verify all 40 manifests before starting H3.


---

# 33. Phase-B H2.3 complete / H3 historical universe ready

H2.3 is terminal and strictly verified:

```text
40 / 40 valid
0 invalid
0 missing
H2.3 reboot cron retired
```

Canonical order is:

```text
H3 Historical Universe Reconstruction
→ H4 Historical Causal Replay
→ SGT Historical Strategy Ground Truth
```

Do not skip the H3 point-in-time universe gate.

Phase-B H3 pilot passed:

```text
168 snapshots x 40 = 6,720 rows
future cutoff violations = 0
full_market_parity = false
```

Full H3 should run through the guarded yearly-shard daemon and stop at terminal
Phase-B H3 COMPLETE. H4 remains blocked until the final 958,080-row H3 artifact
is independently validated.


---

# 34. Phase-B H3 historical universe running

Phase-B H3 is deployed from exact Git SHA:

```text
4387225079b1dfacec274666c687fa2f3b0f3a6b
```

Runtime:

```text
yearly shards = 2024 -> 2025 -> 2026
current shard = 2024
daemon = persistent guarded
nice = 10
reboot resilience = installed
auto H4 = false
```

Do not run a second H3 process. When the daemon reaches terminal COMPLETE,
retire its reboot entry, verify the final 958,080-row artifact, and only then
adapt/start H4 for the Phase-B 40 universe.


---

# 35. Phase-B H3 COMPLETE / H4 ready

H3 historical universe is terminal:

```text
23,952 snapshots
40 symbols
958,080 unique rows
0 future-cutoff violations
current pairlist = not used
current exchangeInfo = not used
full-market parity = false
```

H3 reboot continuation is retired.

Next exact task:

```text
adapt H4 Historical Causal Replay to PHASE_B_TOTAL40
↓
consume Phase-B H3 final artifacts
↓
preserve no-current-pairlist / no-future / no-outcome contracts
↓
bounded checkpoint-continuous replay shards
↓
only after H4/H5 gates: Strategy Ground-Truth expansion
```

Do not run the Phase-A H4 unchanged against Phase-B artifacts because its input
scope/path/provenance contract was frozen for Phase-A.


---

# 36. Phase-B H4 causal replay ready to deploy

H4 has been adapted for the frozen Phase-B 40 scope.

```text
dry-run = PASS
tests = 17 / 17 PASS
active pilot = 49 snapshots / 504 decision rows / 5 anchors
future cutoff violations = 0
current pairlist used = false
outcome source read = false
```

Full replay policy:

```text
33 monthly shards
strict checkpoint chain
one exclusive H4 replay lock
20-minute hard cap per shard
guarded persistent daemon
no automatic H5
```

Deploy only from the merged exact Git SHA. Do not run parallel manual H4 replay
while the guarded daemon is active.


---

# 37. Phase-B H4 guarded monthly replay active

Deployment source:

```text
3e05b7538d00795360fb5ec2cc3d6c5347297eda
```

Current accepted evidence:

```text
2024-01 = PASS
744 source snapshots
0 future cutoff violations
checkpoint frozen
```

The initial validator false-halt on explicit zero was fixed and regression
tested (18/18 PASS). January was not rerun or rewritten.

Current runtime:

```text
completed shards = 1 / 33
current shard = 2024-02
remaining = 32
manual H4 replay = DO NOT RUN
H5 = BLOCKED until terminal full H4 PASS
```


---

# 38. Phase-B H4 COMPLETE / H5 ready

H4 Historical Causal Replay is now terminal:

```text
33 / 33 monthly shards
23,952 source snapshots
261,367 decision rows
2,140 immutable causal anchors
0 duplicate decision rows
0 future-cutoff violations
checkpoint chain verified
current pairlist not used
outcome/future source not read
```

Final validator hotfix:

```text
PR #428
SHA = defd592b5c4f5fc6502998c0150dd2482b0de8a0
tests = 19 / 19 PASS
```

H4 reboot continuation is retired. H5 did not auto-start.

Next exact task:

```text
adapt H5 Lookahead Audit V1 from Phase-A to PHASE_B_TOTAL40
↓
consume final H4 anchors/decision ledger
↓
compare logical truncation vs physical truncation at identical decision timestamps
↓
fail closed on any material pattern / strategy / overlay / lineage mismatch
↓
only after H5 PASS may the next historical Strategy Ground-Truth stage proceed
```

Do not rerun H4.


---

# 39. Phase-B H5 COMPLETE / H6 ready

H5 physical-vs-logical no-lookahead audit is terminal:

```text
7 / 7 audit targets PASS
9 / 9 observed lane-strategy-profile combinations covered
2024 / 2025 / 2026 covered
decision mismatch = 0
anchor mismatch = 0
stage mismatch = 0
physical future rows = 0
```

Implementation:

```text
PR #430
SHA = f3d201c177fbe71935d02788af1b46fe1a5a0c07
```

H6 did not auto-start.

Next exact task:

```text
adapt H6 Historical A2 to PHASE_B_TOTAL40
↓
consume immutable H4 anchors only after H5 PASS
↓
use future candles strictly as evaluation evidence after anchor timestamp
↓
compute MFE / MAE / realized move / time-to-target
↓
never feed future outcome data back into H4 decisions
```


---

# 40. Phase-B H6 adapted / full run pending

H6 now enforces Phase-B H4 + H5 provenance before future outcome candles are
read.

```text
H4 anchors = 2,140
H5 status = LOOKAHEAD_PASS_PHASE_B
bounded month cache = 128
pilot = 25 / 25 PASS
boundary violations = 0
```

Next exact task:

```text
merge H6 adaptation
↓
run full 2,140 anchors from exact merged SHA
↓
validate 2,140 unique outcome rows
↓
validate zero fetch/boundary/duplicate/hash failures
↓
only then mark H6 COMPLETE / H7 ready
```

Do not start H7 before the full H6 closeout.


---

# 41. Phase-B H6 COMPLETE / H7 ready

H6 Historical A2 post-anchor evaluation is terminal:

```text
2,140 / 2,140 rows
39 symbols
0 duplicate exact generations
0 fetch errors
0 provider-boundary violations
future outcomes = evaluation only
feeds back into H4 = false
```

Accepted implementation:

```text
PR #432 = Phase-B H6 adaptation
PR #433 = dynamic manifest phase hotfix
SHA = ba705626e45d29c908d6a846617971bc991c47a2
```

Next exact task:

```text
adapt H7 Temporal Validation to PHASE_B_TOTAL40
↓
time-based split only; never random
↓
respect horizon maturity / partial labels
↓
use H6 outcomes as evaluation labels only
↓
do not calibrate from immature rows
```

H7 was not started in the H6 session.


---

# 42. Phase-B H7 COMPLETE / A3.2 ready

H7 Temporal Validation is terminal:

```text
historical rows = 2,140
development 2024 = 661
validation 2025 = 940
holdout early-2026 = 355
OOS recent-2026 = 184

random split = false
duplicates = 0
historical/forward overlap = 0
horizon leakage = 0
maturity violations = 0
```

Forward A2 overlap handling:

```text
source rows = 377
overlap rows excluded = 89
non-overlap natural-forward rows = 288
```

Accepted implementation:

```text
PR #435
SHA = 24c926265a9be79f7332a980efb3710f6e160b93
```

Next exact task:

```text
adapt A3.2 Calibrated Expected Move to PHASE_B_TOTAL40
↓
fit DEVELOPMENT only
↓
validate on 2025
↓
check early-2026 HOLDOUT
↓
check recent-2026 OOS
↓
respect H7 support labels
↓
do not force standalone calibration for DEVELOPMENT_ONLY / insufficient-N cells
↓
natural Forward only at horizons that are actually mature
```

A3.2 was not started in the H7 session.


---

# 43. Phase-B A3.2 COMPLETE / A4 ready

A3.2 support-aware calibration research is terminal:

```text
historical cells = 9
Forward exact identity = 288 / 288
research-ready case contracts = 1
runtime Expected Move = PRECALIBRATION
automatic promotion = false
```

Only:

```text
MEDIUM / PULLBACK / PULLBACK_EXPANSION
```

reaches `CALIBRATED_CASE_CONTRACT_READY_RESEARCH`, with:

```text
base    = 5.5382%
primary = 10.9081%
stretch = 18.2298%
```

It passes validation, holdout and recent-OOS gates, but Forward exact-cell
monitoring remains LOW_N (8 mature 48h rows), therefore no runtime promotion is
performed.

Next exact task:

```text
adapt A4 Strategy/Profile Integration to PHASE_B_TOTAL40
↓
consume A3.2 research matrix
↓
preserve PRECALIBRATION fallback for unsupported cells
↓
preserve below-floor and OOS-fail blocks
↓
do not promote research-ready cases into canonical target/exit authority
without separate promotion change control
```

A4 was not started in this A3.2 session.


---

# 44. Phase-B A4 COMPLETE / Final Production Review ready

A4 research integration is terminal:

```text
READY rows = 576
overlays = 576

usable strategy/profile annotations = 422
unusable/fail-closed = 154

research-ready calibrated cases not promoted = 19
OOS-fail cells blocked = 63
below-floor distributions = 311

canonical mutation failures = 0
production promotion performed = false
runtime Expected Move = PRECALIBRATION
```

Accepted implementation:

```text
PR #439
SHA = 9b27339a76f95447ef43ac4701bb3eef6cd037c5
```

Next exact task:

```text
Phase-B Final Production Review
↓
review Strategy/Profile
↓
review Expected Move
↓
review Magnitude
↓
review Target / Exit
↓
apply explicit promotion gates per sector
↓
zero automatic promotion
```

A4 did not start Final Production Review in this session.


---

# 45. Phase-B Final Production Review COMPLETE / zero promotion

Final review result:

```text
PASS_FINAL_PRODUCTION_REVIEW_ZERO_PROMOTION

eligible sectors = 0
new promotions = 0
production change required = false
```

Sector gates:

```text
Lane             = KEEP_CURRENT_CANONICAL
Strategy/Profile = HOLD_RESEARCH_ONLY
Expected Move    = HOLD_PRECALIBRATION
Magnitude        = HOLD_RESEARCH_ONLY
Target           = KEEP_BASELINE
Exit             = KEEP_FULL_TP1_V1
```

Key blockers:

```text
Strategy FAST_BREAKOUT decisive ceiling = 6 / 30
PAPER schema != preregistered TP1_FIRST/STOP_FIRST schema

Expected Move:
MEDIUM/PULLBACK/PULLBACK_EXPANSION is research-ready historically,
but exact Forward 48h mature N = 8 / required 30
```

Accepted implementation:

```text
PR #442
SHA = 2d09e54977b9cea06896fe685762fe15d4f5988d
```

Next exact state:

```text
evidence accumulation only
↓
no automatic promotion
↓
rerun sector review only when a frozen gate materially changes
```

No production deploy/restart is required.


---

# 46. Strategy promotion remediation reopened after Phase-B SGT-2

The zero-promotion Final Production Review remains valid, but passive Strategy
sample accumulation is paused because the Strategy identity itself is biased by
late freeze.

Phase-B SGT-2:

```text
H6 anchors = 2,140
entry-state PULLBACK = 1,965
PULLBACK with causal expansion origin = 1,311
relabel share = 66.7176%

2024 = 71.02%
2025 = 70.31%
2026 = 55.31%
```

Forward SGT-3:

```text
origin events = 671
READY lineage links = 33
links with expansion origin = 19
expansion origin -> entry PULLBACK = 15
share = 78.95%
```

This confirms:

```text
origin Strategy != entry-state Strategy
```

and current Phase-6 identity freeze happens too late for Strategy-origin
promotion.

Next exact repair:

```text
ORIGIN_STRATEGY_PRESERVATION_V1
↓
capture causal origin Strategy before Discovery/Admission loss
↓
persist origin_strategy_matches[] + origin timing/provenance
↓
keep entry_state_strategy separate
↓
do not replace canonical Strategy yet
↓
add exact forward outcome adjudicator:
TP1_FIRST / STOP_FIRST / AMBIGUOUS
↓
rebuild promotion cohort from corrected identity
```

Promotion gate remains frozen:

```text
>=30 decisive exact-plan outcomes / review cell
TP1_FIRST >=65%
separate change-control review
```

Historical SGT evidence is diagnostic and must not be counted toward the
forward promotion gate.


---

# 47. Canonical Strategy Repair Plan — Origin Preservation to Promotion

This section is the canonical implementation plan after Phase-B SGT-2 / SGT-3
confirmed origin-lineage loss.

Do not restart diagnosis from Phase-A. Do not repeat the 2,140-anchor root-cause
exercise unless a regression check is explicitly needed.

## Evidence already accepted

```text
Phase-B H6 anchors = 2,140
entry-state PULLBACK = 1,965
PULLBACK with causal BREAKOUT/MOMENTUM/TREND origin = 1,311
relabel share = 66.71755725%

2024 relabel = 71.02177554%
2025 relabel = 70.31070196%
2026 relabel = 55.31062124%

Forward SGT-3:
READY lineage links = 33
links with expansion origin = 19
expansion-origin -> entry-state PULLBACK = 15
share = 78.94736842%
```

Accepted SGT-2 implementation:

```text
PR #445
SHA = b4211084ca5bfad0d455f48de9203205b590501e
```

The root cause is considered CONFIRMED:

```text
origin Strategy exists before Admission
↓
Discovery / Admission / Entry lifecycle advances
↓
Phase-6 Matrix recomputes later
↓
market often becomes retest / pullback
↓
late Strategy identity freezes as PULLBACK
↓
origin BREAKOUT / MOMENTUM / TREND_FOLLOWING lineage is lost
```

Single-owner arbitration is not the primary cause. The loss occurs before owner
selection.

---

## Repair sequence

### R1 — ORIGIN_STRATEGY_PRESERVATION_V1

This is the next exact task.

Capture Strategy origin before Discovery / Admission can erase it.

Required persisted fields:

```text
origin_strategy_matches[]
origin_strategy_first_seen_at
origin_strategy_last_valid_at
origin_strategy_evidence

origin_pattern_snapshot
origin_matrix_snapshot

selection_overlays:
  relative_strength_vs_btc
  flow
  liquidity
  market_regime
  btc_context
  usdt_d_context

source_snapshot_id
source_snapshot_sha256
closed_bar_cutoff

future_source_read = false
outcome_source_read = false
```

Hard rule:

```text
origin Strategy != entry-state Strategy
```

Example:

```text
origin_primary_strategy = BREAKOUT
entry_state_strategy    = PULLBACK
```

The entry-state strategy may describe execution/retest state but must never
overwrite the preserved origin Strategy.

Required regression:

```text
Given:
  origin Strategy = BREAKOUT
  later READY state = PULLBACK

Then:
  origin Strategy remains BREAKOUT
  entry_state_strategy = PULLBACK

Fail if origin Strategy becomes PULLBACK.
```

R1 must be shadow/research first. No canonical Strategy authority mutation.

---

### R2 — EXACT_LINEAGE_BRIDGE_V1

Carry preserved origin through exact identity lineage:

```text
origin_event_id
↓
opportunity_id
↓
generation_id
↓
market_context_id
↓
entry_plan_id
↓
signal_id
```

Forbidden:

```text
symbol-only join
future join
outcome-based Strategy selection
retrospective nearest-event join without exact generation proof
```

READY research annotation should be able to expose both:

```text
origin_strategy_matches
origin_primary_strategy
origin_first_seen_at

entry_state_strategy
entry_state_observed_at
```

without changing canonical production Strategy yet.

---

### R3 — STRATEGY_OWNER_V2

Origin evidence is intentionally multi-label. Production still requires a
deterministic owner.

Owner V2 must be causal and may use only evidence available at decision time:

```text
origin evidence strength
lane compatibility
strategy-family compatibility
first-seen chronology
pattern completeness
selection-overlay pass
confidence / evidence completeness
```

Forbidden:

```text
future MFE
future TP/SL result
outcome labels
post-decision market movement
```

Owner V2 must be replayed against the frozen Phase-B 2,140 anchors before any
forward promotion cohort starts.

No target distribution is imposed. BREAKOUT / MOMENTUM / TREND / PULLBACK
shares are data-driven.

Special requirement:

```text
MOMENTUM remains UNDER_SPECIFIED after RS-vs-BTC is separated.
```

Momentum technical-pattern semantics must be improved before Momentum can
receive production authority.

Reversal stays fail-closed until causal technical semantics are sufficient.

---

### R4 — EXACT_FORWARD_OUTCOME_ADJUDICATOR_V1

Current PAPER schema:

```text
TP1
INVALID
WAIT
```

is not promotion-compatible.

New exact-plan outcome schema:

```text
TP1_FIRST
STOP_FIRST
AMBIGUOUS
WAIT_MATURITY
```

Every reviewed signal must use immutable:

```text
decision_at
entry
SL
TP1
exact generation
exact plan hash
post-decision price path
```

If TP1 and SL are both touched inside the same candle and intrabar ordering
cannot be proven:

```text
AMBIGUOUS
```

Do not relabel INVALID as STOP_FIRST.

Promotion WR is calculated only from the preregistered decisive schema.

---

### R5 — REBUILD_FORWARD_PROMOTION_COHORT_V1

After R1-R4 are active:

```text
cutover SHA
↓
correct preserved origin identity
↓
deterministic causal owner
↓
exact immutable entry plan
↓
TP1_FIRST / STOP_FIRST / AMBIGUOUS
↓
cell-level forward evidence
```

The existing 2,140 historical anchors remain:

```text
design evidence
causal replay evidence
owner-policy validation evidence
coverage evidence
lookahead-audit evidence
```

They must NOT be counted as forward promotion wins.

---

### R6 — STRATEGY_PROMOTION_REVIEW_V2

Frozen gate remains strict:

```text
>= 30 decisive exact-plan outcomes per review cell
TP1_FIRST >= 65%
exact corrected Strategy identity
no lookahead
no outcome feedback into Strategy identity
temporal / OOS stability
separate production change control
```

Do not lower the gate to make Strategy pass.

Promotion requires a separate PR/change-control review.

---

## Important architectural boundaries

```text
Technical Strategy
↓
Selection overlays
  RS vs BTC
  BTC regime
  USDT.D
  flow
  liquidity
↓
Origin Strategy Preservation
↓
Admission / Setup lifecycle
↓
Entry-state Strategy
↓
Entry Plan
↓
Outcome adjudication
↓
Promotion evidence
```

RS-vs-BTC remains a selection overlay, not Strategy identity.

Do not remove RS blindly. Phase-B SGT-2 shows the full Matrix remains materially
more selective than technical-pattern-only evidence.

---

## Execution order for next sessions

Do not skip ahead.

```text
SESSION 1:
Implement ORIGIN_STRATEGY_PRESERVATION_V1
+ unit/regression tests
+ historical replay parity
+ forward shadow only

SESSION 2:
Implement EXACT_LINEAGE_BRIDGE_V1
+ exact generation propagation to READY research annotation
+ no symbol-only join

SESSION 3:
Design and replay STRATEGY_OWNER_V2
+ Phase-B 2,140 anchor replay
+ distribution/coverage audit
+ no outcome use

SESSION 4:
Implement EXACT_FORWARD_OUTCOME_ADJUDICATOR_V1
+ TP1_FIRST / STOP_FIRST / AMBIGUOUS
+ immutable plan/path provenance

SESSION 5+:
Start new forward promotion cohort
+ accumulate decisive exact-plan samples
+ rerun promotion review only when frozen gates materially change
```

Operational rule remains:

```text
one repair session <= 20 minutes
stop at a safe checkpoint
document DONE / NOT DONE
update Git docs after each accepted repair
```

No production Strategy mutation is authorized by this plan.

---

## R1 closeout — 2026-09-28

`R1_ORIGIN_STRATEGY_PRESERVATION_V1` is implemented and active as a research-only forward shadow.

```text
PR #450
deploy / merge SHA = b7bf02a8b1c5ddfe1acefaac54f5c8b2b49d786f
runtime hash parity = PASS
targeted tests = 19 / 19 PASS
broader Strategy / provenance suite = 78 / 78 PASS
Phase-B replay: 2,140 / 2,140 origins preserved
expansion-origin -> PULLBACK = 1,311
origin overwrite failures = 0
forward pilot exact SGT-3 snapshot parity = PASS
```

R1 now persists the pre-admission multi-label Strategy origin separately from later entry state. Missing market-regime or USDT.D evidence remains explicit `UNAVAILABLE_AT_ORIGIN_SNAPSHOT`; future/outcome data is not used.

The required regression passes:

```text
origin Strategy = BREAKOUT
later entry_state_strategy = PULLBACK
=> origin Strategy remains BREAKOUT
```

Runtime receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_r1_origin_strategy_preservation_v1/R1_DEPLOYMENT_RECEIPT.txt
```

SentinelX-user cron is installed every five minutes with `flock`. Exact deploy first cycle passed, and the first natural scheduler tick was observed as `NOOP_SAME_SOURCE_SNAPSHOT`, confirming the scheduler path without duplicating an origin event.

Safety remains `DECISION_AUTHORITY=NONE`, `EXECUTION_EFFECT=NONE`, and all production/Strategy/Profile/READY/Paper/Telegram/BE/live mutation flags remain false.

### Next exact task

```text
R2_EXACT_LINEAGE_BRIDGE_V1
IMPLEMENT_R2_EXACT_LINEAGE_BRIDGE_V1_NO_PRODUCTION_MUTATION
```

R2 must carry exact identity `origin_event_id -> opportunity_id -> generation_id -> market_context_id -> entry_plan_id -> signal_id`. Symbol-only, future, outcome-based, or retrospective nearest-event joins without exact-generation proof remain forbidden.

Do not repeat SGT2/SGT3 diagnosis. The frozen promotion gate remains >=30 decisive exact-plan outcomes/cell, TP1_FIRST >=65%, historical rows excluded from forward wins, and separate production change control required.

---

## R2 closeout — 2026-09-28

`R2_EXACT_LINEAGE_BRIDGE_V1` is implemented and active as a research-only sidecar.

Accepted implementation:

```text
PR #456
merge/deploy SHA = f69fa37bfdc05d8441d5c8768e3c04d5c58cee27
runtime hash parity = PASS
focused tests = 48 / 48 PASS
broader suite = 95 PASS + 1 pre-existing baseline failure
```

The one broader-suite failure is the existing Canonical READY runner fixture missing `consumer_state`; it reproduces unchanged on exact pre-R2 main `37ff179994973264b3dcb550b20a488f4b78d957` and is not an R2 regression.

R2 now enforces exact lineage semantics:

```text
origin_event_id
→ exact Fresh Rotation source observation proof
→ opportunity_id
→ generation_id + generation_started_at instance proof
→ market_context_id
→ entry_plan_id
→ signal_id
```

The current Unified BS native field is `entry_policy_id`. R2 exposes it under the repair-plan generic name `entry_plan_id` only with an explicit alias marker; the native identity is retained and not silently renamed.

Important live finding: the same deterministic `generation_id` can reappear across lifecycle resets. One current opportunity/generation pair appeared in 11 generation events across multiple dates. Therefore R2 requires `generation_id + generation_started_at` instance proof and rejects a READY that predates that generation instance.

First live cycle:

```text
R1 origin events = 7
exact opportunity bindings = 2
exact generation-instance bindings = 0
READY exact lineage = 0

status:
WAIT_EXACT_OPPORTUNITY = 5
WAIT_POST_ORIGIN_GENERATION = 2
```

This is expected fail-closed behavior, not a failure. The two exact opportunity bindings already had generation instances that began before the R1 Strategy origin, so R2 correctly refused retrospective attachment. The forward bridge remains active and will bind only a post-origin exact generation.

READY research annotation sidecars can expose:

```text
origin_strategy_matches
origin_primary_strategy = null
origin_primary_strategy_status = DEFERRED_TO_R3_STRATEGY_OWNER_V2
origin_first_seen_at
entry_state_strategy
entry_state_observed_at
```

Canonical READY is not mutated.

Safety remains:

```text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
SYMBOL_ONLY_JOIN=false
RETROSPECTIVE_NEAREST_EVENT_JOIN=false
FUTURE_SOURCE_READ=false
OUTCOME_SOURCE_READ=false
PRODUCTION_MUTATION=false
STRATEGY_MUTATION=false
PROFILE_MUTATION=false
READY_MUTATION=false
PAPER_MUTATION=false
TELEGRAM_MUTATION=false
BE_MUTATION=false
LIVE_ORDER_CHANGE=false
```

### Next exact task

```text
R3_STRATEGY_OWNER_V2
DESIGN_AND_REPLAY_R3_STRATEGY_OWNER_V2_NO_PRODUCTION_MUTATION
```

R3 must choose a deterministic causal owner from preserved multi-label origin evidence using only decision-time evidence. Future MFE, TP/SL outcome, post-decision movement, or any R4 outcome label remain forbidden. Phase-B 2,140 anchors must be replayed before production authority review.

---

## R3 closeout — 2026-09-28

`R3_STRATEGY_OWNER_V2` is implemented, replayed, deployed, and active as a research-only forward shadow.

Accepted implementation:

```text
PR #458
runtime import-path hotfix PR #459
deploy SHA = dd9b77969efcac6ebd3642c54c63dada6d0fac3e
runtime hash parity = PASS
focused tests = 43 / 43 PASS
hotfix targeted tests = 23 / 23 PASS
runtime-path smoke = PASS
```

Owner V2 is causal and deterministic. Selection order is:

```text
exact canonical lane required
→ complete origin evidence only
→ Momentum semantic completeness guard
→ meaningful pattern completeness
→ earliest causal origin first_seen
→ technical rule-count specificity tie-break
→ stable Strategy Matrix order final tie-break
```

Forbidden inputs remain absent:

```text
future MFE
TP/SL outcome
post-decision movement
R4 outcome labels
target distribution fitting
```

Full Phase-B replay result:

```text
anchors = 2,140
resolved owners = 2,140
unresolved = 0
multi-candidate anchors = 638
owner differs from later entry-state Strategy = 191

FAST_BREAKOUT = 188
FAST_PULLBACK = 1,497
MEDIUM_BREAKOUT = 91
MEDIUM_PULLBACK = 352
SWING_BREAKOUT = 12

family totals:
BREAKOUT = 291
PULLBACK = 1,849
```

No target distribution was imposed. The replay produced zero Momentum and zero Trend owner rows under this preregistered policy. This does not remove those Strategy families. Momentum remains blocked from promotion authority by the accepted `UNDER_SPECIFIED_AFTER_RS_SPLIT` technical-semantics condition; Trend remains available but did not win the causal same-lane chronology/specificity owner rule in this frozen replay.

Leakage audit:

```text
mutate every historical future_mfe_pct to extreme alternating values
→ owner tuple unchanged for all 2,140 anchors
→ PASS
owner tuple SHA256 = f21bac86201298462b33cf402892ca6dd217e1bcfa28fa45b73aa6f9f8d26d56
```

Historical replay remains owner-policy validation only and does not count as forward promotion evidence.

R2 now has an exact forward chain, allowing a real forward R3 owner:

```text
symbol = ACMUSDT
signal_id = BSP-763f4dfd54688048ab485ede
origin_event_id = 174d0d489ffb81a1b3086305
canonical lane = FAST
owner cell = FAST_PULLBACK
origin_primary_strategy = PULLBACK
status = OWNER_RESOLVED_RESEARCH_ONLY
```

Scheduler is deliberately lightweight:

```text
full 2,140 replay = deploy/review only
cron = every 5 minutes with flock
cron mode = --forward-only
forward-only smoke ≈ 580 ms
natural scheduler cycle = PASS_FORWARD_ONLY
```

The original implementation passed repository tests but failed a real cron-path smoke because `screener_v33` was not importable without interactive `PYTHONPATH`. PR #459 made the R3 script self-contained by adding its repository root to `sys.path`; exact cron-path invocation then passed before runtime activation.

Safety:

```text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
OUTCOME_USED=false
FUTURE_MFE_USED=false
TARGET_DISTRIBUTION_IMPOSED=false
HISTORICAL_ROWS_COUNT_AS_FORWARD_PROMOTION_EVIDENCE=false
PRODUCTION_MUTATION=false
STRATEGY_MUTATION=false
PROFILE_MUTATION=false
READY_MUTATION=false
PAPER_MUTATION=false
TELEGRAM_MUTATION=false
BE_MUTATION=false
LIVE_ORDER_CHANGE=false
SERVICE_RESTART=false
```

### Next exact task

```text
R4_EXACT_FORWARD_OUTCOME_ADJUDICATOR_V1
IMPLEMENT_R4_EXACT_FORWARD_OUTCOME_ADJUDICATOR_V1_NO_PRODUCTION_MUTATION
```

R4 must use immutable exact-plan identity and post-decision price path to produce only `TP1_FIRST / STOP_FIRST / AMBIGUOUS / WAIT_MATURITY`. Same-candle TP1+SL without provable intrabar order remains `AMBIGUOUS`; current legacy `INVALID` must not be silently relabeled as `STOP_FIRST`.

---

## R4 closeout — 2026-09-28

`R4_EXACT_FORWARD_OUTCOME_ADJUDICATOR_V1` is implemented and active as a research-only exact-plan outcome plane.

Accepted implementation:

```text
PR #461
deploy SHA = 10d8a54cf407e7d4bd29dfba45ed3773a87fb5de
runtime hash parity = PASS
focused tests = 39 / 39 PASS
broader outcome + exact-plan suite = 85 / 85 PASS
```

R4 freezes and verifies this exact chain before any market-path observation:

```text
R3 owner
+ R2 exact lineage
+ immutable Canonical READY
+ canonical plan_hash verification
↓
exact decision_at
exact entry
exact structural SL
exact TP1
exact opportunity_id
generation_id + generation_instance_id
market_context_id
entry_plan_id
signal_id
```

Outcome schema is frozen to:

```text
TP1_FIRST
STOP_FIRST
AMBIGUOUS
WAIT_MATURITY
```

R4 never reads legacy PAPER `TP1 / INVALID / WAIT`, and legacy `INVALID` is never relabelled as `STOP_FIRST`.

### Market-path contract

Settlement uses Binance Spot public closed `1m` klines. The partially elapsed decision candle is excluded, so no pre-decision price movement can leak into outcome adjudication.

```text
first eligible evidence = first full closed 1m candle after decision_at
TP1 only touched first  -> TP1_FIRST
SL only touched first   -> STOP_FIRST
TP1 + SL same closed 1m -> AMBIGUOUS
neither                 -> WAIT_MATURITY
```

No forced maturity horizon was invented because the canonical R4 handoff specifies no terminal time horizon. `WAIT_MATURITY` persists until exact first-touch evidence becomes available.

Kline evidence is contiguous and fail-closed. Current Binance REST contract supports `1m`, maximum limit 1000, explicit open/close time, and request weight 2. R4 processes at most four candidates per five-minute cycle, bounding added request weight to 8/cycle.

### R4 cohort boundary

Runtime activation:

```text
R4 activated_at = 2026-09-28T03:04:39.708076Z
```

Only exact plans whose `decision_at >= activated_at` are marked promotion-cohort eligible. Earlier exact plans may be used only as R4 validation evidence.

The existing ACMUSDT exact chain is therefore explicitly validation-only:

```text
signal_id = BSP-763f4dfd54688048ab485ede
owner = FAST_PULLBACK
entry = 0.290
SL = 0.284
TP1 = 0.302
promotion_cohort_eligible = false
outcome = WAIT_MATURITY
MFE at first runtime cycle = +3.10344828%
MAE at first runtime cycle = -1.37931034%
cycle errors = 0
```

It must not become an R5 promotion win after the fact.

### Safety

```text
DECISION_AUTHORITY=NONE
EXECUTION_EFFECT=NONE
LEGACY_PAPER_OUTCOME_READ=false
INVALID_RELABELLED_AS_STOP_FIRST=false
OUTCOME_FEEDBACK_TO_STRATEGY=false
HISTORICAL_ROWS_COUNT_AS_FORWARD_PROMOTION_EVIDENCE=false
PRODUCTION_MUTATION=false
STRATEGY_MUTATION=false
PROFILE_MUTATION=false
READY_MUTATION=false
PAPER_MUTATION=false
TELEGRAM_MUTATION=false
BE_MUTATION=false
LIVE_ORDER_CHANGE=false
SERVICE_RESTART=false
```

### Next exact task

```text
R5_REBUILD_FORWARD_PROMOTION_COHORT_V1
INITIALIZE_R5_REBUILD_FORWARD_PROMOTION_COHORT_V1_POST_R4_CUTOVER
```

R5 must start a new cohort after the R4 cutover and may count only post-cutover exact plans with corrected R1 origin, R2 lineage, R3 owner, and R4 terminal schema. Pre-R4 validation rows and the 2,140 historical anchors remain excluded from forward promotion wins.

### R4 natural scheduler verification

```text
natural scheduler observed_at = 2026-09-28T03:05:01.891836Z
cycle = PASS
new registrations = 0
cycle errors = 0
ACMUSDT remains WAIT_MATURITY
```

The cron path therefore preserves the frozen R4 activation boundary and does not duplicate the pre-cutover validation registration.

---

## R4.1 closeout — unified TP-depth + Profile evidence

R4.1 was inserted before R5 to avoid repeating the same forward market-path work for Strategy precision, target-depth and Profile evaluation.

Accepted runtime:

```text
PR #463
deploy SHA = 51ab5c44f633254b1b0a964438d4b0fd4a12bc27
R4.1 activated_at = 2026-09-28T03:27:42.367754Z
75 / 75 combined tests PASS
first-cycle runtime = 216 ms
network fetch = 0
cycle errors = 0
```

One row now carries:

```text
corrected R3 Strategy owner
+ R4 first-edge outcome
+ immutable TP1..TP10 ladder
+ highest_tp_hit / target_leader
+ per-target hit time
+ MFE / MAE / later invalidation
+ causal aligned Profile annotation
+ exact A2 1h..7d horizons and threshold timing
```

Profile evidence is counted only when it is pre-decision and aligned to the corrected R3 Strategy/Lane. Misaligned Profile labels are retained for forensic visibility but excluded from Profile evaluation.

R4.1 reads the existing A2 closed-1m cache, so it does not duplicate Binance requests. The new R5 cohort boundary is the R4.1 activation time, not the earlier R4 activation.

Next task:

```text
R5_REBUILD_FORWARD_PROMOTION_COHORT_V1
INITIALIZE_R5_REBUILD_FORWARD_PROMOTION_COHORT_V1_FROM_R4_1_CUTOVER
```
---

## R5 closeout — rebuilt forward promotion cohort

R5 is implemented and active from the R4.1 cutover.

```text
implementation PR = #467
deploy SHA = 6a1578225d958dfda52c4d19678d2ee87c23f823
runtime hash parity = PASS
combined regression = 96 / 96 PASS
first-cycle runtime = 136 ms
network / market fetch = 0
```

Cohort membership is frozen before outcome use from R4.1 immutable registrations only:

```text
r5_cohort_eligible = true
R4 promotion eligible = true
decision_at >= 2026-09-28T03:27:42.367754Z
exact R1/R2/R3/R4/R4.1 identity
↓
immutable R5 member
↓
only then join current R4.1 outcome / TP-depth / Profile / A2 horizon
```

Historical rows, pre-cutover validation rows, outcome-visible retrospective joins, and the 2,140 replay anchors cannot enter membership.

The R5 matrix tracks all 14 Strategy cells. Frozen review gate remains:

```text
>= 30 decisive exact-plan outcomes / cell
TP1_FIRST >= 65%
Strategy semantics eligible
exact corrected Strategy identity
no lookahead
no outcome feedback into membership or Strategy/Profile identity
```

Passing the gate means review eligible only. Automatic promotion remains false.

R5 also aggregates from the same unified evidence row:

```text
highest_tp_hit / target_leader
TP1..TP10 reach and conversion
Profile outcome summaries when causal/aligned
A2 mature-horizon MFE / MAE / close-return summaries
```

This does not create separate TP or Profile cohorts and adds no Binance request.

First production-path R5 cycle:

```text
R4.1 registrations = 1
R5 eligible source registrations = 0
R5 members = 0
decisive = 0
integrity errors = 0
cycle errors = 0
cells passing gate = 0
```

The empty cohort is expected and correct: ACMUSDT predates the R4.1 cutover and remains validation-only.

### Current next step

```text
R6_STRATEGY_PROMOTION_REVIEW_V2
status = WAIT_R5_FORWARD_SAMPLE
do not run promotion review until a review cell reaches >=30 decisive exact-plan outcomes
```
---

## Final Live UI V3 production closeout — 2026-10-01

- Status: DEPLOYED / PASS.
- Deployed exact SHA: `39cef3323544bdf27e0e3023af4b9a620c19ebfc`.
- Previous presentation: `4388badf404322f3072fd3e8878c0c29f17acc40`.
- Current presentation: `39cef3323544bdf27e0e3023af4b9a620c19ebfc`.
- Receipt: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FINAL_LIVE_UI_V3_FUI8-39cef332-20261001T042134Z/deploy.receipt.txt`.
- Rollback: `/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_FINAL_LIVE_UI_V3_FUI8-39cef332-20261001T042134Z/rollback.sh`.
- Stage/release parity: 21/21 PASS; runtime-source parity PASS.
- Final focused regression: 150/150 PASS.
- Independent warm audit: root p50 1.88 ms; compact root 11.89 ms; mover 9.79 ms; Candidate Detail 2.36 ms; warm mover age 93 ms.
- Runtime safety after cutover: Unified BS active, Signal Dev PAPER active, BE timers 0; BS/PAPER/BE/LIVE-order authority unchanged.
- `fresh-rotation-web.service` is active/running with `Result=success`, `ExecMainStatus=0`.
- SentinelX cannot read journal text due journal-group permissions; this is an observability limitation only because receipt, systemd state, exact release parity, and independent HTTP acceptance all pass.
- Do not redeploy merely because later documentation commits move `main`; production remains intentionally pinned to deployed SHA `39cef3323544bdf27e0e3023af4b9a620c19ebfc`.

---

## Market Movers Top-10 height fix — 2026-10-01

Desktop Market Movers previously capped each Gainer/Loser table at 220px even though the renderer is already bounded to Top 10. The source fix removes the desktop vertical cap so all 10 rows are visible, while <=900px remains bounded to 320px with scroll. CSS asset is `10a34`. Ranking/data semantics and Binance stream ownership are unchanged. Exact-SHA root cutover is prepared at `deploy/market_mover_top10_height_v1/cutover.sh`.

### Market Movers Top-10 first cutover retry note

The first root cutover attempt failed safely in SOURCE PREFLIGHT because ordinary `grep -q` treated the literal JS `[]` in `slice(0, 10)` as an invalid regex. No runtime cutover occurred. The deployment script is corrected to fixed-string `grep -Fq --`; after merge use the new exact SHA, not the failed `74c83678...` SHA.

### Market Movers Top-10 height production closeout

Deployment `51f50d45d04d7a0dc3420e10704cac06c844515f` PASS. Desktop Market Movers now exposes all Top 10 Gainers and Top 10 Losers simultaneously; mobile remains bounded/scrollable. Independent audit verified 10/10 rows for 1H, 4H and 24H, app.css 10a34, mover age 210ms, backend stream=1, browser stream=0, exact release parity 21/21, Unified BS/PAPER timers active, and BE timers=0. No trading authority or ranking semantics changed.

---

## Comparison no-scroll + equal Market Movers row height — 2026-10-01

Source fix prepared from latest main. Desktop Trade Decision Board and Rotation Candidates now expand to their bounded row counts without internal horizontal/vertical scroll; <=620px retains a bounded scroll fallback. Market Movers Gainer/Loser body rows share a fixed 27px height so both cards align visually. CSS asset is `10a35`. Trading/data authority and Market Movers ranking semantics remain unchanged. Exact-SHA cutover script: `deploy/comparison_noscroll_equal_movers_v1/cutover.sh`.

### Comparison no-scroll + equal Market Movers production closeout

Deployment `babb063955cbdb80d73413f0aa6bfe1f57460b62` PASS. Desktop Trade Decision Board and Rotation Candidates now use auto-height with no internal horizontal/vertical scroll; mobile retains bounded fallback scrolling. Market Movers Gainer/Loser body rows share 27px height. Independent audit verified Rotation rows=10, Market Movers 10/10 for 1H/4H/24H, CSS 10a35, mover age 34ms, backend stream=1, browser stream=0, exact release parity 21/21, Unified BS/PAPER timers active, and BE timers=0. No trading authority or ranking semantics changed.


---

## Sonar Early Evidence Bridge current status — 2026-10-01

The dedicated repair plan is now past SEB-0.

```text
SEB-0 read-only HEMI/MOVR audit = COMPLETE / PASS
audit doc =
docs/plans/SPOT_V4_SONAR_EARLY_EVIDENCE_BRIDGE_SEB0_AUDIT_20261001.md
```

Key diagnosis:

- external CoinSonar evidence is persisted and exposed through `/api/v2/external-intel`, but is not admitted into the Trade Decision Board candidate universe;
- current Internal Sonar can support/annotate a candidate already present in Rotation/BS, but does not itself originate a Decision Board row;
- retained Micro/Threshold state cannot causally prove the exact Oct-1 episode-first internal timestamp for HEMI or MOVR;
- source event time and runtime ingestion time must remain distinct.

No trading authority changed.

Do **not** repeat SEB-0 unless source/runtime materially changes.

Next exact task:

```text
SEB-1 — EARLY EVIDENCE LEDGER V1
```

Continue to obey the dedicated repair plan before implementation.


---

## Sonar Early Evidence Bridge status — SEB-1 complete — 2026-10-01

```text
SEB-0 = COMPLETE / PASS
SEB-1 = SOURCE COMPLETE / MERGED
implementation PR = #563
merge SHA = 1fa88cdb1bd2eefc09494909769a91ddf24b3721
production activation = DEFERRED_TO_SEB7
```

SEB-1 adds the bounded `SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1` source contract.
The bridge preserves source event time, runtime ingestion time and bridge
first-seen time separately. Exact internal episode-first timing remains null
when not causally available. No Decision Board or Candidate Detail integration
has been performed.

Do not repeat SEB-0/SEB-1 unless their source contract changes.

Next exact task:

```text
SEB-2 — CURRENT BS CAUSAL JOIN
```

Continue from the dedicated repair plan and the SEB-1 closeout document.


---

## Sonar Early Evidence Bridge status — SEB-2 complete — 2026-10-01

```text
SEB-0 = COMPLETE / PASS
SEB-1 = SOURCE COMPLETE / MERGED
SEB-2 = SOURCE COMPLETE / MERGED

SEB-2 implementation PR = #567
SEB-2 merge SHA = af7aafe6d35fbb9655b300a3709401f4c7f7f84a
production activation = DEFERRED_TO_SEB7
```

The Early Evidence Ledger can now causally attach an episode to current
canonical BS identity when source freshness and episode relationship are
provable. It does not manufacture identity, plan geometry or READY.

Important SEB-2 guards:

```text
source freshness <= 15m
symbol-only current join = FORBIDDEN
pre-opportunity join window = <= 6h
generation instance includes started_at
new generation requires post-start evidence
exact qualification/plan tuple required
future reads = FORBIDDEN
outcome reads = FORBIDDEN
```

Do not repeat SEB-0/1/2 unless their source contract changes.

Next exact task:

```text
SEB-3 — TRADE DECISION BOARD BRIDGE
```

SEB-3 scope is presentation/attention admission only.
External-only evidence may surface as WATCH/DETECTED with
`WAIT CURRENT BS QUALIFICATION`. External evidence alone must not create
NEAR ENTRY, ENTRY NOW, READY, PAPER, Telegram, BE or LIVE behavior.
Candidate Detail remains SEB-4.


---

## Sonar Early Evidence Bridge status — SEB-3 complete — 2026-10-01

```text
SEB-0 = COMPLETE / PASS
SEB-1 = SOURCE COMPLETE / MERGED
SEB-2 = SOURCE COMPLETE / MERGED
SEB-3 = SOURCE COMPLETE / MERGED

SEB-3 implementation PR = #570
SEB-3 merge SHA = cde9c1124994f05cfb95533789f8986a9946fb05
production activation = DEFERRED_TO_SEB7
```

The existing Trade Decision Board now has a source contract for
`early_evidence_candidates` while preserving BS/READY authority.

External-only:

```text
FAST
WATCH or DETECTED
WAIT CURRENT BS QUALIFICATION
```

External-only cannot create NEAR ENTRY, ENTRY NOW or READY.

HEMI-class current Rotation rows receive Early Evidence annotations instead of
duplicates. MOVR-class symbols that are absent from Rotation but have current
causal BS context may appear as FAST/WATCH attention rows.

Do not repeat SEB-0/1/2/3 unless the source contract changes.

Next exact task:

```text
SEB-4 — CANDIDATE DETAIL
```

SEB-4 must remain explanation/presentation-only and must not modify canonical
entry qualification, READY, PAPER, Telegram, BE or LIVE behavior.


---

## External Intelligence transient source-health repair — 2026-10-01

A transient SonarV2 `CoinTrendz Whale Hunter = ERROR` was investigated.

Diagnosis:

```text
permanent upstream failure = NO
parser failure              = NO evidence
current source status       = FRESH
old collector timeout       = 12s / single attempt
observed direct fetch       = HTTP 200, with some requests ~12.2-12.3s
root cause                  = transient network/upstream latency + brittle single-attempt collector
```

Source repair:

```text
timeout = 15s
max attempts = 2
health metadata:
- fetch_attempts
- recovered_after_retry
- last_fetch_error
```

SonarV2 source code also adds retry/error detail to Source Health tooltips and
uses `live-v2.js?v=2`.

No trading authority changes.

Canonical repair note:

```text
docs/plans/SPOT_V4_EXTERNAL_INTEL_SOURCE_HEALTH_RETRY_FIX_20261001.md
```

SEB program remains:

```text
next exact task = SEB-4 — Candidate Detail
```


### External Intelligence retry runtime closeout

The collector-side fix is now active from exact Git SHA:

```text
a838f253652f7b9a7878296fdc09e66f4bbff2fc
```

Receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_EXTERNAL_INTEL_RETRY-a838f253-20261001T165943Z/deploy.receipt.txt
```

Post-cutover:

```text
CoinTrendz Whale Hunter = FRESH
sources_error = 0
runtime hash parity = PASS
BS timer = active
PAPER timer = active
BE timers enabled = 0
```

No service restart and no trading authority change.

The merged SonarV2 tooltip enhancement remains source-only until the next
presentation exact-SHA cutover; it is not required for collector resilience.


---

## Sonar Early Evidence Bridge status — SEB-4 complete — 2026-10-01

```text
SEB-0 = COMPLETE / PASS
SEB-1 = SOURCE COMPLETE / MERGED
SEB-2 = SOURCE COMPLETE / MERGED
SEB-3 = SOURCE COMPLETE / MERGED
SEB-4 = SOURCE COMPLETE / MERGED

SEB-4 implementation PR = #578
SEB-4 merge SHA = f23259eccc3350cba7aadcafc2de83da1bd50a95
validation = 158 / 158 PASS
production activation = DEFERRED_TO_SEB7
```

Candidate Detail now explains:

```text
external first / peak / persistence
internal first availability / peak / current
current BS candidate / gate
Entry Now yes/no
main reason
next condition
```

Hard boundaries:

```text
internal first timestamp is never guessed
Early Evidence-only remains attention-only
mirror READY is not entry authority
ENTRY NOW still requires current real READY plan geometry
no synthetic Entry / SL / TP
```

Important SEB-5 starting fixture:

```text
HEMI
bridge mirror = CANONICAL_READY / plan_available / ready
presentation exact READY geometry = absent at SEB-4 live probe
Candidate Detail = Entry Now NO
reason = READY MIRROR · PLAN GEOMETRY NOT AVAILABLE
```

Do not repair this mismatch inside Candidate Detail. Audit the exact source
handoff in SEB-5.

Next exact task:

```text
SEB-5 — MISMATCH AUDIT
```

SEB-5 remains read-only/audit-first. Do not relax qualification, anti-chase or
READY authority while classifying the mismatch.


---

## Sonar Early Evidence Bridge status — SEB-5 audit complete — 2026-10-02

```text
SEB-0 = COMPLETE / PASS
SEB-1 = SOURCE COMPLETE / MERGED
SEB-2 = SOURCE COMPLETE / MERGED
SEB-3 = SOURCE COMPLETE / MERGED
SEB-4 = SOURCE COMPLETE / MERGED
SEB-5 = READ-ONLY AUDIT COMPLETE / REPAIR REQUIRED

production Early Evidence activation = DEFERRED
```

Canonical audit:

```text
docs/plans/SPOT_V4_SONAR_EARLY_EVIDENCE_BRIDGE_SEB5_AUDIT_20261002.md
```

Critical architecture result:

```text
Canonical BS READY
= immutable BS plan exists

PAPER READY / OPEN
= downstream consumer has admitted/persisted the plan and lifecycle is active

these are not the same state
```

HEMI:

```text
external detection = YES
internal detection = YES
canonical plan = READY + full geometry
PAPER admission = SUPPRESSED
reason = SONAR_DECISION_MISSING
current FAST episode = NONE
ready_pending_positions = absent by design
```

Thus HEMI is not a detection miss and not a missing-plan case.

The defect is that Candidate Detail does not yet receive the exact PAPER
consumer reason, so the SEB-4 generic READY-mirror explanation is incomplete.

MOVR:

```text
current market = 1H pullback / 4H+24H major mover
current BS = WAIT_ENTRY_POLICY
blocker = PHASE5_NOT_ENTRYABLE
current Sonar = WAIT_RECLAIM / NOT ACTIONABLE
historical READY revalidation = safely suppressed
opportunity identity change = causal rebind with old binding archived
```

Top-Mover audit:

```text
44 unique current 1H/4H/24H Top-10 mover symbols
44 explicit audit classifications
0 unknown
```

Do not loosen gates, increase Sonar capacity, or expose canonical geometry as
ENTRY NOW to solve the presentation mismatch.

Next exact task:

```text
SEB-5R — Consumer-State Mismatch Explanation Bridge
```

SEB-5R is presentation/explainability-only. It must exact-identity join the
PAPER consumer state and reasons without changing BS, READY, PAPER, Telegram,
BE or LIVE authority.


---

## Sonar Early Evidence Bridge status — SEB-5R complete — 2026-10-02

```text
SEB-0  = COMPLETE / PASS
SEB-1  = SOURCE COMPLETE / MERGED
SEB-2  = SOURCE COMPLETE / MERGED
SEB-3  = SOURCE COMPLETE / MERGED
SEB-4  = SOURCE COMPLETE / MERGED
SEB-5  = READ-ONLY AUDIT COMPLETE
SEB-5R = SOURCE COMPLETE / VALIDATED
SEB-6  = NEXT
SEB-7  = DEPLOY STAGE / NOT STARTED

production Early Evidence activation = DEFERRED
```

SEB-5R introduces only a bounded consumer explanation block:

```text
SPOT_V4_CONSUMER_STATE_EXPLANATION_V1
```

It exact-joins:

```text
signal_id
+ opportunity_id
+ generation_id
+ symbol
```

and can explain:

```text
canonical plan/READY state
canonical geometry availability
PAPER admission state
PAPER position state
PAPER rejection reasons
FAST admission lifecycle
current FAST episode
pending-decision state
consumer actionability state
```

without creating any entry, invalidation, target, READY or PAPER state.

Current live HEMI read-only acceptance:

```text
CANONICAL_READY
geometry available
PAPER SUPPRESSED
SONAR_DECISION_MISSING
current FAST episode NONE
ENTRY NOW NO
```

Current MOVR is not READY and does not inherit historical pending state.

Validation:

```text
124 / 124 PASS
Node syntax PASS
Python compile PASS
git diff --check PASS
```

No runtime service was restarted and Early Evidence production activation is
still deferred to SEB-7.

Next:

```text
SEB-6 — freeze a forward cohort and validate lead-lag / false-attention quality.
Do not tune thresholds from the same cohort.
```


### SEB-5R final Git provenance

```text
PR=#581
SOURCE_COMMIT=a36ceac2c5dffc35b5df72b306de545e0a506b73
MERGE_SHA=1556529d33b30a4ea870bd0313dfbdad41ff3c4b
STATUS=MERGED
RUNTIME_ACTIVATION=NO
```


---

## Sonar Early Evidence Bridge status — SEB-6 source complete — 2026-10-02

```text
SEB-0  = COMPLETE / PASS
SEB-1  = SOURCE COMPLETE / MERGED
SEB-2  = SOURCE COMPLETE / MERGED
SEB-3  = SOURCE COMPLETE / MERGED
SEB-4  = SOURCE COMPLETE / MERGED
SEB-5  = READ-ONLY AUDIT COMPLETE
SEB-5R = SOURCE COMPLETE / MERGED
SEB-6  = SOURCE COMPLETE / PREREGISTERED
SEB-7  = NEXT / EXACT-SHA ACTIVATION

production forward cohort = NOT STARTED
```

SEB-6 adds:

```text
SPOT_V4_EARLY_EVIDENCE_FORWARD_VALIDATION_V1
```

with immutable post-activation cohort registration:

```text
external_first_seen_at >= activation_watermark
```

and explicitly forbids:

```text
historical backfill as forward
same-cohort threshold tuning
automatic promotion
```

The source reuses the existing external-intelligence cycle; no additional timer
is shipped.

Isolated VPS acceptance proved the anti-backfill boundary:

```text
352 existing episodes
→ 0 forward registrations
```

Validation:

```text
61 / 61 PASS
isolated VPS probe PASS
runtime mutation NO
```

Next exact task:

```text
SEB-7
merge/exact SHA validation
→ immutable release
→ research/presentation-only activation
→ first real forward watermark
→ parity/runtime acceptance
→ receipt
→ post-deploy docs
```


### SEB-6 final Git provenance

```text
PR=#585
SOURCE_COMMIT=1d46faa916efd397f73903ac5d40610418521665
MERGE_SHA=c53cb59d534e9013686a79bc5a351de339c84129
STATUS=MERGED
RUNTIME_ACTIVATION=NO
FORWARD_COHORT_STARTED=NO
NEXT=SEB-7
```


---

## SEB-7 predeploy status — root cutover required — 2026-10-02

```text
DEPLOY_PR=#588
DEPLOY_SHA=dd4fbc3c438d3fd35e7dded28f3e6a4b7a6d3947

DETACHED_CORE=40/40 PASS
DETACHED_UI=21/21 PASS
CORE_STAGE_PARITY=6/6 PASS
WEB_STAGE_PARITY=21/21 PASS
PRESENTATION_READ_ONLY_PREFLIGHT=PASS

RUNTIME_CHANGE=NO
SEB7_COMPLETE=NO
BLOCKER=ROOT_REQUIRED
```

SentinelX cannot execute the required root cutover because its sudo allowlist
does not include `fresh-rotation-web.service` restart or the full SEB-7
installer.

Canonical operator handoff:

```text
docs/plans/SPOT_V4_SONAR_EARLY_EVIDENCE_BRIDGE_SEB7_ROOT_CUTOVER_HANDOFF_20261002.md
```

Do not partially deploy the core research files through safe-edit.

Run the single exact-SHA cutover command from that handoff, then audit the
generated receipt and only afterwards write the final SEB-7 closeout.


### SEB-7 retry V2 exact SHA

```text
INITIAL_ATTEMPT_SHA=dd4fbc3c438d3fd35e7dded28f3e6a4b7a6d3947
INITIAL_ATTEMPT=SAFE_ROLLBACK
FAILED_WATERMARK=2026-10-01T22:52:01.846050Z
FAILED_WATERMARK_REUSE=FORBIDDEN

RETRY_FIX_PR=#590
RETRY_DEPLOY_SHA=8d5dffa1a93d0661388916586848bacbba306d40

DETACHED_UI_SEB7=24/24 PASS
DETACHED_CORE=40/40 PASS
CORE_STAGE_PARITY=6/6 PASS
WEB_STAGE_PARITY=21/21 PASS
PRESENTATION_READ_ONLY_PREFLIGHT=PASS

RUNTIME_CHANGE_AFTER_ROLLBACK=NO
ROOT_CUTOVER_REQUIRED=YES
```

Use only the retry V2 command recorded in the canonical SEB-7 root handoff.


---

## Sonar Early Evidence Bridge — SEB-7 FINAL — 2026-10-02

```text
SEB-0  = COMPLETE / PASS
SEB-1  = COMPLETE / MERGED
SEB-2  = COMPLETE / MERGED
SEB-3  = COMPLETE / MERGED
SEB-4  = COMPLETE / MERGED
SEB-5  = COMPLETE / AUDITED
SEB-5R = COMPLETE / MERGED
SEB-6  = COMPLETE / FORWARD VALIDATOR PREREGISTERED
SEB-7  = COMPLETE / EXACT-SHA PRODUCTION ACTIVATED

FINAL_DEPLOY_SHA=8d5dffa1a93d0661388916586848bacbba306d40
FINAL_STATUS=PASS_SEB7_EARLY_EVIDENCE_EXACT_SHA_CUTOVER
```

Canonical final closeout:

```text
docs/plans/SPOT_V4_SONAR_EARLY_EVIDENCE_BRIDGE_SEB7_FINAL_CLOSEOUT_20261002.md
```

Production forward watermark:

```text
2026-10-01T23:09:25.097436Z
```

The failed first-attempt watermark `2026-10-01T22:52:01.846050Z` is invalid
and excluded from the cohort.

Post-deploy:

```text
core runtime hash parity=6/6 PASS
web runtime hash parity=21/21 PASS
watermark persistence after later cycles=PASS
historical backfill as forward=NO
live HTTP authority=PASS

Unified BS timer=active
PAPER timer=active
BE timers enabled=0

Early Evidence runtime=ACTIVE
Forward validator runtime=ACTIVE
Current forward verdict=KEEP_SHADOW / WAIT_FORWARD_SAMPLE
```

Do not tune thresholds against this forward cohort.

Next operational action is evidence collection until the existing
`MIN_REVIEW_RESOLVED_6H=30` review gate is reached.


### SEB-7 final Git provenance

```text
CLOSEOUT_PR=#592
CLOSEOUT_SOURCE=8f7ff8abc0c6b946a6f5d8f0c7a8037a447b1e41
CLOSEOUT_MERGE_SHA=bcc9cd6e9c06c5402e2a2e479fe2bfdb3f5c290f
RUNTIME_DEPLOY_SHA=8d5dffa1a93d0661388916586848bacbba306d40
STATUS=FINAL_PASS
```


### P1 evidence-semantics correction — 2026-10-02

A deeper post-review forensic found that P1.1/P1.2 require bounded evidence
repairs before their statistics are used for a new policy experiment.

P1.1 FAST Admission:

```text
47 decisive rows
median fill vs planned entry   = +2.1377%
median TP1 remaining from fill = +2.1725%
TP1 remaining <4%              = 37/47
TP1 remaining <=0%             = 4/47
reported TP1 with >=4% remaining from fill = 4/30
```

All TP1 timestamps were post-admission, so this is not outcome backfill. The
issue is actual-fill edge erosion against older immutable plan geometry.
Current TP1 rate must not be interpreted as realistic captured +4% from fill.

P1.2 False Negative:

```text
current active decision coverage = 6/6 = 100%
active missing                   = 0
raw SONAR_DECISION_MISSING       = 719 historical inactive rows
```

Primary Signal Dev builds false-negative registrations before same-cycle Sonar
qualification/entry-decision sidecars. The registration classification is then
kept immutable while price/outcome updates continue. Therefore
`DECISION_MISSING` means registration-phase decision unavailable until an exact
decision reconciliation proves otherwise.

Next exact task:

```text
P1.1R ACTUAL-FILL CAPTURE SEMANTICS
+
P1.2R EXACT DECISION RECONCILIATION
```

No admission threshold, READY, PAPER, Telegram, BE or LIVE rule changes are
authorized by this correction.

### P1.5 Sonar→BS conversion forensic — 2026-10-02

Same-wave fixtures `SAND/MANA/ENJ/MINA/AXS/ALGO` were audited end-to-end from internal Sonar through Signal Dev.

Key result:

```text
internal Sonar detection = PASS for all six
global Sonar threshold defect = NOT PROVEN
persistent conversion gap = PROVEN BY FIXTURES
direct gate relaxation = REJECTED
```

SAND is the positive control: exact opportunity/generation continuity → entryable → qualified → target/exit → Canonical READY → PAPER signal.

MANA, ENJ, MINA and AXS are distinct missed-conversion fixtures. ALGO is different: it emitted Canonical READY but FAST Strength-First PAPER admission suppressed it; available post-IGNITION MFE was only about +2.15%, so this is not evidence to remove that consumer gate.

Matched negative ARMED controls (COTI/PENDLE/PYTH/GRT) remained below +4% within 6h, so `ARMED`/`IGNITION` cannot become automatic entry authority.

Next exact task:

```text
P1.5 SONAR→BS CONVERSION ATTRIBUTION V1
```

Reuse existing SEB/P1 evidence. No new scheduler or market request. Measure exact stage continuity and latency from BUILDING/ARMED/IGNITION through opportunity/generation/entryable/qualified/READY/PAPER, plus bounded +4/+8 MFE/MAE.

Canonical forensic:
`docs/plans/SPOT_V4_SONAR_TO_SIGNAL_CONVERSION_FORENSIC_V1_20261002.md`

### P1.5 Sonar→BS Conversion Attribution V1 — source checkpoint — 2026-10-02

Implementation is source-complete and predeploy-validated.

```text
model = SPOT_V4_SONAR_BS_CONVERSION_ATTRIBUTION_V1@1.0.0
cohort = forward-only, max 60
review gate = 30 resolved 6h
historical backfill = NO
new market request = NO
new scheduler = NO
symbol-only BS join = NO
automatic promotion = NO
```

The sidecar is chained after existing SEB forward validation inside the current External Intelligence sidecar. It reuses exact SEB +4/+8/MFE/MAE evidence and attributes exact opportunity/generation/entry/qualification/READY/PAPER progression.

Predeploy:

```text
focused P1.5 + SEB tests = 14/14 PASS
expanded zero-arg regression = 42/42 PASS
external tmp_path fixture tests = 2/2 PASS
py_compile = PASS
isolated production-source dry-run = PASS
first isolated cohort = 0 (expected no backfill)
runtime ≈ 0.92s
```

Runtime cutover remains pending exact merged SHA.

Canonical release:
`docs/releases/SPOT_V4_P1_5_SONAR_BS_CONVERSION_ATTRIBUTION_V1.md`

### P1.5 production runtime handoff — 2026-10-02

Exact SHA `7006b2904e8ebe82b973f6b664f94ef5d1d66ceb` is production-active for the P1.5 research sidecar.

```text
runtime compile/parity = PASS / 3-of-3
natural Unified BS cycle = PASS
activation watermark = 2026-10-02T10:44:55.234722Z
cohort = 0
verdict = WAIT_FORWARD_SAMPLE
historical backfill = PASS / none
Evidence Registry = 14 fresh / 0 stale / 0 broken
A2 = FRESH / 1328 rows
Signal Dev lifecycle errors = 0
```

Engineering implementation/deployment is complete. Forward validation is still `ACTIVE_COLLECTING`; the next evidence milestone is the first naturally eligible post-watermark registration, then continued collection toward 30 resolved-6h rows.


Chart Layout V1 production closeout:

~~~text
FINAL_STATUS = PASS_CHART_LAYOUT_V1_EXACT_SHA_CUTOVER
DEPLOY_SHA = 95c89ca34e4b2a62c7d834d2bc58ffa7f250bd59
CURRENT_PRESENTATION = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/95c89ca34e4b2a62c7d834d2bc58ffa7f250bd59
ROLLBACK_TARGET = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/4ec279660cfb5f07843e7e757dcd8cb72c6736e3
COLD_WARMUP_ATTEMPT_1 = PASS 23.984s
STAGE_PARITY = 32/32 PASS
RELEASE_PARITY = 32/32 PASS
PRODUCTION_RENDERED_GEOMETRY = PASS
C:A WIDTH RATIO = 2.000031417889346
UNICODE_SYMBOL_PRESERVED = PASS
ALERT1_ALERT2_PRESERVED = PASS
CW5_OVERLAYS_PRESERVED = PASS
SEB_WATERMARK_PRESERVED = PASS
~~~

ALERT-3 remains HOLD.

### Candidate Workspace Lightweight Charts V1 — production closeout — 2026-10-03

Renderer migration only:

~~~text
custom canvas renderer -> TradingView Lightweight Charts 5.2.1
local vendored standalone bundle
no CDN runtime dependency
~~~

Preserved:

~~~text
5M top-left / 15M bottom-left / 1H full-height right
5M/15M/30M/1H/4H/1D selectors
SnR
HH/HL/LH/LL
Unicode symbols
ALERT-1 / ALERT-2
browser Binance connections = 0
~~~

Interactive chart behavior now includes wheel zoom, drag pan, pinch zoom, price/time scale drag and crosshair.

Validation:

~~~text
scoped regression = 84/84 PASS
Chromium desktop = PASS
Chromium mobile = PASS
wheel zoom = PASS
drag pan = PASS
vendor transfer ~= 63 KB compressed
~~~

No BS/READY/PAPER/Telegram/BE/LIVE or alert-semantic mutation.
Production deploy = PASS_EXACT_SHA_febf84d2f496ab49d75760943e415c13f5471cd4.
ALERT-3 remains HOLD.



Lightweight Charts V1 production closeout:

~~~text
FINAL_STATUS = PASS_LWC_V1_EXACT_SHA_CUTOVER
DEPLOY_SHA = febf84d2f496ab49d75760943e415c13f5471cd4
CURRENT_PRESENTATION = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/febf84d2f496ab49d75760943e415c13f5471cd4
ROLLBACK_TARGET = /home/coin_screener_v4_0_0_rc1_1/presentation/releases/95c89ca34e4b2a62c7d834d2bc58ffa7f250bd59
RECEIPT = /home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/SPOT_V4_CANDIDATE_WORKSPACE_LWC_V1-febf84d2-20261002T221810Z/deploy.receipt.txt
PRODUCTION_RENDERED_QA = PASS
WHEEL_ZOOM = PASS
DRAG_PAN = PASS
MOBILE_TF_CHANGE = PASS
DIRECT_BINANCE_BROWSER_REQUESTS = 0
DIRECT_CDN_RUNTIME_REQUESTS = 0
VENDOR_TRANSFER_BYTES = 63243
SEB_WATERMARK_PRESERVED = PASS
~~~

ALERT-3 remains HOLD.

### P7 ALERT-3 — Custom Signal Telegram + Lifecycle V1 — source checkpoint — 2026-10-03

Operator-frozen behavior:

~~~text
Telegram chat = same BS group
Telegram topic = new topic Custom Signal
Signal Dev topic = unchanged
Custom Signal evaluation = separate from Signal Dev
~~~

All Candidate Workspace manual alerts are durably enrolled:

~~~text
PRICE / MOVE / BS_ENTRY / CUSTOM_PLAN
~~~

Only CUSTOM_PLAN has TP/SL lifecycle because only Custom Plan carries explicit entry/invalidation/targets.

Custom Plan lifecycle:

~~~text
ARMED -> OPEN -> TP1..TP10 / INVALID -> TARGETS_REACHED
~~~

LONG + SHORT supported. Same 1m bar TP+SL resolves conservatively SL-first.

Telegram contract:

~~~text
first message = sendMessage into Custom Signal thread
material lifecycle = editMessageText on same message_id
~~~

Live Monitor now has Custom Signal Notifications, backed only by SPOT_V4_CUSTOM_SIGNAL_FEED_V1.

State/evaluation root:

~~~text
research/spot_v4_custom_signal_v1
~~~

Invariant:

~~~text
signal_dev_mixed = false
decision_authority = NONE
execution_effect = NONE
canonical_bs_mutation = false
canonical_signal_dev_mutation = false
be_mutation = false
live_order_change = false
~~~

Validation:

~~~text
focused Custom Signal tests = 10 PASS
P7 scoped regression = 94/94 PASS
durable isolated preview = PASS
same-origin guard = PASS
Chromium Live panel = PASS
~~~

Production deploy = PENDING_EXACT_SHA_CUTOVER.

## P6 A5 ACCOUNT UI FINAL ACCEPTANCE PASS

~~~text
DEPLOY_SHA = babdfd7a964d1726a994a3c8540b9bea6e437aa8
canonical service = fresh-rotation-web.service
service = active
/account = 200
/api/v2/account/performance = 200
/health = 200
/performance = 200
/api/v2/performance = 200
Account API status = FRESH
decision_authority = NONE
execution_effect = NONE
FINAL_STATUS = PASS_P6_A5_ACCOUNT_UI
~~~

The Account UI is active on the canonical presentation runtime. Signal
Performance remains a separate evidence domain and was verified healthy after
the restart.

## P6 ACCOUNT PERFORMANCE V1.1 — ROOT ACCEPTANCE PENDING

Repair changes:

~~~text
closed trade PnL: no current-price admission filter
coin < $1: included when SELL exists in report period and basis is provable
fiat sell: GET /sapi/v1/fiat/payments transactionType=1
fiat sell treatment: CASH_OUT_NOT_TRADING_LOSS
UI: Cash Out / WD = crypto withdrawal + fiat sell
~~~

Validation before live root run:

~~~text
focused + web regression = 23/23 PASS
Python compile = PASS
wrapper syntax = PASS
JS syntax = PASS
git diff --check = PASS
~~~

Live private USER_DATA acceptance must be run by the operator with the existing
root-only account-intelligence credentials.

## P6 ACCOUNT PERFORMANCE V1.1 DEPLOYED — LIVE ROOT PENDING

~~~text
DEPLOY_SHA = c0c89bfda96c637f5502edbd56b2f9ac84033274
runtime tests = 10/10 PASS
source/runtime parity = 3/3 PASS
UI/API/health = HTTP 200
service restart = NO
~~~

Next operator command:

~~~bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_performance_v1.sh
~~~

## P6 ACCOUNT PERFORMANCE V1.1 EMPTY HISTORY FIX DEPLOYED

The previous live run reached A2 and A3.2 PASS, then failed while parsing an
empty Binance Fiat Payments period.

~~~text
DEPLOY_SHA = a4875a891108f6968c7153472c696985e157c05d
runtime tests = 8/8 PASS
source/runtime parity = 1/1 PASS
service restart = NO
live root acceptance = PENDING
~~~

The parser now accepts a confirmed zero-row Fiat Payments response as empty
history. Other undocumented non-list response shapes remain fail-closed.

Next operator run:

~~~bash
sudo /home/coin_screener_v4_0_0_rc1_1/app/ops/run_spot_v4_binance_account_performance_v1.sh
~~~


## P7 ALERT-3 ROOT CUTOVER PREPARED — 2026-10-03

~~~text
P7 CW-1..CW-6 = PRODUCTION
P7 UI Refinement = PRODUCTION
P7 Chart Layout + Lightweight Charts 5.2.1 = PRODUCTION
P7 ALERT-1 = PRODUCTION
P7 ALERT-2 = PRODUCTION
P7 ALERT-3 source/QA = COMPLETE
P7 ALERT-3 production = ROOT CUTOVER PENDING
~~~

Exact activation source is frozen at:

~~~text
DEPLOY_SHA = c102f0e82dc90b5240a355f9240f2f1bd80648b6
ALERT3_SOURCE_COMMIT = 2996e9058ec81257058722b640a989a055a6fbfd
~~~

Operator command:

~~~bash
sudo bash /home/coin_screener_v4_0_0_rc1_1/research/frix_ops/scripts/activate_p7_alert3_c102f0e8.sh
~~~

The script performs exact-source manifest validation, Custom Signal Telegram topic provisioning, canonical presentation cutover, bounded web-write drop-in installation, tracker service/timer activation, HTTP acceptance, Signal Dev isolation checks, P6 Account UI/API preservation checks, rollback on failure, and a Frix-readable deployment receipt.

Until that command returns `FINAL_STATUS=PASS_P7_ALERT3_PRODUCTION_CUTOVER`, ALERT-3 remains **not production-active**.


## P7 FINAL — PRODUCTION COMPLETE — 2026-10-03

~~~text
P7 CW-1..CW-6 = COMPLETE / PRODUCTION
P7 UI Refinement = COMPLETE / PRODUCTION
P7 Chart Layout = COMPLETE / PRODUCTION
P7 Lightweight Charts 5.2.1 = COMPLETE / PRODUCTION
P7 ALERT-1 = COMPLETE / PRODUCTION
P7 ALERT-2 = COMPLETE / PRODUCTION
P7 ALERT-3 = COMPLETE / PRODUCTION

FINAL_STATUS = PASS_P7_ALERT3_PRODUCTION_CUTOVER
DEPLOY_SHA = c102f0e82dc90b5240a355f9240f2f1bd80648b6
P7_OVERALL = COMPLETE
~~~

Runtime acceptance:

~~~text
presentation exact-SHA = PASS
Custom Signal runtime exact-SHA = PASS
critical source/runtime parity = 8/8 PASS
Custom Signal topic = created / isolated from Signal Dev
Custom Signal timer = active + enabled
tracker oneshot Result = success
feed = HTTP 200
signal_dev_mixed = false
decision_authority = NONE
execution_effect = NONE
Account UI/API preserved = HTTP 200
Candidate Workspace = HTTP 200
LIVE order change = NO
~~~

Receipt:

~~~text
/home/coin_screener_v4_0_0_rc1_1/research/frix_ops/deployments/SPOT_V4_P7_ALERT3-c102f0e8-20261003T040004Z/deploy.receipt.txt
~~~

The tracker service is intentionally `Type=oneshot`; therefore an inactive service state between timer invocations is normal. The canonical health gate is timer `active+enabled` plus service `Result=success`.

P7 is closed. Continue future work from the next declared phase rather than reopening ALERT-3 implicitly.


## P7 Live Monitor alert-result visibility — PRODUCTION

~~~text
DEPLOY_SHA = e4d65fdcb4b2c2bb4d031805bb4c331103978db5
FINAL_STATUS = PASS_P7_LIVE_ALERT_UI_CUTOVER
NO_NEW_PAGE = YES
~~~

Operator semantics on the existing Live Monitor:

~~~text
ARMED / CANCELLED / EXPIRED -> hidden from triggered-result surface
PRICE / MOVE TRIGGERED -> ALERT
BS_ENTRY TRIGGERED -> SIGNAL · BS ENTRY
CUSTOM_PLAN OPEN / TPx / INVALID / TARGETS_REACHED -> SIGNAL · CUSTOM
~~~

The Live page shows a persistent latest-event banner, a bounded triggered-event table, and a 5-second toast on material new executed events. This remains presentation-only and preserves `decision_authority=NONE`, `execution_effect=NONE`, Signal Dev isolation, and all BS/BE/LIVE boundaries.

Receipt: `research/frix_ops/deployments/SPOT_V4_P7_LIVE_ALERT-e4d65fdc-20261003T042259Z/deploy.receipt.txt`.


## P7 Live active-notification modal — PRODUCTION

~~~text
DEPLOY_SHA = 2c310808c18d5b93e1951c4e8a464c2b961758ae
FINAL_STATUS = PASS_P7_LIVE_ACTIVE_MODAL_CUTOVER
presentation/runtime parity = PASS
custom-signal/runtime parity = PASS
~~~

The existing Live Monitor is now the canonical presentation surface for active alert/signal notifications only:

~~~text
pre-trigger ARMED -> hidden
CANCELLED / EXPIRED -> hidden
deleted from Candidate Workspace -> hidden
triggered PRICE / MOVE / BS_ENTRY -> active notification
CUSTOM_PLAN OPEN / TPx -> active signal notification
CUSTOM_PLAN terminal INVALID / TARGETS_REACHED -> not retained as active Live row
~~~

Each row is clickable and opens an in-page human-readable detail modal; raw JSON is not shown. Candidate Workspace DELETE is synchronized to the server as presentation hiding while preserving underlying audit/lifecycle evidence. Authority boundaries remain unchanged.

Receipt: `research/frix_ops/deployments/SPOT_V4_P7_LIVE_MODAL-2c310808-20261003T043614Z/deploy.receipt.txt`.
