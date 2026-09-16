# SPOT V4 — CRYPTO ONLY UNIVERSE GATE V2 FINAL RECEIPT

> **SCOPE CORRECTION — SUPERSEDED FOR READY TELEGRAM BY V3 (2026-09-16)**
>
> V2 verified BS ingress and MTF Telegram lifecycle filtering, but did not cover
> the independent Multi-Strategy PAPER `SIAP ENTRY` transport. Production
> evidence later found CRWVB/WDCB READY notifications through that path.
> See `docs/SPOT_V4_CRYPTO_ONLY_UNIVERSE_GATE_V3_READY_TELEGRAM.md`.
>

Date: 2026-09-16
Scope: BS Spot crypto-only universe hygiene and Telegram observation consumers.

## Git provenance

```text
PR=94
SOURCE_HEAD=8adaea39218cd3019f265929c123c88dc0d93189
MERGED_MAIN_SHA=7df0ae99ad6d04e9dcd302ec5b1907b925b5428b
DOCUMENTATION_SYNC=PASS
```

PR #94 was audited after scope repair. The unrelated `SPOT_V4_TELEGRAM_ALL_TARGETS_V5_1` presentation change was removed from the PR before merge. GitHub Documentation Sync run `35038402157` completed successfully on the final PR head.

## Runtime/source verification

```text
CONFIG_MAIN_BLOB=0789770daa26c92fabbee5d2253219988b3c59c6
CONFIG_RUNTIME_BLOB=0789770daa26c92fabbee5d2253219988b3c59c6
CONFIG_BLOB_PARITY=PASS

MTF_MAIN_BLOB=f7fb2c5c54476766828f9c700aa4868415785829
MTF_RUNTIME_BLOB=f7fb2c5c54476766828f9c700aa4868415785829
MTF_BLOB_PARITY=PASS

HIGH_MOVER_MAIN_BLOB=93a0200ccd1b7dfba387b3d04083126654924122
HIGH_MOVER_RUNTIME_BLOB=c391ea6c709c8fedc14ae017cd7c90b6be882594
HIGH_MOVER_FULL_BLOB_PARITY=NO
KNOWN_RUNTIME_PRESENTATION_OVERLAY=SPOT_V4_TELEGRAM_ALL_TARGETS_V5_1
HIGH_MOVER_NORMALIZED_BLOB=93a0200ccd1b7dfba387b3d04083126654924122
HIGH_MOVER_CRYPTO_GATE_SOURCE_PARITY=PASS
```

The only observed `high_mover_telegram.py` source/runtime difference is the pre-existing runtime TP presentation overlay. Replacing that single overlay with the mainline TP presentation block produces the exact main Git blob. The overlay is outside this crypto-only change-set and was deliberately not smuggled into PR #94.

Therefore full-file parity for `high_mover_telegram.py` is not claimed. Crypto-gate parity is verified exactly after normalizing the independently-scoped presentation overlay.

## Crypto-only contract

```text
BSTOCK_EXACT_CATALOG=75
PAXG_BLOCKED=YES
XAUT_BLOCKED=YES
SUFFIX_B_HEURISTIC=NO
CRYPTO_FALSE_POSITIVE_CONTROLS=ARB,MUBARAK
```

Defense-in-depth boundaries:

1. BS Spot ingress exact base-asset exclusion.
2. High-mover completed-run/canonical observation exclusion.
3. MTF tracker intake exclusion before Telegram lifecycle routing.

## Fresh operational evidence

Latest discovery audit after the V2 patch:

```text
DISCOVERY_RUNS=run_20260915T231502Z,run_20260915T233001Z,run_20260915T234501Z,run_20260916T000001Z
LATEST_DISCOVERY_EXCLUDED_HITS=0
```

Telegram lifecycle audit with cutoff `2026-09-15T23:00:00Z`:

```text
MTF_EARLY_ROWS_AFTER_CUT=0
MTF_EARLY_EXCLUDED_SENDS=0
MTF_LIFECYCLE_ROWS_AFTER_CUT=129
MTF_LIFECYCLE_SENDS_AFTER_CUT=48
MTF_LIFECYCLE_EXCLUDED_SENDS=0
LATEST_LIFECYCLE_EVENT_AT=2026-09-16T00:06:22.842413Z
```

No bStocks, PAXG, or XAUT leak was observed in the fresh discovery cohort or in fresh MTF lifecycle Telegram sends.

## Safety invariants

```text
STRATEGY_MATRIX_MUTATION=NO
ENTRY_TIMING_MUTATION=NO
EXIT_POLICY_MUTATION=NO
BE_MUTATION=NO
LIVE_ORDER_MUTATION=NO
SUFFIX_B_HEURISTIC=NO
```

## Status

```text
CRYPTO_ONLY_GATE_V2_OPERATIONAL=PASS
FRESH_DISCOVERY_EXCLUDED_HITS=0
FRESH_TELEGRAM_EXCLUDED_SENDS=0
CRYPTO_GATE_SOURCE_PARITY=PASS
FULL_HIGH_MOVER_FILE_PARITY=NOT_CLAIMED_KNOWN_PRESENTATION_OVERLAY
FINAL_STATUS=CRYPTO_GATE_V2_VERIFIED_WITH_DOCUMENTED_PRESENTATION_PROVENANCE_EXCEPTION
```

The crypto-only defect addressed by V2 is verified fixed. The independent TP presentation overlay remains a separate provenance item and must not be conflated with this change-set.