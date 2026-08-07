# Telegram Event Routing — v3.3.33

## Topic mapping

```dotenv
TELEGRAM_THREAD_WATCH=101
TELEGRAM_THREAD_READY=102
TELEGRAM_THREAD_EXECUTION=103
TELEGRAM_THREAD_OUTCOME=104
TELEGRAM_THREAD_INVALID=105
TELEGRAM_THREAD_SYSTEM=106
```

Semua topic menggunakan `TELEGRAM_CHAT_ID` yang sama. Untuk grup berbeda, gunakan:

```dotenv
TELEGRAM_CHAT_WATCH=-100...
TELEGRAM_CHAT_READY=-100...
TELEGRAM_CHAT_EXECUTION=-100...
TELEGRAM_CHAT_OUTCOME=-100...
TELEGRAM_CHAT_INVALID=-100...
TELEGRAM_CHAT_SYSTEM=-100...
```

Family-specific chat ID dan thread ID mengalahkan generic route. Generic `TELEGRAM_CHAT_ID` dan `TELEGRAM_MESSAGE_THREAD_ID` tetap menjadi fallback.

## Event mapping

| Family | Events |
|---|---|
| WATCH | SMC shadow, pre-pump watch, wait trigger/retest |
| READY | READY_SIGNAL |
| EXECUTION | EXECUTED_READY, ENTRY_FILLED, POSITION_OPENED |
| OUTCOME | TP1/TP2/TP3, TARGET_FIRST, SL_HIT, STOP_FIRST, CLOSED |
| INVALID | SIGNAL_INVALIDATED, INVALID_BEFORE_READY, EXPIRED, CANCELLED |
| SYSTEM | startup, test, error, report |

## Dedupe

- WATCH fingerprint tidak menggunakan plan-generation churn.
- READY menggunakan signal/plan generation.
- Lifecycle menggunakan event type + position/signal identity + target index.
- Existing state tidak dihapus saat migrasi.

Canonical store:

```text
.screener_state/telegram_delivery_v3333.json
schema_version=1.2.0
```
