# Telegram BF-style V2.2 / Lifecycle V3.2 Runtime Closeout

Date: 2026-09-21

## Final status

```text
STATUS                    = ACTIVE_DEPLOYED_VALIDATED
SOURCE_GIT_SHA            = 6b0399d4d662ba333334bfdad0e8a2af655b15bc
READY_CARD_PR             = 174
OBSERVABILITY_PR          = 175
LEGACY_KEYBOARD_CLEAR_PR  = 176
```

The Spot READY surface now follows the established Bottrade Futures Telegram
presentation pattern while keeping Spot ownership and trade semantics unchanged.

## Public presentation contract

```text
public identity     = BS#NNNNNN
canonical identity  = MSP-... (internal/audit/BS→BE)
parse_mode          = HTML
Entry / SL / TP     = <code>...</code>
new inline keyboard = none
legacy keyboard     = cleared on V3.2 edit with {"inline_keyboard":[]}
lifecycle           = one public episode → one Telegram card
TP/RUNNER/INVALID   = edit the same entry_message_id
```

Market context remains available in the causal Decision Packet but is not
rendered in the compact READY card.

## Regression

```text
targeted Telegram/SOP regression = 45/45 PASS
full repository regression       = 1636/1636 PASS
```

The full run completed with existing deprecation warnings only; no test failed.

## Runtime source parity

Exact runtime file hashes match source at the final Git SHA:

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

## Public-ID registry recovery

The earlier registry lock blocker is resolved in the active runtime:

```text
public_signal_ids_v1.json      owner=root:root mode=664
public_signal_ids_v1.json.lock owner=root:root mode=664
sentinelx ACL effective        = rw-
```

Natural Multi-Strategy cycles after recovery report `error_count=0`.

## Live Telegram acceptance

A real post-cutover READY card was accepted by Telegram:

```text
Public ID       = BS#400429
Canonical ID    = MSP-29d47ae8907129ec2c18cdd1
Symbol          = MASKUSDT
Strategy        = MACRO_SCALP_V1
Lane            = FAST
Telegram msg ID = 16916
Origin          = SPOT_V4_TELEGRAM_SIGNAL_LIFECYCLE_V3_2
```

Stored entry text uses BF-style HTML `<code>` values and contains no inline
copy keyboard. PR #176 additionally guarantees that a legacy V2.1 keyboard is
explicitly removed when an existing card receives its next V3.2 lifecycle edit.

## Scheduler validation

```text
controlled cycle service exit = 0/SUCCESS
controlled cycle error_count  = 0
natural timer observed_at     = 2026-09-21T02:09:31.124821Z
natural timer error_count     = 0
multi-strategy timer          = ACTIVE
```

## Trading boundary

```text
STRATEGY_CHANGE      = NO
ENTRY_CHANGE         = NO
TARGET_POLICY_CHANGE = NO
READY_CHANGE         = NO
P3_PROMOTION         = NO
BE_CHANGE            = NO
LIVE_ORDER_CHANGE    = NO
```

This closeout changes presentation/transport only.
