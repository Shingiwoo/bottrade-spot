# Spot V4 Rise Profile V3.1 — Noise Overlay Shadow

## Status

Research-only challenger. `execution_effect = NONE`.

This module does **not** replace PROD READY, mutate strategy behavior, or modify the existing Rise Profile V3 baseline. It exists to test whether noise can be identified without repeating the false-negative behavior observed when V3 was used as a hard filter over PROD READY signals.

## Root cause that motivated V3.1

A paired 145-signal capital replay using the same PROD geometry and the current capital contract showed that applying V3 as a hard READY filter materially degraded the portfolio. The dominant failure mode was false negatives: several profitable PROD signals were classified `NO_EDGE_UNCLASSIFIED`, largely because BTC-relative-strength thresholds were acting as mandatory gates even when absolute coin structure and momentum remained valid.

The research conclusion is therefore architectural, not merely a threshold tweak:

- PROD READY remains the validity authority.
- Rise Profile is a quality/context layer.
- BTC-relative strength remains useful context/ranking evidence but is not a universal veto.
- A `NO_EDGE_UNCLASSIFIED` label alone is insufficient evidence to reject an otherwise valid READY signal.

This mirrors the safety pattern used in Futures quality research: unproven discriminators remain quarantined from canonical hard gates until forward evidence is sufficient.

## V3.1 contract

V3.1 wraps the immutable V3 classifier and adds an observational noise overlay.

Possible overlay states:

- `KEEP`: V3 already has a non-NO_EDGE profile.
- `NOISE_WATCH`: V3 is NO_EDGE, but independent negative evidence is incomplete or inconclusive.
- `NOISE_HIGH_CANDIDATE`: V3 is NO_EDGE and the narrow historical research seed also observes weak absolute 1H momentum plus weak 5m EMA13 persistence.
- `INSUFFICIENT_EVIDENCE`: required causal context is incomplete; fail open.

All states preserve:

- `hard_reject = false`
- `execution_effect = NONE`
- `prod_ready_authority = true`
- `selection_uses_outcome = false`
- `promotion_status = QUARANTINE_FROM_HARD_GATE`

## Initial historical research seed

Only inside the existing V3 `NO_EDGE_UNCLASSIFIED` cohort:

```text
coin_ret_1h_pct <= 0.5
AND
ema5_hold < 4
```

This pair is **not a canonical production threshold**. It was selected only as the narrowest initial shadow candidate that, in the current paired research cohort, marked two losing signals and no winners. More aggressive variants produced larger in-sample gains but also discarded winners and were intentionally rejected as overfit candidates.

The seed must be validated prospectively before any policy promotion.

## Relative strength policy

`rs_role = CONTEXT_ONLY`

Relative strength versus BTC may contribute to profile interpretation, ranking, confidence, or future multi-factor research. It may not, by itself, convert an otherwise valid PROD READY into a hard rejection under V3.1.

## Forward acceptance requirements

V3.1 must remain shadow-only until a new forward cohort is sufficiently mature. A future promotion review should require, at minimum:

1. no material reduction in PROD winner retention;
2. blocked/noise-candidate cohort demonstrably worse than retained cohort;
3. improvement in event-driven capital outcome under the canonical allocator, not merely per-signal average return;
4. adequate sample across more than one market regime;
5. no use of MFE, MAE, settlement, or any post-decision outcome field in classification;
6. an explicit new version if any hard execution gate is ever proposed.

Historical replay is diagnostic evidence only and cannot authorize promotion.

## Canonical capital replay contract used for research

- starting capital: `$600`
- normal entry: `$300`
- fallback entry: `$140`
- TP1: `60%`
- TP2: `20%`
- runner: `20%`
- structural SL unchanged after TP1
- runner SL to BE only after TP2
- TP3 -> lock TP2, TP4 -> lock TP3, etc.
- max hold: `72 hours from actual fill`
- capital recycle: immediate after each realized partial exit
- full compounding: no
- fee baseline: `0.1%` entry and `0.1%` exit

The 72-hour clock is strictly a **position holding clock from fill**. It is not a detection, discovery, setup, or profile-age filter.

## Safety

V3.1 changes no PROD runtime behavior in this branch.

```text
READY_MUTATION=NO
STRATEGY_MUTATION=NO
PAPER_MUTATION=NO
EXECUTOR_MUTATION=NO
TELEGRAM_MUTATION=NO
LIVE_ORDER_CHANGE=NO
EXECUTION_EFFECT=NONE
```
