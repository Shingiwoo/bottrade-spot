# SPOT V4 TERMINAL IMPULSE HISTORICAL REPLAY 12M V1 — BOUNDED MEMORY RUNNER

## Purpose

This runner exists only to make the already-validated 12-month historical replay practical at full Binance Spot USDT scale.

The validated base implementation is:

- model: `SPOT_V4_TERMINAL_IMPULSE_HISTORICAL_REPLAY_12M_V1`
- base SHA: `e309d2a68893f25236268b184fa107cf2fd5ad9f`
- terminal feature contract SHA256: `3a4735a6a3a079076c12920a661bd7325d3aeaf9c032fc1609fe4aa498b16643`

The bounded runner changes only the in-memory representation used while rebuilding historical discovery checkpoints. It does not change the research contract or strategy semantics.

## Why this hardening is needed

The base V1 compiles every historical hourly ticker point into a nested Python dictionary and retains all of those dictionaries for every symbol during the discovery phase. That approach is acceptable for the validated 12-symbol/48-hour smoke test but can consume several GiB of Python-object memory when scaled to roughly 500 symbols over one year.

The bounded runner stores the same rolling 24-hour ticker values in pandas numeric columns and creates one ordinary ticker dictionary only when a symbol advances to a new hourly observation.

Storage marker:

`PANDAS_COLUMNAR_NO_PER_BAR_NESTED_DICTS`

## Frozen semantics

The following remain owned by the validated V1 code and are not reimplemented here:

- frozen current-active Binance Spot USDT universe;
- historical pre-listing exclusion through missing 1h kline availability;
- 15-minute checkpoint sequence;
- dynamic Main admission;
- gainer diagnostic selection;
- leader-rotation selection;
- Pump discovery selection;
- episode gap and maximum-span rules;
- persistent acceptance;
- room, risk, SMC and anti-chase evaluation;
- structural invalidation;
- +4% outcome proxy;
- canonical ordered TP1 replay;
- terminal-impulse feature formulas and feature hash;
- point-in-time and no-lookahead contract;
- report construction;
- no threshold sweep, classifier training or aggregate score.

The runner explicitly declares:

- `READ_ONLY=True`
- `EXECUTION_EFFECT=NONE`
- `PRODUCTION_GATE_CHANGE=NO`
- `THRESHOLD_CHANGE=NO`
- `COHORT_RESET=NO`
- `DISCOVERY_SEMANTICS_CHANGE=NO`

## Parity requirement

The bounded ticker table must numerically match `compile_hourly_ticker_series()` from the validated V1 for:

- last price;
- 24h price change;
- 24h quote volume;
- 24h base volume;
- 24h trade count;
- 24h high;
- 24h low;
- availability timestamp.

A fixture test also runs both discovery builders against the same cached data and requires identical episodes plus identical core discovery metrics.

## Invocation

The runner accepts the same CLI as the validated V1 because it installs the bounded discovery builder and then delegates to `hist.main()`.

Example:

```bash
python scripts/spot_v4_terminal_impulse_historical_replay_12m_v1_bounded.py \
  --target /home/coin_screener_v4_0_0_rc1_1 \
  --research-root /mnt/spot/ext/replay/spot_v4_terminal_impulse_historical_replay_12m_v1_full \
  --source-git-sha <PINNED_SHA> \
  --start 2025-08-19T14:31:19.632524+00:00 \
  --end 2026-08-19T14:31:19.632524+00:00 \
  --discovery-scope FULL_DISCOVERY \
  --phase preflight
```

The replay remains resumable through the same V1 phases:

1. `preflight`
2. `cache`
3. `discover`
4. `evaluate`
5. `report`
6. `status`

## Operational rule

Forward shadow must remain active and keep its immutable cutover:

`2026-08-19T14:31:19.632524+00:00`

The 12-month replay must use a separate research root and must never modify:

- active runtime;
- paper execution state;
- live execution state;
- FAIR collector;
- forward shadow state or journal;
- room threshold;
- risk policy;
- SMC policy;
- anti-chase policy.

## Interpretation

This hardening is an operational scalability change only. A successful bounded-memory replay is still historical evidence, not permission to modify production. The research decision remains:

`HISTORICAL_EVIDENCE_ONLY_NO_POLICY_DECISION`
