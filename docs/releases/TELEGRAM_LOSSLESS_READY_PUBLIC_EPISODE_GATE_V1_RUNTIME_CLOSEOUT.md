# Telegram Lossless READY Public-Episode Gate V1 Runtime Closeout

Date: 2026-09-22

## Scope

This closeout records the production deployment of the delivery-only fix for
duplicate Spot Signal Entry publication across the RC1.1 lossless READY queue
and the existing Public Episode V3 lifecycle owner.

The incident that motivated the fix was one RENDERUSDT trading generation
published twice:

```text
generation_id       = SG-004afda67834d9abbd9a
canonical owner     = BS#400477
canonical signal    = MSP-959988e2c296b39d23e9fc43
legacy public id    = V4R1-0f8478b136c3c8f4af
kept message_id     = 17805
duplicate message   = 17820
entry               = 1.846
invalid / SL        = 1.8080872654
```

The historical duplicate message was removed with an exact-allowlist one-shot
operator action. Trading state was not mutated.

## Source and deployment provenance

```text
Repository                    = Shingiwoo/bottrade-spot
Implementation PR             = #191
Fix merge SHA                 = 6024dbba11c0dd318dd9a60f6df44b3fbf421e20
Exact deploy SHA              = 962869aa689ead51ae088e58345eb272f0d9f8c8
Fix target blob               = 39e3e48de708aa957335fce017e38fdbd6d52179
Deploy target blob            = 39e3e48de708aa957335fce017e38fdbd6d52179
Fix -> deploy target parity   = PASS
Runtime source SHA256         = cc01be04bceb60d2b769be23e0031fbef049b4d83eaf38d088d0cbf9df9cc30b
Runtime hash parity           = PASS
Service restart               = NO
```

Deployment receipt:

```text
/mnt/spot/ext/tmp/spot_v4_telegram_lossless_gate_962869aa68.deploy.receipt.json
```

Historical cleanup receipt:

```text
/mnt/spot/ext/tmp/spot_v4_render_duplicate_cleanup_once.receipt.json
```

## Delivery contract

The lossless READY queue now applies the same read-only public-episode
arbitration already used by the direct presentation path:

```text
V4_SHADOW_READY
→ lossless queue
→ active_public_owner_for_stage_event()
   ├─ no owner       → normal canonical READY delivery may continue
   └─ owner present  → DEDUPLICATED
                       public_episode_suppressed += 1
                       queue item consumed
                       Telegram network send = 0
```

This restores one contract across both publication paths:

```text
PUBLIC_EPISODE_FIRST_PUBLICATION_WINS
ONE_PUBLIC_EPISODE_ONE_READY_MESSAGE
```

## Validation

Pre-deploy deterministic collision regression:

```text
attempted                  = 1
sent                       = 0
deduplicated               = 1
public_episode_suppressed  = 1
queued_after               = 0
Telegram network send      = 0
verdict                    = PASS
```

Exact current-main regression before deployment:

```text
Targeted Telegram queue/presentation = 12/12 PASS
Full repository                      = 1664/1664 PASS
Full-repository failures             = 0
Warnings                             = 1965 deprecation warnings
```

Post-deploy natural runtime evidence:

```text
natural cycle 1 observed_at = 2026-09-22T02:53:48.663044Z
natural cycle 2 observed_at = 2026-09-22T02:54:50.771513Z
error_count                 = 0
duplicate_ready             = 0
tp_update_new_message       = 0
one_public_message_per_episode = true
ownership                   = FIRST_PUBLICATION_WINS
timer                       = ACTIVE / every minute
```

No post-deploy natural collision occurred during closeout, so the natural
runtime evidence proves health and contract loading, not a second live
suppression event. The specific duplicate-suppression behavior is established
by the deterministic regression above.

## Trading boundary

```text
STRATEGY_CHANGE       = NO
QUALIFICATION_CHANGE  = NO
READY_CHANGE          = NO
ENTRY_CHANGE          = NO
INVALIDATION_CHANGE   = NO
TARGET_CHANGE         = NO
PAPER_SETTLEMENT      = NO CHANGE
BE_CHANGE             = NO
LIVE_ORDER_CHANGE     = NO
```

The fix affects Telegram delivery arbitration only. BS trading-plan authority
and the BS -> BE execution boundary are unchanged.
