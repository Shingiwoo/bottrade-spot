# v3.3.14 Live/Replay Parity

## Defects closed

1. Replay now evaluates the latest trigger candle already closed at
   `detection_at`; it no longer discards the candle used by live revalidation.
2. Trigger timeframe is strategy-owned:
   - Main PULLBACK: 15m
   - Main BREAKOUT / VOL_ANOMALY: 5m
   - Pump FAST_RELOAD: 1m
   - Pump REVERSAL_WATCH / PUMP_SQUEEZE: 5m
3. Live revalidation uses the same mapping and deduplicates frame fetches per
   unique interval.
4. Historical execution at detection uses the last aggregate trade, then the
   latest closed 1m candle, then an explicit immutable-record fallback.
5. A low before detection does not invalidate a plan created at detection.
   A TP1 already reached before detection remains a strict late-pump block.
6. The partial minute containing `ready_at` is reconstructed from aggregate
   trades after READY so pre-READY OHLC does not create false STOP_FIRST.

## Evidence fields

Every historical READY includes:

- `historical_checkpoint.checkpoint_kind`
- `historical_checkpoint.ready_at_equals_detection`
- `historical_checkpoint.trigger_closed_at_or_before_detection`
- `execution_provenance`
- `trigger_timeframe`
- `before_pump_proof`
- ordered `replay_outcome`

## Acceptance

Run:

```bash
bash scripts/replay_acceptance_cohort_v3314.sh
```

The final status remains `FAIL_NO_READY_SIGNAL_PRODUCED` unless at least one
real Binance cohort case passes the canonical historical validator.
