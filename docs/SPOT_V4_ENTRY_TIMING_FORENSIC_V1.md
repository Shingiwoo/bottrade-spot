# SPOT V4 Entry Timing Forensic V1

## Status

```text
STATUS               = ACTIVE SHADOW / RESEARCH
MODEL                = SPOT_V4_ENTRY_TIMING_FORENSIC_V1
EXECUTION_EFFECT     = NONE
STRATEGY_CHANGE      = NO
COHORT_RESET         = NO
LIVE_ORDER_CHANGE    = NO
```

This is a read-only diagnostic for the existing RC1 paper cohort. It does not mutate strategy state or order behavior.

## Objective

The initial 2026-08-15 RC1 audit contained 18 frozen signals: 6 `TP1_FIRST`, 10 `STOP_FIRST`, and 2 `WINDOW_OPEN`.

The forensic follows three rules:

1. Preserve existing `TP1_FIRST` cases as regression controls.
2. If a `STOP_FIRST` case later reaches its original frozen TP1 inside a bounded lookahead, classify it as an entry-timing / invalidation-geometry repair candidate rather than a direction failure.
3. A `STOP_FIRST` case may become a direction-failure candidate only after the configured bounded post-stop window is complete and recovery is still weak.

If the post-stop window is still incomplete, the case remains `UNRESOLVED_DIRECTION_OR_EXECUTION`. Positive evidence that the original TP1 was reached after stop can be accepted before the window expires; absence of recovery cannot be treated as direction failure early.

Open, ambiguous, and no-fill cases are not forced into a direction conclusion.

## EMA13 timing probe

The script checks whether a rising EMA13 hold of four closed candles was already available before RC1 READY on `1m`, `3m`, `5m`, or `15m`.

The 1m/3m result is diagnostic only. It does not create a new READY rule. Any successor must still revalidate the existing room, support/invalidation, risk, SMC-direction, freshness, and anti-chase contracts at the proposed earlier timestamp.

## Classifications

```text
KEEP_RC1_WINNER_PATH
REPAIR_LATE_OR_TIGHT_EXECUTION
DIRECTION_FAILURE_CANDIDATE
UNRESOLVED_DIRECTION_OR_EXECUTION
OPEN_NO_DECISION
AMBIGUOUS_NO_DECISION
NO_FILL_NO_DECISION
```

`KEEP_RC1_WINNER_PATH` is the preservation control. `REPAIR_LATE_OR_TIGHT_EXECUTION` identifies cases where the original TP1 is reached only after a stop. `DIRECTION_FAILURE_CANDIDATE` is available only after a completed bounded observation window and is hindsight classification only; a successor would still need point-in-time negative-direction evidence before changing decision eligibility.

## Market-intelligence boundary

This script does not claim exact historical order-book or trade-flow reconstruction. It records that market-intelligence microstructure was not used for the retrospective classification. Future forward research may add timestamped microstructure confirmation, but no historical order-book evidence is invented from OHLCV.

## Script

```text
scripts/spot_v4_entry_timing_forensic_v1.py
```

Default report:

```text
/mnt/spot/ext/replay/spot_v4_entry_timing_forensic_v1.json
```

Run from the mutable Git workspace against the frozen RC1.1 paper runtime:

```bash
GIT=/home/bottrade-spot-sync
RUNTIME=/home/coin_screener_v4_0_0_rc1_1
PY="$RUNTIME/.venv/bin/python"

cd "$GIT"
"$PY" scripts/spot_v4_entry_timing_forensic_v1.py \
  --git-root "$GIT" \
  --runtime-root "$RUNTIME" \
  --output /mnt/spot/ext/replay/spot_v4_entry_timing_forensic_v1.json
```

The report is research evidence only. A strategy successor, if later justified, requires a separately reviewed version and its own forward cohort.