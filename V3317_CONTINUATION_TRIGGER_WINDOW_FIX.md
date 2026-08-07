# v3.3.17 Continuation Trigger and Window Maturity

## Continuation READY contract

- entry trigger = micro-LH;
- entry zone centered on micro-LH;
- latest closed 5m >= micro-LH;
- ask inside entry zone;
- anti-chase and spread pass;
- no continuation quality risk;
- mode risk/TP1 bounds pass.

## Exact Main mode bounds

| Mode | Maximum risk | Maximum TP1 |
|---|---:|---:|
| PULLBACK | 5% | 15% |
| BREAKOUT | 4% | 15% |
| VOL_ANOMALY | 4% | 12% |
| CONTINUATION_RECLAIM | 5% | 15% |

## Replay maturity

`FILLED_NO_EVENT` is converted to
`PENDING_INCOMPLETE_WINDOW` when available Binance data has not reached
the requested replay end. Pending is neither pass nor confirmed fail.
