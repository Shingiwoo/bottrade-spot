# SPOT V4 RC2 Multi-Generation Fast-Entry Replay V2

## Status

```text
STATUS                 = ACTIVE SHADOW / RESEARCH
MODEL                  = SPOT_V4_RC2_MULTI_GENERATION_FAST_ENTRY_REPLAY_V2
EXECUTION_EFFECT       = NONE
STRATEGY_CHANGE        = NO
COHORT_RESET           = NO
LIVE_ORDER_CHANGE      = NO
PRODUCTION_GATE_CHANGE = NO
```

This replay is a narrow successor-design diagnostic over the immutable V4 RC1 paper cohort. It does not mutate canonical READY, Telegram, paper execution, the active runtime, or live-order safety.

## Why V2 exists

V1 (`SPOT_V4_RC2_FAST_ENTRY_REPLAY_V1`) selected the latest mature structural generation before the frozen RC1 READY timestamp. The two known execution-repair controls showed that this was too narrow:

- SNDK's selected latest generation appeared only minutes before RC1 READY and already had zero room, while earlier lower-timeframe acceptance existed substantially earlier;
- ROBO's selected latest generation produced essentially the same entry/stop geometry as RC1, so it could not test the earlier opportunity that the forensic had identified;
- neither repair control converted from `STOP_FIRST` to `TP1_FIRST` under V1.

V2 therefore changes only the replay candidate-selection scope. It does **not** relax production safety.

## Multi-generation candidate scope

For each frozen RC1 signal, V2 reconstructs all raw structural generations within a bounded pre-READY lookback and keeps only generations whose higher-low evidence was already confirmed before the generation trigger.

```text
RC1 READY timestamp
        ↑
up to 4h bounded lookback
        ↓
Generation 1 ── confirmed HL ── trigger
Generation 2 ── confirmed HL ── trigger
Generation 3 ── confirmed HL ── trigger
...
```

Every mature generation is evaluated chronologically. Future TP/SL outcome is not used to choose which generation to test.

## Fast timing policies

V2 reuses the V1 timing policies:

```text
FAST_1M_HOLD4_W15
  4 closed 1m candles above a rising EMA13
  acceptance must occur within 15 minutes after that generation's trigger

FAST_3M_HOLD4_W30
  4 closed 3m candles above a rising EMA13
  acceptance must occur within 30 minutes after that generation's trigger

FAST_MULTI_GEN_EARLIEST_1M3M
  earliest qualified candidate across every mature generation and both policies
```

The combined candidate is selected by timestamp only, with deterministic tie-breaking. Outcome is recorded only after selection for evaluation.

## Point-in-time maturity gate

A fast candidate fails closed unless:

```text
higher_low_confirmed_at <= generation_trigger_at <= candidate_at
```

This prevents the replay from using a higher-low that was not yet knowable when the candidate would have been emitted.

## Safety recomputation

Lower-timeframe EMA acceptance remains a timing primitive, not a quality shortcut. Every candidate is still evaluated with the existing point-in-time Spot research geometry:

```text
structural pullback / higher-low evidence
breakout acceptance
volume acceleration
anti-chase
Spot S&R
room >= existing minimum
accepted execution support
structural invalidation / stop
mode risk cap
SMC direction gate
plan completeness / RR semantics
```

V2 does not globally relax volume confirmation, room, risk, SMC, or anti-chase.

## Preservation-first decision rule

Existing RC1 winners remain hard regression controls.

```text
RC1 TP1_FIRST
+ V2 fast takeover
+ V2 STOP_FIRST
→ REJECT_FAST_POLICY_WINNER_REGRESSION
```

A useful repair result requires the opposite pattern:

```text
RC1 classification = REPAIR_LATE_OR_TIGHT_EXECUTION
V2 candidate        = qualified ex ante
V2 replay outcome   = TP1_FIRST
winner stop regression = 0
```

This is research evidence only. It does not automatically authorize a PAPER cutover.

## Wrong-direction boundary

Fast entry and wrong-direction rejection remain separate problems. A stopped signal is not excluded merely because it later lost. Any future direction gate must be based on pre-entry point-in-time evidence. Hindsight labels from the RC1 forensic remain analysis outputs only.

## Market Intelligence boundary

No exact historical order-book, executed-flow, CVD, cross-venue, or spot/perp evidence is fabricated from OHLCV. A later forward successor may use timestamped Market Intelligence confirmation, but V2 does not claim historical microstructure exactness.

## Script

```text
scripts/spot_v4_rc2_multi_generation_fast_entry_replay_v2.py
```

Default report:

```text
/mnt/spot/ext/replay/spot_v4_rc2_multi_generation_fast_entry_replay_v2.json
```

Run after refreshing `SPOT_V4_ENTRY_TIMING_FORENSIC_V1`:

```bash
GIT=/home/bottrade-spot-sync
RUNTIME=/home/coin_screener_v4_0_0_rc1_1
PY="$RUNTIME/.venv/bin/python"

"$PY" "$GIT/scripts/spot_v4_rc2_multi_generation_fast_entry_replay_v2.py" \
  --git-root "$GIT" \
  --runtime-root "$RUNTIME" \
  --v1-report /mnt/spot/ext/replay/spot_v4_entry_timing_forensic_v1.json \
  --output /mnt/spot/ext/replay/spot_v4_rc2_multi_generation_fast_entry_replay_v2.json
```

## Promotion boundary

This branch does not prepare or perform RC2 cutover. The active RC1.1 runtime remains unchanged. A successor PAPER version should be prepared only if the multi-generation ex-ante policy repairs demonstrated execution failures without introducing observed winner regressions, while separate wrong-direction handling is supported by point-in-time evidence.

Live-money execution remains hard-blocked regardless of replay results.
