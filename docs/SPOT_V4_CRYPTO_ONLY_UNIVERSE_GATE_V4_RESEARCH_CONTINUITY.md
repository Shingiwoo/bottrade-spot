# SPOT V4 — Crypto-Only Universe Gate V4 / Research Continuity

Date: 2026-09-17

## Status

```text
SCOPE=OWNER_CONTINUITY__NATIVE_SIGNAL_UNION__P3__P4_RESEARCH_OBSERVERS
AUTHORITY=RESEARCH_ONLY
STRATEGY_MUTATION=NO
ENTRY_TIMING_MUTATION=NO
READY_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_MUTATION=NO
HISTORICAL_ARTIFACT_DELETION=NO
```

## Why V4 is required

Crypto-Only V1–V3 remain valid for the boundaries they explicitly closed:

- V1: Binance Spot ingress universe;
- V2: ingress plus high-mover / MTF monitoring Telegram consumers;
- V3: independent Multi-Strategy PAPER READY / Telegram producer and transport.

A separate research-continuity path was outside those closures. Frozen owner registrations and persisted native signals created before the complete crypto-only catalog was enforced could still be consumed by Owner Continuity, P3 causal provenance, P4 research, and Fresh Generation Clearance observability after the current Strategy Matrix stopped emitting the asset.

This is a persistence/admission defect, not a scanner-classification defect. The current live scanner and Strategy Matrix already reject bStocks before indicator/strategy calculation.

## Production evidence before V4

Read-only runtime forensics on 2026-09-17 found frozen owner registrations for non-crypto Binance bStocks:

```text
ARMBUSDT
CBRSBUSDT
CRDOBUSDT
DELLBUSDT
HIMSBUSDT
QNTBUSDT
```

These are exact base assets `ARMB`, `CBRSB`, `CRDOB`, `DELLB`, `HIMSB`, and `QNTB`; no suffix heuristic is used. `QNTBUSDT` means base `QNTB`, not the crypto asset `QNT` (`QNTUSDT`).

Before V4, P3 Owner Continuity could supplement a missing current-P2 route from one of these frozen registrations. The persisted native signal union could also continue exposing historical excluded signal files. This explains why excluded assets could still appear in P3/P4 research even though the current Strategy Matrix snapshot was crypto-clean.

Candidate V4 read-only probe against the active artifacts found:

```text
CURRENT_STRATEGY_MATRIX_EXCLUDED_ROUTE_COUNT=0
FROZEN_OWNER_EXCLUDED_REGISTRATION_COUNT=6
NATIVE_UNION_EXCLUDED_SIGNAL_FILES=26
FRESH_OBSERVER_SOURCE_CONFIRMED_BLOCKERS=4
FRESH_OBSERVER_EXCLUDED_BLOCKERS=3
FRESH_OBSERVER_CRYPTO_REFERENCE_ROWS=1
FRESH_OBSERVER_CRYPTO_REFERENCE_SYMBOL=SYNUSDT
```

The three excluded causal-blocker rows were `ARMBUSDT`, `CRDOBUSDT`, and `DELLBUSDT`. `SYNUSDT` is the only crypto-native row from that four-blocker historical reference set. `CBRSBUSDT` and `HIMSBUSDT` were P4 routes but not inside-resistance blocker rows.

## Canonical classification

V4 reuses the existing exact-membership helper:

```text
screener_v33.config.is_excluded_spot_symbol()
```

It therefore inherits the canonical `EXCLUDED_BASE_ASSETS` taxonomy, including the current 77-asset Binance bStocks catalog, commodity/non-crypto backed assets, stablecoins, and benchmark proxies. No `endswith("B")` or equivalent symbol-name heuristic is introduced. Crypto controls such as `ARB`, `SYN`, and `BTC` remain eligible unless exact membership says otherwise.


## 2026-09-17 catalog delta: GPROB / RDDTB

Official Binance announcement dated 2026-09-16 added GoPro (`GPROB`) and Reddit (`RDDTB`) bStocks to Spot at 12:00 UTC. The exact bStocks deny-set therefore advances from 75 to 77 assets. Both are classified through the existing exact-membership helper; no suffix heuristic is introduced.

Source: Binance Support announcement `da7f14dd847f436ea92330a024ce0245`.

## V4 defense in depth

### 1. Native provenance registration

`research/spot_v4_strategy_owner_native_provenance_v1.py` and continuity V1.2 reject excluded symbols before new owner registration or market-structure fetch.

Existing excluded registration files remain untouched as immutable audit evidence. They are counted as `EXCLUDED_ASSET_SKIPPED`, not revived.

### 2. Native signal union

`refresh_union()` reads each persisted signal's exact `symbol` and excludes canonical non-crypto assets before creating active union symlinks. Existing active symlinks for excluded assets disappear naturally because they are no longer in the desired active union. Source JSON files are not deleted or rewritten.

### 3. Owner Continuity → P3

`SPOT_V4_P3_OWNER_ROUTE_CONTINUITY_V1` rejects excluded frozen registrations and filters excluded current-P2 rows as defense in depth.

`SPOT_V4_CAUSAL_PROVENANCE_GATE_V1.1` additionally applies an independent crypto-only route firewall before owner-continuity augmentation. This remains active even when Owner Continuity is disabled.

### 4. Fresh-generation observer

`SPOT_V4_FRESH_GENERATION_CLEARANCE_OBSERVER_V1` rejects excluded causal-audit rows before checkpoint lookup or market fetch. Its route/forward counts therefore describe only the crypto-native research population.

## Historical evidence policy

Historical bStock registrations, signals, planner evidence, and audit files are retained. They must remain available for incident forensics and provenance. V4 changes only active consumption:

```text
HISTORICAL_FILES_RETAINED=YES
ACTIVE_UNION_EXCLUDED=YES
P3_FALLBACK_EXCLUDED=YES
P4_RESEARCH_EXCLUDED=YES
FORWARD_COHORT_EXCLUDED=YES
```

## Pre-merge regression

Focused V4 tests cover:

- exact membership for ARMB/CBRSB/CRDOB/DELLB/HIMSB/QNTB;
- pure-crypto controls `SYNUSDT` and `ARBUSDT`;
- P3 current-route firewall independent of Owner Continuity;
- frozen registration retention but active rejection;
- zero market fetch for excluded frozen registrations even when an old signal exists;
- active native-union filtering while preserving source files;
- Fresh Generation observer filtering before checkpoint/market access.

Initial focused result:

```text
6 passed
```

Broader owner/P3/fresh-observer + Crypto-Only V1–V4 regression:

```text
50 passed
```

## Deployment acceptance

Do not close V4 until merged-main bytes are deployed and an autonomous cycle proves all of the following:

```text
OWNER_EXCLUDED_ASSET_SKIPPED>0
ACTIVE_NATIVE_UNION_EXCLUDED_LEAKS=0
P3_EXCLUDED_SYMBOLS=0
P4_EXCLUDED_SYMBOLS=0
CAUSAL_GEOMETRY_AUDIT_EXCLUDED_SYMBOLS=0
FRESH_OBSERVER_EXCLUDED_SYMBOLS=0
READY_MUTATION=NO
LIVE_ORDER_MUTATION=NO
BE_AUTHORITY_CHANGE=NO
SERVICE_RESTART=NO
VPS_RESTART=NO
```

Post-deploy evidence and receipt must be committed to Git before V4 is considered closed.
