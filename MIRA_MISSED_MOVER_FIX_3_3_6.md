# MIRA Missed-Mover Closure — v3.3.6

## Evidence

Historical command yang sebelumnya menghasilkan nol kandidat:

```bash
python coin_screener_v3_3.py \
  --symbol MIRAUSDT \
  --as-of 2026-07-21T22:47:40Z \
  --pump-only
```

## Root cause

```text
ROOT_CAUSE_1=UNIVERSAL_4H_COMPRESSION_GATE
ROOT_CAUSE_2=LAGGING_4H_FLOW_HARD_BLOCK
ROOT_CAUSE_3=PUMP_UNIVERSE_TRUNCATED_BY_MAX_SYMBOLS_VOLUME_RANK
```

MIRA mempunyai signature closed 1H:

```text
prior impulse=11.94%
pullback=7.556%
hold above impulse base=3.483%
reload range=1.205%
EMA13 hold=true
quote-volume reacceleration=2.691x
room to prior high=8.173%
```

## Closure

```text
FAST_RELOAD_LANE=implemented
WAIT_TRIGGER_SENDABLE=implemented
FLOW_4H_CONFLICT=warning_before_trigger
FLOW_4H_CONFLICT=risk_at_trigger
PUMP_CAP_INDEPENDENT=implemented
ENTRY_ZONE=implemented
INVALID_BELOW=implemented
TARGETS=implemented
TP1_MIN=4%
RR_MIN=2.0
```

## Acceptance state

```text
LOCAL_COMPILE=PASS
LOCAL_UNIT_TESTS=48/48 PASS
MIRA_POINT_IN_TIME_FIXTURE=PASS
LIVE_VPS_BINANCE_ACCEPTANCE=PENDING
```
