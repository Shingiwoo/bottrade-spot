# v3.3.20 Dynamic Main and Pump Promotion

## Main Core formula

Eligible market:

- Binance Spot USDT pair after asset exclusions;
- last price > 0;
- quote volume > 0;
- absolute 24-hour change < 60%.

Exact threshold:

```text
rank = ceil(0.60 * N)
q60 = sorted_quote_volumes[rank - 1]
main_core_threshold = max(750,000 USDT, q60)
```

This is the nearest-rank percentile; there is no interpolation.

## Pump-to-Main promotion

A non-Core Pump record is promoted only when all gates pass:

- Pump record exists and is sendable;
- Pump status is WAIT_TRIGGER, WAIT_RETEST, or READY_CANDIDATE;
- lane is FAST_RELOAD, REVERSAL_WATCH, or PUMP_SQUEEZE;
- no severe chase;
- quote volume passes the dynamic nearest-rank q25 promotion threshold,
  bounded by a 250,000 USDT floor;
- at least 500 trades in 24 hours;
- bid/ask spread <= 0.60%;
- entry zone, invalidation, and targets are complete;
- room from entry reference to TP1 is at least 4%.

Promotion only grants Main evaluation. It never grants READY and does not
bypass Main lane rules, trade-plan rules, revalidation, or anti-chase.

## Data fetch

Pump snapshots now use Main-depth 1D/4H/1H history. Promotion adds only
the absent 15M frame before running the Main evaluator.

## Required metrics

- market_total;
- market_eligible;
- main_core_volume_threshold_usdt;
- main_core_eligible;
- main_core_admitted;
- main_core_truncated;
- main_rejected_liquidity;
- main_promotion_considered;
- main_promoted_from_pump;
- main_promotion_rejected;
- main_promotion_rejection_reasons;
- main_selected_total.

## Domain forensics

`replay_acceptance_cohort_v3320.sh` also writes:

- `forensics_v3320/stop_first_forensics_v3320.json`;
- `forensics_v3320/stop_first_forensics_v3320.csv`.

MIRA and MITO remain regression controls. A PR still fails mandatory
acceptance when no valid historical READY_SIGNAL is produced.
