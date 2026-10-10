# M9F Point-in-Time Evidence Gate — 8 October 2026

**Status: RESEARCH_ONLY, no production timer/service and no M3 auto-publish.**

## Scope completed

Added:
- `screener_v33/spot_v4/macro_reaction_evidence_v1.py`
- `tests/test_spot_v4_macro_m9f_point_in_time_evidence_v1.py`
- `scripts/spot_v4_m9f_source_readiness_probe_v1.py`

The M9F planner introduced in PR #998 provides five checkpoint deadlines. This
research-only gate binds candidate data to a precise checkpoint and distinguishes:

```
M2 OFFICIAL_VERIFIED + causal BTC + causal US2Y/US10Y/DXY/oil
  -> READY_FOR_M3_BUILDER (not publication)
missing/stale/lookahead source -> WAIT_SOURCE
checkpoint expired -> MISSED_NO_CAUSAL_SNAPSHOT
no official M2 -> WAIT_OFFICIAL_ACTUAL
```

## Cross-market source contract

Each provider observation must include:
- `schema=SPOT_V4_INTRADAY_MARKET_OBSERVATION_V1`
- exact instrument identity and unit: US2Y yield % APY; US10Y yield % APY; DXY index points; WTI USD/barrel
- a finite value and source/source_record_id
- original `source_observed_at` and separate `retrieved_at`
- intraday tick or completed intraday bar (not daily close).
- timestamp within checkpoint source-age limit.

**Never set `source_observed_at` to download time.** Fetching historical FRED/Treasury daily data at T0 does not make it valid intraday evidence. If provider data is delayed 15 minutes, mark unavailable. Do not substitute a different instrument (for example a 10Y yield for US2Y) or use an inferred latest point.

## BTC provenance requirement

Reuse the existing `SOP_ANALYSIS_DATA_PACKET_V2` packet. Its canonical SHA256
is verified after removing the hash field itself from provenance (matching the
packet producer). An independent sidecar manifest must bind to that exact
packet SHA and provide separate observed/retrieved times plus source IDs for:
- Binance spot flow,
- Binance USD-M futures open interest,
- funding,
- futures taker flow.

**The existing SOP packet producer does not yet emit this bound sidecar.**
Manually declaring today's timestamp for yesterday's or a previous 5-minute
measurement is prohibited. Until the producer is updated, M9F blocks such input.

## Read-only operator probe

```bash
PYTHONPATH=. python3 scripts/spot_v4_m9f_source_readiness_probe_v1.py \
  --event-state /PATH/M2-immutable-event-state.json \
  --btc-packet /PATH/BTCUSDT.json \
  --btc-capture /PATH/btc-capture-sidecar.json \
  --cross-market /PATH/intraday-cross-market.json \
  --checkpoint 'T+5M' \
  --as-of '2026-10-09T14:05:10+00:00'
```

The probe reads the files and prints status/reasons only. It does **not** access
network, publish an M3 snapshot, change an M7 revision, modify production
pointers, configure a cron, or alter trades.

## Open blockers

1. M9E official actual adapters were merged in PR #997, but root-authorized
   exact-SHA runtime deployment remains a separate operation until receipt PASS.
2. The existing SOP BTC producer needs real source-leg capture timestamps bound
   to packet SHA (not added artificially after packet generation).
3. Verify and integrate genuinely timestamped intraday US2Y/US10Y/DXY/WTI
   providers that are suitable for 5-minute market reaction. Daily-close feeds
   do not qualify.
4. Build M9F bounded scheduler/distribution and immutable M3 publisher; prove
   automatic T0/+5m/+15m/+1h/+4h on real/controlled events, plus recovery.
5. Gate `SPOT_V4_MACRO_REACTION_AUTO=1` behind independent natural-cycle canary.

**Trading authority remains NONE. The gate is not an automatic trading signal.**