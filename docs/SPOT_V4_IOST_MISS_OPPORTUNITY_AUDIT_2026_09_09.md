# Spot V4 IOST Miss-Opportunity Audit — 2026-09-09

## Observed production evidence

IOST/USDT entered Telegram early monitoring at 2026-09-08 21:18 WIB with checkpoint price 0.000894. At 2026-09-09 21:03 WIB the monitored price was 0.001341 (+50.00%).

The discovery pipeline had valid bullish SMC evidence by the later scans, but the symbol was not present in active strategy-evaluation discovery output until much later than the early monitoring detection. This creates an observability/evaluation-universe gap.

At 2026-09-09 18:15 WIB a causal scan showed:
- status WATCH_SETUP;
- best mode VOL_ANOMALY;
- support maturity PASS;
- room to resistance 5.319% (room gate PASS);
- plan blockers empty.

At later scans, including around 21:15 WIB, the symbol was correctly blocked from a new trade because it was inside/near active 15M resistance and room fell below the 4% minimum. Therefore the current anti-chase/room gate is not to be relaxed.

## Fixes in this change

### Telegram V5.3 presentation fallback

When `feature_snapshot.pre_pump_structure` does not contain room/support fields, the presentation bridge falls back to the canonical top-level `support_resistance` payload. `plan_blockers` is also used before generic blockers. This fixes false `Room: BELUM TERSEDIA` / `Support: BELUM VALID` output for records such as IOST without changing qualification.

### Early Tracker Universe Bridge Shadow V1

A research-only selector identifies symbols that are already in early high-mover tracking but are absent from the active strategy-evaluation universe. It has no execution effect and cannot create READY or orders.

The purpose is to measure whether continuous evaluation of early-tracked symbols would have exposed earlier valid candidate windows before late-stage room/anti-chase rejection.

## Safety invariants

- Strategy mutation: NO
- READY policy mutation: NO
- Room minimum mutation: NO
- Anti-chase mutation: NO
- Paper execution mutation: NO
- Live order change: NO
- Cohort reset: NO
