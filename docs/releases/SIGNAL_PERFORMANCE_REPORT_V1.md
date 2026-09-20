# Signal Performance Report V1.1

Status: **V1.1 PRESENTATION PATCH / DEPLOYMENT PENDING**

## Authority

```text
REPORTING_ONLY = TRUE
READY_OWNER = FALSE
STRATEGY_OWNER = FALSE
EXIT_OWNER = FALSE
EXECUTION_EFFECT = NONE
```

Inputs are SOP Decision Packet + Update Packet only.

Cadences:

```text
DAILY
WEEKLY
MONTHLY
```

One dispatcher handles all cadences. Controlled deployment replaces the public Major Mover timer with this dispatcher, preserving the total Spot timer count.

## Outcome semantics

One signal contributes at most one value:

```text
highest reached target return_pct
OR
invalidation loss before TP1
```

If TP3 is the highest target, only TP3 return contributes. TP1+TP2+TP3 are not summed.

The report exposes:

```text
total / open / closed / invalid
TP outcome / SL before TP1 / Closed after TP / Other closed
TP1..TP10 cumulative reach
highest target distribution
gross winning outcome
invalid loss
net signal performance
lane / strategy / profile breakdown
TP conversion matrix
```

The metric is **NET SIGNAL PERFORMANCE**, not realized paper PnL.

```text
realized_paper_pnl = null
```

Realized paper PnL remains disabled until profile-specific exit authority is promoted.

## Telegram

All report cadences use one public topic:

```text
📊 LAPORAN
```

Message titles distinguish:

```text
📊 LAPORAN HARIAN
📊 LAPORAN MINGGUAN
📊 LAPORAN BULANAN
```

## Historical validation

Latest read-only validation over 41 immutable MSP snapshots:

```text
SIGNAL_COUNT_RECONCILES = PASS
OPEN + CLOSED = TOTAL = PASS
TP cumulative monotonic = PASS
HIGHEST_BUCKET_SUM = TOTAL = PASS
NO_SIGNAL_DOUBLE_COUNT = PASS
TARGET_RETURN_PARITY = PASS
DAILY schema = PASS
WEEKLY schema = PASS
MONTHLY schema = PASS
```

Snapshot net signal performance was +24.5712965902% under this reporting metric. This is not realized trading PnL and is not used for strategy selection.


## Timer replacement

~~~text
retire public route:
spot-v4-major-mover-telegram-v1.timer

activate:
spot-v4-signal-performance-report-v1.timer

Major Mover internal research = PRESERVED
Major Mover public Telegram   = RETIRED
expected Spot timers          = 12 -> 12
~~~

Dry-run is read-only: it sends no Telegram message, writes no report/state
artifact, and does not invoke the mutable Major Mover research cycle.


## Coverage metadata V1.1

Each Telegram report identifies the exact reporting period in WIB and the first
and last Signal ID included in that cohort.

Signal bounds are ordered by decision_at ascending with Signal ID as a
deterministic tie-breaker. They are not derived from filename order or lexical
Signal ID order.

Daily example:

Periode: 20 Sep 2026 (WIB)
Signal ID: MSP-... → MSP-...

Weekly example:

Periode: 14–20 Sep 2026 (WIB)
Signal ID: MSP-... → MSP-...

An empty cohort renders:

Signal ID: - (tidak ada signal)

This patch does not change report math, outcome accounting, cadence scheduling,
strategy, READY, targets, BE, or live-order semantics.
