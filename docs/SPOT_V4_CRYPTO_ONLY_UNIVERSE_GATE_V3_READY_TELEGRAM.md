# SPOT V4 — CRYPTO ONLY UNIVERSE GATE V3 / READY TELEGRAM

Date: 2026-09-16
Scope: BS Spot crypto-only universe + Multi-Strategy PAPER READY / SIAP ENTRY Telegram path.

## Why V3 was required

V2 correctly protected BS ingress, high-mover canonical observations, and the MTF Telegram tracker path. It did not cover a second notification owner: the Multi-Strategy Paper lifecycle that generates `SIAP ENTRY` for `MACRO_SCALP_V1` and continuation signals.

Production evidence after V2 showed bStocks `CRWVBUSDT` and `WDCBUSDT` in Telegram `SIAP ENTRY` messages. Both are members of the exact 75-asset Binance bStocks deny-set.

Observed examples before V3 cutover:

- `CRWVBUSDT`, signal `MSP-207b70e415999fb00ad62d4c`, Telegram entry message id `11347`, last delivery `2026-09-16T08:16:24.374552Z`.
- `WDCBUSDT`, signal `MSP-4799872c575de54360070591`, Telegram entry message id `11382`, last delivery `2026-09-16T08:48:21.099563Z`.

## Root cause

The Multi-Strategy paper producer and its Telegram Lifecycle V2 transport did not call the canonical `is_excluded_spot_symbol()` helper. Therefore an excluded bStock could be reconstructed from Early Entry / Macro Context evidence, frozen as a PAPER signal, and routed through `dispatch_signal_lifecycle()` independently of the MTF crypto-only guards.

## V3 defense in depth

1. `scripts/spot_v4_multi_strategy_paper_v1.py`
   - rejects excluded symbols before continuation adoption;
   - rejects excluded Early/Macro registrations before geometry or strategy planning;
   - skips excluded historical/open records during lifecycle settlement;
   - blocks excluded symbols in the base Telegram notifier;
   - exposes `macro_pipeline.excluded_asset_skipped` for observability.
2. `scripts/spot_v4_multi_strategy_paper_telegram_lifecycle_v2.py`
   - final wrapper notifier fails closed with `NOOP_EXCLUDED_ASSET`;
   - pending-delivery retry skips excluded symbols.
3. `screener_v33/spot_v4/telegram_signal_lifecycle_v2.py`
   - final Telegram transport firewall returns `NOOP_EXCLUDED_ASSET` before any send/edit call.
4. `tests/test_spot_crypto_only_universe_gate_v3_ready_telegram.py`
   - CRWVB/WDCB/PAXG/XAUT are blocked;
   - excluded assets cause zero Telegram network calls;
   - ARB/MUBARAK/BTC remain allowed false-positive controls.

The wrapper and common Telegram lifecycle module were already active on VPS but were absent from Git main. V3 also restores source provenance for those active runtime owners by committing their exact verified runtime source.

## Runtime verification

Direct tests after V3 patch:

    PY_COMPILE=PASS
    READY_TRANSPORT_BLOCK_CRWVB=PASS
    READY_TRANSPORT_BLOCK_WDCB=PASS
    READY_TRANSPORT_BLOCK_PAXG_XAUT=PASS
    READY_TRANSPORT_NETWORK_CALLS_FOR_EXCLUDED=0
    CRYPTO_FALSE_POSITIVE_CONTROLS=PASS

First observed scheduled Multi-Strategy cycle after V3 guards:

    LATEST_SUMMARY_OBSERVED_AT=2026-09-16T09:34:21.560873Z
    MACRO_EXCLUDED_ASSET_SKIPPED=105
    NEW_EXCLUDED_SIGNALS_AFTER_V3_CUT=0
    EXCLUDED_READY_TELEGRAM_DELIVERIES_AFTER_V3_CUT=0

The pre-existing excluded signal records remain historical evidence. V3 stops them from being settled, retried, or delivered through Telegram; it does not rewrite their historical strategy outcome as a price invalidation.

## Safety invariants

    STRATEGY_MATRIX_MUTATION=NO
    ENTRY_TIMING_MUTATION=NO
    EXIT_POLICY_MUTATION=NO
    BE_MUTATION=NO
    LIVE_ORDER_MUTATION=NO
    SUFFIX_B_HEURISTIC=NO

## Binance references

The deny-set remains exact-membership based and is sourced from Binance bStocks product notices. The bStocks catalog includes CRWVB and WDCB; they are not crypto-native BS candidates.

## Closure

V3 must not be marked closed until the Git source PR is merged and a fresh post-merge scheduled cycle still reports zero excluded READY Telegram deliveries.

## Final closure — 2026-09-16

The closure conditions above are now satisfied.

```text
SOURCE_PR=106
SOURCE_HEAD=19428752c9bc23ba4de57a9330b7a57b1c46fa4e
SOURCE_MERGE_SHA=141b129bbd150d6adf103b1ef3a4cb035094f59a
DOCUMENTATION_SYNC=PASS
LATEST_POST_MERGE_CYCLE=2026-09-16T10:14:21.487719Z
MACRO_EXCLUDED_ASSET_SKIPPED=105
NEW_EXCLUDED_SIGNALS_AFTER_MERGE=0
EXCLUDED_READY_DELIVERIES_AFTER_MERGE=0
RUNTIME_SOURCE_PARITY=PASS
FINAL_STATUS=CLOSED_DEPLOYED_VERIFIED
```

Merged Git blobs for all four V3 owner/test files match the verified runtime blobs exactly. The last CRWVB/WDCB deliveries predate the V3 source merge, and no excluded READY delivery was observed in the fresh scheduled cycle after merge.

Historical CRWVB/WDCB Telegram messages remain visible by design as audit evidence; they are not fresh V3 deliveries.

Canonical final evidence is recorded in `docs/SPOT_V4_CRYPTO_ONLY_UNIVERSE_GATE_V3_FINAL_RECEIPT.md`.
