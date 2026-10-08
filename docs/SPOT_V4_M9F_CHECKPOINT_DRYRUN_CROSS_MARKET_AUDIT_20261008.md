# SPOT V4 — M9F checkpoint dry-run driver and cross-market source audit

**Date:** 8 October 2026
**Mode:** RESEARCH_ONLY / NO_PRODUCTION_ACTIVATION
**Authority:** NONE for decision, READY, execution.

## Implemented

- `macro_m9f_checkpoint_dryrun_v1.py`: deterministic, pure admission pipeline.
- `spot_v4_macro_m9f_checkpoint_dryrun_v1.py`: operator-supplied JSON CLI, no network and no writes.
- `test_spot_v4_macro_m9f_checkpoint_dryrun_v1.py`: five milestone canaries, missing/stale/lookahead cross-market, forged BTC, unverified M2 and CLI redaction.

The flow:

```text
Immutable M2 OFFICIAL_ACTUAL verified, observed <= checkpoint
  -> checkpoint T0 / +5M / +15M / +1H / +4H due
  -> unexpired causal input window
  -> Binance 5m BTC SOURCE_READY, per-leg clock + source provenance
  -> US2Y, US10Y, DXY, WTI exact instrument/unit and intraday observed/retrieved timestamps
  -> existing build_reaction_snapshot() in memory
  -> DRYRUN_M3_BUILT_NOT_PUBLISHED
```

Without official actual: `WAIT_OFFICIAL_ACTUAL`. Missing source, stale or future observation: `WAIT_SOURCE`. Past missed window: `MISSED_NO_CAUSAL_SNAPSHOT`. Not due: `NOT_DUE`. The CLI only prints source-count/status/ID, not vendor quote values. Both the driver and CLI lack any publication, timer, network or trading code.

## Cross-market provider evaluation at 2026-10-08T06:19-06:22Z

Research-only single Yahoo chart request per symbol was attempted, not incorporated into any production collector.

| Source | Result | M9F authorization |
| --- | --- | --- |
| US2Y `^UST2Y` | HTTP 404 / no 2-year yield series | NO |
| US10Y `^TNX` | Rows exist, last bar was 2026-10-07 18:55 UTC (hours old) | NO |
| DXY `DX-Y.NYB` | Intraday rows present | NO — licensing, vendor delay and source identity not verified for automated M9F |
| WTI `CL=F` | Intraday rows present | NO — futures contract, vendor delay and source identity not verified for automated M9F |

The Yahoo documentation notes exchange-specific delays, restrictions on redistribution and an informational, non-trading use basis. The public endpoints are not an approved automation source. Do not evade rate limits, treat `^FVX` (5-year yield) or 2-year Treasury note futures as 2-year yield, or change a source timestamp to retrieval time.

**US2Y intraday direct yield remains unverified; 4/4 automatic feed acceptance is FAIL.** A four-instrument source manifest in controlled tests is a simulated fixture, not verified event evidence.

## Remaining production work

1. Obtain legally permitted, verifiable intraday source data for all four instruments; validate market hours, symbol mapping, provider delay and timestamp provenance. No purchase has been authorized.
2. Link collector and provider adapters to the actual M2 event dispatcher without mutating M1 baseline or M7 revision. Add persistence policy, checkpoint replay resistance, immutable M3 snapshot identity, bounded retries and recovery.
3. Validate natural five-checkpoint canary from a real verified M2 event.
4. Only after Git-first tests, PR merge, exact SHA deploy and receipt validation can `SPOT_V4_MACRO_REACTION_AUTO` be considered for ON.

Until then the M9F production flag must remain OFF and no M3 automatic snapshots are authorized.