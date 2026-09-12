# Spot V4 MTF Entry Requalification Bridge V1

## Purpose

Close the deterministic gap between `MTF_LIFECYCLE_V2` and the existing V4 entry planner without weakening canonical safety gates.

```text
DETEKSI AWAL
  -> PEMANTAUAN
  -> MTF ENTRY_CANDIDATE
  -> V4 canonical requalification
  -> existing safety gates
  -> V4_SHADOW_READY / SIAP ENTRY paper path when all gates pass
```

## Accepted MTF evidence

The bridge accepts only an active, non-terminal `ENTRY_CANDIDATE` whose latest stage is `ENTRY_REFINEMENT_15M` or `W3_ENTRY_CANDIDATE`. Default candidate age is bounded to 90 minutes. Evidence must causally precede the canonical V4 decision time; future evidence is rejected.

## Authority boundary

The bridge may change only `trigger_valid` from false to true and records causal provenance as `MTF_LIFECYCLE_V2_ENTRY_CANDIDATE`. It cannot bypass or mutate persistent continuation acceptance, TP1 room >= 4%, support validity/maturity, structural risk geometry and stop safety, SMC direction, data freshness, anti-chase, position ownership, or live-order policy.

For an MTF-only symbol the existing V4 stream still reconstructs closed-candle 5m/15m generations and requires persistent acceptance before evaluation. The MTF candidate is therefore not an autonomous READY producer.

## Discovery bridge

Active candidates are prioritized into the existing bounded V4 scan universe, including symbols not yet prioritized by the legacy v3.3.35 discovery lane. The scan cap remains unchanged. A bounded pre-candidate lookback is used so V4 can reconstruct causal generations; outcome data is not used for selection.

## Telegram contract

No Telegram topic is created. `ENTRY_CANDIDATE` remains research observability inside the existing PEMANTAUAN topic. The existing SIAP ENTRY topic remains owned by the existing READY/paper signal path after all safety gates pass.

## Telemetry

`stream_status.json` exposes `mtf_entry_bridge` counters for active candidates, universe additions, trigger requalifications, and candidates that subsequently satisfy all existing V4 qualification gates.

## Safety

`EXECUTION_EFFECT=NONE` for the shadow producer. This change adds no Binance live-order action and does not change room, risk, SMC, support, anti-chase, or persistent-acceptance policy.
