# Telegram Private Group — v3.3.32

## Canonical environment

```dotenv
TELEGRAM_BOT_TOKEN=<rotated-token>
TELEGRAM_CHAT_ID=<private-supergroup-id>
TELEGRAM_MESSAGE_THREAD_ID=
SCREENER_TELEGRAM_ENABLED=1
SCREENER_TELEGRAM_NOTIFY_READY=1
SCREENER_TELEGRAM_NOTIFY_SMC_SHADOW=1
SCREENER_TELEGRAM_NOTIFY_DURING_SHADOW=1
SCREENER_TELEGRAM_DELIVERY_STORE=.screener_state/telegram_delivery_v3332.json
SCREENER_ENV_FILE=.env
```

Do not reuse `telegram_delivery_v3331.json`. Migration archives it but intentionally does not merge fingerprints.

## Canonical store

```text
.screener_state/telegram_delivery_v3332.json
```

Schema 1.1 stores:

```text
fingerprint
delivered_at
kind
symbol
mode
status
material_state
```

Material state includes SMC scores/events, nearest resistance, room gate, phase, and pre-pump trigger reference.

## Dedupe contract

Non-READY alerts do not include scan timestamp or plan-generation churn. Fingerprint changes only after material state changes such as status, SMC scores/events, zone identity, room gate, phase, or pre-pump trigger.

READY continues to include immutable plan generation.

## Run-local artifact

Every output directory contains:

```text
telegram_scan_summary_v3332.json
```

This is a scan counter artifact, not the persistent dedupe store:

```json
{
  "artifact_type": "TELEGRAM_SCAN_SUMMARY",
  "delivered_count": 1,
  "deduplicated_count": 2
}
```

## Test

```bash
env \
  -u TELEGRAM_BOT_TOKEN \
  -u TELEGRAM_SPOT_BOT_TOKEN \
  -u TELEGRAM_TOKEN \
  -u TELEGRAM_CHAT_ID \
  -u TELEGRAM_SPOT_CHAT_ID \
  SCREENER_ENV_FILE=.env \
  python scripts/test_telegram_v3332.py
```
