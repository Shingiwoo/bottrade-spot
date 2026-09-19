# Telegram Topology Inventory — Pre V2

Status: **READ-ONLY BASELINE / NO RUNTIME CHANGE**

Captured before Telegram Presentation V2 source promotion.

| Producer | Current public role | Authority | Planned V2 action |
|---|---|---|---|
| Initial Detection | detection alert | presentation | KEEP / normalize to 👀 DETEKSI |
| Monitoring | monitoring alert | presentation | normalize to 🟠 PEMANTAUAN |
| Canonical READY | SIAP ENTRY | presentation | KEEP |
| MSP lifecycle | READY plus separate lifecycle update | presentation | consolidate into one SIAP ENTRY message |
| Public Episode | dedup/arbitration | routing internal | KEEP |
| Major Mover | public research alert | research presentation | retire public route at deploy; keep internal classification |
| System | operational alert | ops | KEEP |

The active public episode arbitration rule is preserved:

```text
PUBLIC_EPISODE_FIRST_PUBLICATION_WINS
```

Runtime baseline:

```text
SPOT_TIMER_COUNT = 12
SOP_TIMER_COUNT = 0
MAJOR_MOVER_TIMER = spot-v4-major-mover-telegram-v1.timer
MULTI_STRATEGY_TIMER = spot-v4-multi-strategy-paper-v1.timer
```

No timer/service/Telegram route was changed by this inventory.
