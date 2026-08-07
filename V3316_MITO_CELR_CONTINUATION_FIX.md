# v3.3.16 MITO/CELR Continuation Fix

## MITO defect

The original MITO plan used `EMA50_1H` as invalidation source:

- Entry: approximately 0.02344
- Invalid: approximately 0.0229869
- Source: EMA50_1H

The subsequent chart retained a wider 4H structural support region and
later continued higher. The nearest dynamic indicator was therefore too
noise-sensitive for a hard invalidation.

## Resolution

Main invalidation now:

1. prefers HTF support candidates;
2. applies the configured ATR buffer below support;
3. enforces a minimum ATR distance from entry;
4. recalculates TP1 from known structural targets satisfying 4% and 2R.

## Continuation lane

`CONTINUATION_RECLAIM` catches the next leg when:

- 4–6 recent 15m closes hold EMA13;
- EMA13 rises;
- a higher low forms;
- bearish quote volume contracts;
- price reclaims the previous micro-LH;
- at least 4% room remains;
- price is not severely extended from EMA13.

Trigger timeframe: 5m.

## Outcome honesty

A stopped trade remains `STOP_FIRST`. The replay may additionally record
`stop_then_target=true` when TP1 is reached later. This diagnoses an
invalidation-quality problem without converting a stopped trade into a
win.
