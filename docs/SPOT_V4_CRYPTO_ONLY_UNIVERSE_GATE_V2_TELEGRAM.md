# SPOT V4 — CRYPTO ONLY UNIVERSE GATE V2 / TELEGRAM

Date: 2026-09-16
Scope: BS Spot universe hygiene + Telegram observation consumers only.

## Correction to V1 closure

V1 was merged and runtime hash parity passed, but its closure was incomplete. Post-closure production evidence showed Binance bStocks still reaching discovery and Telegram PEMANTAUAN AWAL. Therefore the V1 `DEPLOYED_VERIFIED` statement must not be interpreted as end-to-end crypto-only proof.

## Root cause

Two independent gaps were found:

1. `TOKENIZED_EQUITY_ASSETS` contained only 10 symbols, while Binance Spot exposes a materially larger bStocks catalog.
2. Telegram consumers can reconstruct candidates from persisted forward-tracker data. `high_mover_telegram.canonical_observations()` and the MTF W3 `latest_tracker_rows()` path did not enforce the crypto-only exclusion, so stale or previously admitted non-crypto tracker rows could still be routed to Telegram even after the Spot ingress filter was changed.

## Production evidence

After the V1 closure timestamp, discovery logs still contained bStocks such as `GOOGLBUSDT`, `QCOMBUSDT`, `MSTRBUSDT`, `METABUSDT`, `SPYBUSDT`, `SOXLBUSDT`, `SQQQBUSDT`, `RKLBBUSDT`, `CRWDBUSDT`, `QQQBUSDT`, `BNCBUSDT`, and others.

The MTF lifecycle Telegram journal recorded 32 `LIFECYCLE_TELEGRAM_SENT` events for bStocks after V1 closure. The latest observed before the V2 runtime patch was `FLNCBUSDT` at `2026-09-15T22:51:33.314111Z`.

## Binance authoritative catalog snapshot

V2 uses exact asset membership, not a suffix heuristic. The catalog snapshot was checked against Binance announcements current on 2026-09-16:

- 2026-08-28: comprehensive bStocks Spot Trading Bots catalog;
- 2026-09-02: `CRWDB`, `MRNAB`, `SQQQB`, `STXB` Spot additions;
- 2026-09-09: `CRMB`, `HIMSB` Spot additions;
- 2026-09-14: `BNCB` Spot addition.

Current exact deny-set size: 75 bStocks assets.

Official references:
- https://www.binance.com/en/support/announcement/detail/4fea39f8b6e54e1b88e388fc90ce323e
- https://www.binance.com/en/support/announcement/detail/b3ba5cf68daf4264a1260c8da11eef6d
- https://www.binance.com/en/support/announcement/detail/7880bcb7f4744d8bbbba88cbbcd43124
- https://www.binance.com/en/support/announcement/detail/d625f87897a843febc1f4c139740d875

## V2 runtime guards

V2 keeps the existing BS ingress filter and adds defense in depth:

1. `screener_v33/config.py`
   - refreshes `TOKENIZED_EQUITY_ASSETS` to the 75-asset snapshot;
   - adds `is_excluded_spot_symbol()` for exact base-asset classification.
2. `screener_v33/high_mover_telegram.py`
   - filters excluded symbols while reading latest completed-run records;
   - filters excluded symbols in `canonical_observations()` before Telegram eligibility/routing.
3. `scripts/spot_v4_mtf_early_w3_telegram_v1.py`
   - filters excluded symbols in `latest_tracker_rows()`; this protects the active MTF-V2 PEMANTAUAN AWAL cadence that imports this function.

The helper intentionally allows crypto controls such as `ARBUSDT` and `MUBARAKUSDT`; exact bStocks such as `BNCBUSDT`, `GOOGLBUSDT`, and `SQQQBUSDT` are blocked.

## Runtime verification

Direct runtime verification after patch:

```text
PY_COMPILE=PASS
CATALOG_COUNT=75
EXACT_MEMBERSHIP_FALSE_POSITIVE_CONTROL=PASS
TELEGRAM_CANONICAL_FILTER=PASS
MTF_LATEST_TRACKER_FILTER=PASS
LIVE_BINANCE_UNIVERSE_FILTER=PASS
LIVE_EXCLUDED_LEAKS=0
```

The live Binance Spot universe smoke returned 400 accepted rows and zero excluded-asset leaks at the crypto-only ingress boundary.

The MTF lifecycle journal audit found `32` bStocks Telegram sends after the V1 closure, proving why V2 is required.

## Non-scope

No Strategy Matrix, qualification, entry timing, exit policy, risk geometry, BE behavior, or LIVE order execution semantics are changed. No replay, forward test, or walk-forward package is part of this fix.

## Closure requirements

Do not mark V2 closed until all of the following are true:

- source changes are committed and merged to `main`;
- runtime/source hash parity is verified;
- a fresh post-patch discovery cycle contains zero symbols from the 75-asset bStocks set;
- a fresh post-patch Telegram cadence records zero bStocks `LIFECYCLE_TELEGRAM_SENT` events;
- final deployment receipt is recorded in Git.

## Post-hotfix operational verification — 2026-09-16

The runtime deny-set was matched exactly against the Binance bStocks list
captured from the Binance Spot bStocks UI.

    BSTOCK_COUNT=75
    PAXG_BLOCKED=YES
    XAUT_BLOCKED=YES
    SCREENSHOT_RUNTIME_PARITY=PASS

After the V2 runtime patch and root-owned cadence recycle:

    TELEGRAM_SENDS_AFTER_CUT=22
    TELEGRAM_EXCLUDED_LEAKS_AFTER_CUT=0

    FRESH_DISCOVERY_RUNS=3
    FRESH_DISCOVERY_FIRST=run_20260915T230002Z
    FRESH_DISCOVERY_LAST=run_20260915T233001Z
    FRESH_DISCOVERY_EXCLUDED_FILE_HITS=0

Defense-in-depth boundaries:

1. Spot BS ingress filters excluded base assets.
2. High-mover canonical observations filter excluded symbols.
3. MTF tracker intake filters excluded symbols before Telegram lifecycle
   classification/delivery.

Exact membership is used; there is no suffix-B heuristic.
Crypto-native symbols such as ARB and MUBARAK remain valid controls.

Strategy Matrix, entry/exit policy, BE and LIVE-order semantics are unchanged.
