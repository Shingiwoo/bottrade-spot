# Episode-level acceptance v3.3.29

Satu simbol dapat menjadi positive dan negative control pada episode berbeda. Key canonical:

```text
symbol + trigger_closed_at + lane + entry_zone + invalid_below + tp1
```

## Required results

```text
PUMP_POS_EDU_20260724T030459Z=TARGET_FIRST
PUMP_POS_BEAMX_20260724T041959Z=TARGET_FIRST
CONT_NEG_OPN_20260724T030459Z=STOP_FIRST
PUMP_PENDING_STEEM_20260724T041959Z=PENDING_PLAN_GEOMETRY
```

Chart peak tidak cukup. Ordered aggTrades harus membuktikan:

```text
trigger → entry-zone fill → TP1 sebelum invalid
```
