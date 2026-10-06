# Spot V4 — Capital Rotation Historical Replay V2 — 2026-10-06

Status: **SOURCE VALIDATED / SHADOW ONLY / PRODUCTION CUTOVER PENDING**

## Scope

Historical Replay V2 separates causal detection-time evidence from post-detection evaluation:

```text
SNAPSHOT T0
→ replay/scoring source only
→ no lookahead
→ no future outcome read

OUTCOME AFTER T0
→ independent validation sidecar
→ mature outcome only
→ never fed back into scoring
```

## Snapshot T0

Source:

```text
/mnt/bottrade-data/market/binance/spot/capital_rotation_v1/replay/summary/YYYY-MM-DD.json
```

Preserved guarantees:

```text
NO_LOOKAHEAD = TRUE
FUTURE_OUTCOME_READ = FALSE
DECISION_AUTHORITY = NONE
EXECUTION_EFFECT = NONE
```

The UI shows snapshot day/time, candidate count, state counts, taxonomy coverage, and top rotation states/scores available at T0.

Historical replay still has no live ignition Tier B, so the UI does not fabricate historical live RS/OI/IGN evidence.

## Outcome After T0

Source:

```text
research/spot_v4_capital_rotation_v1/validation/holdout_latest.json
```

Only mature `detection_rows` matching the replay snapshot day are projected.

Available evaluator fields:

- validation entry price;
- +5% hit and time-to-hit;
- +10% hit and time-to-hit;
- +20% hit and time-to-hit;
- MFE 72H;
- MAE 72H;
- mature=true.

The endpoint rejects validation artifacts that claim non-NONE decision authority or future-outcome feedback into score.

## Explicitly unsupported / not fabricated

Current producer does not provide:

- +3% outcome;
- MFE 1H / 6H / 24H;
- Top20 / Top10 / Top5 post-detection rank outcome.

The UI states these are unavailable rather than estimating them.

## Runtime preview acceptance

Date: 2026-09-25

```text
model                         = SPOT_V4_WEB_CAPITAL_ROTATION_REPLAY_V2
T0 candidates                 = 25
no_lookahead                  = TRUE
replay future_outcome_read    = FALSE
mature evaluation detections  = 5
evaluation horizon            = 72H
future feedback into score    = FALSE
```

Example evaluation rows include QI, RUNE, and TAO, each with actual +5/+10/+20/MFE72/MAE72 outcome fields from the validation artifact.

## Verification

```text
JS syntax                    = PASS
Targeted replay/UI regression= 25 PASS
Runtime preview              = PASS
Full Capital Rotation suite  = 107 PASS / 1 SKIP
```

## Authority boundary

```text
DECISION_AUTHORITY = NONE
EXECUTION_EFFECT = NONE
READY_MUTATION = NO
PAPER_MUTATION = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
```
