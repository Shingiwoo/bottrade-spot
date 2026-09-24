# Spot V4 — CoinGecko Demo Key Secret Environment V1

**Status:** IMPLEMENTATION CANDIDATE  
**Date:** 2026-09-24  
**Scope:** provider credential plumbing only

## Problem

Unified Market Context already reads `COINGECKO_DEMO_API_KEY`, but the production
systemd unit did not have a durable secret-file input. Production therefore
continued in explicitly labelled `KEYLESS_COMPAT` mode while CoinPaprika
returned HTTP 403.

## Change

The Unified BS oneshot unit loads one optional root-owned environment file:

```text
EnvironmentFile=-/etc/bottrade-spot/spot-v4-unified-bs.env
```

The leading `-` is intentional. Before a Demo key is installed, a missing file
does not change current behavior; CoinGecko remains `KEYLESS_COMPAT`.

The repository also provides:

```text
ops/install_spot_v4_coingecko_demo_key_v1.sh
```

It must be run with `sudo`. It reads the key with terminal echo disabled,
writes only:

```text
COINGECKO_DEMO_API_KEY=<secret>
```

to a root-owned mode-0600 file, reloads systemd, runs one Unified BS cycle, and
verifies that Market Context reports:

```text
credential_mode = DEMO_KEY
coingecko_key_configured = true
```

The key value is never printed and must never be committed.

## Authority and trading safety

```text
MARKET_CONTEXT_PROVIDER_SEMANTICS = UNCHANGED
USDTD_DECISION_AUTHORITY          = NONE
USDTD_GATE_APPLIED                = NO
ENTRY_CHANGE                      = NO
QUALIFICATION_CHANGE              = NO
READY_CHANGE                      = NO
TARGET_CHANGE                     = NO
PAPER_SIGNAL_CHANGE               = NO
BE_CHANGE                         = NO
LIVE_ORDER_CHANGE                 = NO
```

The current USDT.D forward evidence gate remains unchanged:

```text
minimum forward terminal = 30
automatic promotion      = false
```

1D maturity continues to require natural post-restore continuity and is not
accelerated by this credential change.
