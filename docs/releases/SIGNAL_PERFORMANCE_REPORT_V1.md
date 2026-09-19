# Signal Performance Report V1

Status: **IMPLEMENTED / VALIDATED / NOT DEPLOYED**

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

One dispatcher is planned for all cadences. No timer is added in this source-only transaction.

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

Read-only validation over 28 immutable MSP snapshots:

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

Snapshot net signal performance was +3.0979848013% under this reporting metric. This is not realized trading PnL and is not used for strategy selection.
