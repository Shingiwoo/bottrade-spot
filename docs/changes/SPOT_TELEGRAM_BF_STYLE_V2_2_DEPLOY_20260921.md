# Spot Telegram BF-style V2.2 / Lifecycle V3.2 — Deployment 2026-09-21

This is deployment evidence only. Normative presentation rules remain owned by
`docs/canonical/sectors/TELEGRAM.md`.

## Source and validation

- Deploy SHA: `6b0399d4d662ba333334bfdad0e8a2af655b15bc`
- PR #174: BF-style presentation
- PR #175: V3 observability alignment
- PR #176: explicit legacy inline-keyboard removal
- Targeted regression: PASS
- Final repository regression: **1636/1636 PASS**

## Runtime evidence

```text
RUNTIME_HASH_PARITY=PASS
ERROR_COUNT=0
LIFECYCLE_MODEL=SPOT_V4_TELEGRAM_SIGNAL_LIFECYCLE_V3_2
LIFECYCLE_CONTRACT=ONE_PUBLIC_EPISODE_ONE_READY_MESSAGE_EDIT_IN_PLACE_BF_STYLE_V1
COPY_TEXT=False
INLINE_KEYBOARD=False
PARSE_MODE=HTML
PUBLIC_ID=BS#NNNNNN
CANONICAL_ID=MSP-*
```

Deployed file SHA-256 parity:

```text
telegram_presentation_v2.py
78a198ed1da0ec0656ef217bc95ad6ecfaccf3d03d0c07083dfd6ffff02e4667

telegram_signal_lifecycle_v2.py
92be4daf96173e166d4c8b08396394c8d78ae271d95eb9202e9b6087832ef5c8

telegram_signal_lifecycle_v3.py
3bb6f2015b3d22d42ee722fb3a56b0a210720607661782af07ddabba9f23a400

spot_v4_multi_strategy_paper_telegram_public_episode_v3.py
11c532c9373655df8afdb6f669073c05ad59baae6708cc39d88f63ab93862c83
```

The runtime receipt is stored at:

`/mnt/spot/ext/tmp/spot_v4_telegram_bf_style_v2_2_6b0399d.deploy.receipt.txt`

## Production render verification

Real runtime evidence was rendered without sending a new Telegram message:

- symbol: MINAUSDT
- public ID: `BS#400394`
- Entry/SL/TP rendered with Telegram HTML `<code>`
- TP1 hit/time rendered
- status rendered as runner active
- market block omitted from compact READY card

## Existing-card migration boundary

A forced edit of an existing card was attempted only up to the point where the
runtime Telegram route is required. SentinelX does not have permission to read
the root-owned systemd EnvironmentFiles, so no Telegram network mutation was
performed by that attempt.

Status:

```text
LIVE_EXISTING_CARD_MIGRATION=PENDING_ROOT_ONLY_ENV_ACCESS
```

New cards use V2.2 immediately. Existing cards migrate on their next material
lifecycle edit, which explicitly sends an empty inline keyboard to remove any
legacy V2.1 buttons.

## Trading boundary

```text
STRATEGY_CHANGE=NO
ENTRY_CHANGE=NO
TARGET_POLICY_CHANGE=NO
READY_CHANGE=NO
BE_CHANGE=NO
LIVE_ORDER_CHANGE=NO
```
