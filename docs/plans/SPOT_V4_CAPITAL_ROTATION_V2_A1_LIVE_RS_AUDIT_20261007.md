# Capital Rotation V2 — A1 Live RS Source-Path Audit

**Date:** 2026-10-07  
**Scope:** Session 01 / PR A1 from PR #965  
**Base main:** `d861d2704a9bc00637cc325db12d4a881b205fb3`  
**Runtime:** `/home/coin_screener_v4_0_0_rc1_1`  
**Decision authority:** NONE  
**Execution effect:** NONE  
**Scoring/state mutation:** NONE

## 1. Purpose

Trace why Capital Rotation `IGNITION_NOW.live_rs_score` is almost always missing, identify the existing canonical Spot RS source to reuse, compare the semantic pattern with the proven Futures implementation, and freeze the narrow repair contract for A2.

This audit follows the reuse-first order from PR #965:

```text
AUDIT EXISTING SOURCE
→ REUSE EXISTING CANONICAL DATA
→ ADAPTER / WIRING
→ EXTEND ONLY WHERE NEEDED
→ BUILD NEW ONLY WHEN NO CANONICAL SOURCE EXISTS
```

## 2. Runtime evidence

Snapshot during the audit:

| Layer | Runtime evidence |
|---|---:|
| Fresh Rotation early-expansion candidates | 1 |
| Fresh Rotation early-expansion candidates with `rs_1h_vs_btc_pct` | 1 |
| Unified Attention Sonar rows | 107 |
| Unified Attention Sonar rows with `features.rs_1h_vs_btc_pct` | 1 |
| Capital Rotation eligible candidates | 390 |
| Capital Rotation candidates with Live RS component | 1 |
| Capital Rotation median IGNITION component coverage | 45% |
| Capital Rotation candidates with IGNITION coverage <50% | 378 / 390 |
| Unified Market Context rows | 74 |
| Unified Market Context RS 15M / 1H / 4H non-null | 74 / 74 |
| Unified Market Context RS slope 15M / 1H non-null | 74 / 74 |
| Capital Rotation symbols intersecting current UMC symbols | 73 / 390 |

The single current Fresh Rotation early-expansion RS row and the single Sonar/Capital Rotation Live RS row were both `OGUSDT`, confirming the source path rather than random missingness.

## 3. Root cause

The current path is:

```text
Fresh Rotation
  early_spot_expansion_candidates[].rs_1h_vs_btc_pct
        │
        └─ stored as a separate top-level collection

Unified Attention Sonar
  extract_evidence()
        │
        └─ reads RS only from:
           source payload
             .early_spot_expansion_evidence
             .rs_1h_vs_btc_pct

Capital Rotation live context
  _live_rs_raw()
        │
        └─ reads:
           sonar.features.rs_1h_vs_btc_pct
```

Therefore most Capital Rotation symbols have no Live RS even though Spot already has a stronger causal RS implementation elsewhere.

This is a **wiring/coverage defect**, not evidence that RS cannot be calculated.

## 4. Existing Spot source selected for reuse

The semantic owner selected for A2 is the existing Unified Market Context / causal market-context implementation:

- `screener_v33/spot_v4/causal_market_context_v1.py`
- `screener_v33/spot_v4/unified_market_context_v1.py`

It already provides point-in-time:

```text
coin_vs_btc_5m_pct_points
coin_vs_btc_15m_pct_points
coin_vs_btc_1h_pct_points
coin_vs_btc_4h_pct_points
rs_slope_15m_pp
rs_slope_1h_pp
coin_closed_bar_cutoff_at
BTC closed-bar cutoff
observed_at / market_data_as_of
causal_boundary_verified
```

Formula semantics are already canonical inside Spot:

```text
RS(TF) = coin_return(TF) - BTC_return(TF)
```

A2 must reuse these values/semantics. It must **not** introduce another independent RS calculator inside Capital Rotation.

### Coverage rule

A2 may consume Unified Market Context for symbols where a causal row exists. If a matching causal source does not exist, the RS field remains explicit `null`.

A2 must not backfill missing RS with zero and must not infer RS from rank, 24h gain, or another proxy.

## 5. Futures parity reference

The active Futures runtime `src/opportunity_lifecycle.py` uses the same conceptual pattern:

```text
relative_strength = signed(symbol_return - btc_return)
```

However Futures `return_5` is a five-bar feature on the selected timeframe. That is **semantic reference only**, not numeric horizon parity with Spot's exact 15M/1H/4H returns.

Therefore A2 must not copy the Futures horizon implementation into Spot.

## 6. SOP V2.1 alignment

SOP-ANALISIS-CRYPTO-v2.1 treats RS as mandatory evidence and distinguishes static RS from forward RS slope. The selected Unified Market Context source already exposes 15M/1H slope in addition to static multi-timeframe RS, so it is the correct existing source to reuse before any new provider is considered.

## 7. Binance API verification

The current Spot source remains compatible with the official Binance Spot market-data contract:

- `GET /api/v3/klines`
- standard intervals include `15m`, `1h`, and `4h`
- kline identity is based on open time

No Binance API change is required by A1.

## 8. Provenance gap to repair in A2

Current Capital Rotation `source_provenance` records producer model/evaluation timestamps but does not identify field-level RS provenance.

A2 should expose, at minimum:

```text
rs_source_model
rs_source_schema_version
rs_observed_at
rs_market_data_as_of
rs_coin_closed_bar_cutoff_at
rs_btc_closed_bar_cutoff_at
rs_semantics
rs_value_1h_pct_points
```

Missing source must remain explicit and auditable.

## 9. A2 narrow implementation contract

A2 should be limited to:

1. add a source adapter/index for current Unified Market Context rows;
2. join by normalized symbol, with opportunity identity retained when available;
3. prefer causal Unified Market Context `coin_vs_btc_1h_pct_points` for `live_rs_score` input;
4. propagate field-level RS provenance;
5. preserve explicit null when no causal source exists;
6. preserve current score weights, thresholds, state classifier, READY authority, Telegram, BE, and live-order behavior;
7. add tests for source present, source missing, stale/future source rejection, and no duplicate calculation.

A3 remains responsible for broader multi-horizon RS exposure/coverage after A2 proves the adapter contract.

## 10. A1 acceptance

- [x] Root cause documented.
- [x] Existing canonical Spot source selected.
- [x] No duplicate RS implementation added.
- [x] Missing-data semantics remain explicit null.
- [x] Futures comparison classified as semantic reference only.
- [x] Diagnostic/parity fixture added.
- [x] No scoring/state/runtime behavior changed.
- [x] A2 scope frozen narrowly.

**A1 verdict: PASS_AUDIT — proceed to A2 adapter repair in the next bounded session.**

## 11. Governance / documentation gate

PR A1 carries the repository change manifest with `CANONICAL_BEHAVIOR_CHANGE: NO`.
`CHANGELOG.md` is updated because the repository documentation-sync policy treats
the diagnostic test fixture as a material repository change. This remains an
audit/test/documentation-only PR and does not alter any runtime contract.
