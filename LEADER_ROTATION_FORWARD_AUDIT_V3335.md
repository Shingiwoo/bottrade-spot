# Leader Rotation and Forward High-Mover Audit v3.3.35

## Purpose

The discovery audit separates three questions that were previously conflated:

1. Was an active Spot symbol present in the denominator?
2. Was it discovered before its first sampled +4% expansion?
3. Did it reach WATCH, ARMED, or READY before that expansion?

## Discovery sources

```text
SCAN_ACCELERATION
EARLY_MOMENTUM
TOP_GAINER
VOLUME_ROTATION
NEAR_24H_HIGH
REVERSAL
SCORE_FILL
```

Source quotas prevent one list—especially 24-hour top gainers—from consuming the
entire candidate budget. Membership grants only diagnostic evaluation.

## Forward classifications

```text
READY_BEFORE_4PCT
ARMED_BEFORE_4PCT
WATCH_BEFORE_4PCT
DISCOVERED_BEFORE_4PCT
MISSED_HIGH_MOVER
LATE_OR_UNDISCOVERED_4PCT_MOVER
NO_HIGH_MOVER
```

A high mover is defined by default as a sampled forward return of at least 8%
within the 24-hour research horizon. The first +4% timestamp is the early-recall
boundary.

## State

```text
.screener_state/forward_high_mover_v3335.json
.screener_state/forward_high_mover_v3335.jsonl
```

The JSON file contains active checkpoints and cumulative counters. Resolved
observations are appended to JSONL. The tracker is read-only with respect to
strategy and execution state.

## Report

```bash
python scripts/spot_outcome_cohort_audit_v3335.py \
  --state shadow_acceptance_v3335/forward_high_mover_v3335.json \
  --output-dir shadow_acceptance_v3335/forward_audit
```

Operational snapshot:

```bash
python scripts/continuous_coverage_monitor_v3335.py \
  --shadow-root shadow_acceptance_v3335
```

## Interpretation

Do not tune from a single mover or an incomplete horizon. Primary recall metrics
become decision-grade only after at least 20 mature +8% episodes. Exact peak and
first-touch timing should be independently replayed from Binance Spot 1-minute
candles or aggregate trades when a case is promoted into a control fixture.
