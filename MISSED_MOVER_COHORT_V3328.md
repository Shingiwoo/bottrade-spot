# Missed-Mover Cohort v3.3.28

## Evidence rule

The screenshot ranking is not replayed until its rolling 24-hour percentage can be reproduced from Binance Spot data.

The reconstruction uses:

1. a stated screenshot local time and timezone;
2. bounded cross-sectional timestamp inference;
3. the last aggregate trade at or before the selected timestamp;
4. the first aggregate trade at or after the minute-aligned rolling-window open;
5. one-minute OHLC only when aggregate trades are unavailable;
6. a strict percentage-point and reference-time tolerance.

## Fail-closed behavior

When parity fails:

```text
strategy_replay_skipped=true
strategy_replay_skip_reason=RANKING_PARITY_NOT_PROVEN
```

A parity failure is an evidence failure, not a strategy failure.

## Output fields

The artifact includes:

- `stated_screenshot_at`
- `timestamp_inference`
- `screenshot_price_source`
- `reference_price_source`
- `rolling_window_contract`
- `change_error_pct_points`
- `reference_time_error_minutes`
- adaptive checkpoints and first READY only for parity-passing symbols.
