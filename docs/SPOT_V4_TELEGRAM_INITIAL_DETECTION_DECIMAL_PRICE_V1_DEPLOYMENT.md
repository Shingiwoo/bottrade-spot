# Spot V4 Telegram Initial Detection Decimal Price V1 — Deployment Evidence

Date: 2026-09-11

## Scope

Presentation-only correction for `🔎 DETEKSI AWAL` so micro-priced Spot symbols never render `checkpoint_price` using scientific notation.

Examples validated on the deployed runtime:

```text
PEPE  3.34e-06    -> 0.00000334
SHIB  5.1e-06     -> 0.0000051
MICRO 1E-8        -> 0.00000001
ASTER 0.71400000  -> 0.714
```

## Git provenance

```text
PR=#33
DEPLOY_SHA=ed7be930d2e92937bb97e84719d5c3e4aca2127c
SOURCE_PATH=screener_v33/spot_v4/telegram_initial_detection_v1.py
GIT_BLOB=6ceeb49cf4eaed98c5e61d60641725695872bcac
```

## Runtime validation

```text
RUNTIME_BLOB=6ceeb49cf4eaed98c5e61d60641725695872bcac
RUNTIME_BLOB_PARITY=PASS
RUNTIME_SHA256=9e084d58ce6a75313d4bebc1771cbee0a3d1de87014f80988c1a67a08fbf6431
PY_COMPILE=PASS
TARGETED_FORMATTER_TEST=PASS
SCIENTIFIC_NOTATION_OUTPUT=BLOCKED
```

Deployment receipt:

```text
/mnt/spot/ext/tmp/spot_v4_initial_detection_decimal_price_ed7be93.deploy.receipt.txt
```

No real Telegram test message was sent during validation.

## Invariants

```text
CHECKPOINT_PRICE_SOURCE_CHANGE=NO
DISCOVERY_CHANGE=NO
STRATEGY_CHANGE=NO
ENTRY_PLANNER_CHANGE=NO
READY_POLICY_CHANGE=NO
ANTI_SPAM_CHANGE=NO
PEMANTAUAN_AWAL_CHANGE=NO
LIVE_ORDER_CHANGE=NO
```

The existing `symbol + episode_id` at-most-once anti-spam contract remains unchanged. This deployment changes only price presentation in the separate `🔎 DETEKSI AWAL` topic.
