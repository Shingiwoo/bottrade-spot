# Telegram Private Spot Group v3.3.31

## Routing

The standalone Spot screener sends notifications through:

```text
TELEGRAM_BOT_TOKEN
TELEGRAM_CHAT_ID
TELEGRAM_MESSAGE_THREAD_ID optional
```

Supported aliases:

```text
TELEGRAM_TOKEN
TELEGRAM_SPOT_BOT_TOKEN
TELEGRAM_SPOT_CHAT_ID
```

## READY notification

A READY message is sent only after the canonical signal has passed:

- closed-candle trigger and revalidation;
- valid entry, invalidation, target, and R:R;
- current SMC direction consistency;
- nearest-resistance room gate;
- persistent lifecycle claim.

The message reports separate `SMC structure` and `Execution readiness` scores.

## Shadow watch

Shadow alerts remain observational and require:

```text
SCREENER_TELEGRAM_NOTIFY_SMC_SHADOW=1
SCREENER_TELEGRAM_NOTIFY_DURING_SHADOW=1
```

They include current SMC direction and room to the nearest active resistance.

## Material-state deduplication

The fingerprint excludes scan timestamps. A symbol is sent again only after a
material state transition, such as status, structure event, liquidity event,
score, dealing zone, or nearest-resistance change.

State file:

```text
.screener_state/telegram_delivery_v3331.json
```

## Setup

```bash
cp .env.example .env
chmod 600 .env
nano .env
python scripts/test_telegram_v3331.py
```

Never include the real token in repository files, ZIP artifacts, screenshots,
or acceptance logs.
