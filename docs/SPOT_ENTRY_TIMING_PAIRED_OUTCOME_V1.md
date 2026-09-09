# Spot V4 Entry Timing Paired Outcome V1

Status: **research-only / corroborating paired evidence / no promotion gate**

This evaluator consumes immutable records from `SPOT_V4_ENTRY_TIMING_PAIRED_SHADOW_V1`.
Each record already contains, for one exact signal ID:

- factual production/paper entry or fill;
- alternative 15M structure + 5M refinement entry;
- timing lead;
- entry-price improvement;
- immutable native structure provenance.

The evaluator does not perform a symbol-only join.

## Outcome contract

For both factual and alternative entry, the evaluator measures on closed 1m Binance bars:

```text
+4% from that entry
vs
24-hour horizon
```

It records MFE and MAE from each entry price.

Pair states are:

- `BOTH_TARGET4`
- `ALTERNATIVE_ONLY_TARGET4`
- `FACTUAL_ONLY_TARGET4`
- `NEITHER_TARGET4`
- `PENDING`

## Critical anti-lookahead rule

The alternative entry occurs before the factual production decision in many pairs.
Therefore the evaluator **must not borrow the later factual structural invalidation as the alternative stop**.

That would leak information that did not exist at the alternative decision time.

For this reason paired outcome V1 is corroborating timing evidence only. It is not a standalone risk or production-promotion gate.

## Metrics

The summary reports:

- complete and pending exact pairs;
- factual +4% rate;
- alternative +4% rate;
- alternative uplift in percentage points;
- entry timing lead;
- entry-price improvement for LONG;
- target-event lead when both hit +4%;
- factual vs alternative MFE;
- factual vs alternative MAE.

`DESCRIPTIVE_READY` requires 10 complete pairs. Before that the state is `WAIT_SAMPLE`.

## Safety

```text
PRODUCTION_MUTATION=NO
STRATEGY_MUTATION=NO
READY_MUTATION=NO
PAPER_EXECUTION_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
PROMOTION_GATE=NO
```
