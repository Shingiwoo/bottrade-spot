# Spot V4 — CoinGecko Demo Key Secret Environment V1

**Status:** PASS_DEMO_KEY_PRODUCTION  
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


## Production activation — PASS

Exact merged source:

```text
IMPLEMENTATION_PR                  = 270
MERGE_SHA                          = 9a4b7aeb13f66cead12b9236a649c7e8c106d777
UNIT_GIT_BLOB                      = 2121983b7193b568e3de6d0e92ad48588a78a429
INSTALLED_UNIT_BLOB                = 2121983b7193b568e3de6d0e92ad48588a78a429
RUNTIME_BLOB_PARITY                = PASS
ENVIRONMENT_FILE_OPTIONAL          = YES
SECRET_FILE_PRESENT                = NO
SERVICE_RESTART                    = NO
UNIFIED_BS_CYCLE_FORCED            = NO
```

The root deployment installed only the reviewed systemd unit and reloaded systemd.
The existing timer remained enabled and active. No service restart or manual Unified
BS cycle was performed.

The first naturally scheduled post-deploy cycle ran:

```text
START_UTC                           = 2026-09-24T03:40:08Z
EXIT_UTC                            = 2026-09-24T03:44:18Z
RESULT                              = success
EXEC_MAIN_STATUS                    = 0
MARKET_CONTEXT_OBSERVED_AT          = 2026-09-24T03:43:36.214416Z
CONTEXT_COMPLETE                    = 70/70
GLOBAL_ERRORS                       = 0
USDTD_PROVIDER                      = COINGECKO
USDTD_CREDENTIAL_MODE               = KEYLESS_COMPAT
COINGECKO_KEY_CONFIGURED            = false
USDTD_REFRESH_OWNER                 = UNIFIED_MARKET_CONTEXT
USDTD_GATE_APPLIED                  = 0
USDTD_MATURITY                      = PARTIAL 70/70
USDTD_READY_TF                      = 5M,15M,1H,4H
```

Forward shadow evidence after the same natural cycle:

```text
FORWARD_SIGNALS                     = 50
FORWARD_CAUSAL_ELIGIBLE             = 49
FORWARD_TERMINAL_ELIGIBLE           = 15
PROMOTION_MIN_TERMINAL              = 30
AUTOMATIC_PROMOTION                 = false
```

This deployment therefore proves that the optional secret-file path is
behavior-preserving while the file is absent. Installing the actual CoinGecko Demo
key is a separate operator action and remains pending.

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_COINGECKO_SECRET_ENV-9a4b7aeb/deploy.receipt.txt
```

Final production verdict:

```text
FINAL_STATUS = PASS_COINGECKO_SECRET_ENV_UNIT_PRODUCTION
```


## Demo key installation — PASS

The operator ran the exact staged installer from Git. The key was entered
interactively with terminal echo disabled and was never printed or committed.

```text
INSTALLER_GIT_BLOB                 = c160ed39e108c3bf25559b4b8f5a65130414a91e
INSTALLER_STAGED_BLOB              = c160ed39e108c3bf25559b4b8f5a65130414a91e
INSTALLER_BLOB_PARITY              = PASS
SECRET_VALUE_LOGGED                = NO
SECRET_FILE                        = /etc/bottrade-spot/spot-v4-unified-bs.env
SECRET_MODE_ENFORCED_BY_INSTALLER  = 0600
SECRET_OWNER_ENFORCED_BY_INSTALLER = root:root
INDEPENDENT_ROOT_STAT              = NOT_AVAILABLE_SENTINELX_SUDOERS
```

Installer acceptance reported:

```text
provider                           = COINGECKO
credential_mode                    = DEMO_KEY
coingecko_key_configured           = true
sample_age_sec                     = 0.0
FINAL_STATUS                       = PASS_COINGECKO_DEMO_KEY_INSTALLED
```

A subsequent naturally scheduled Unified BS cycle completed successfully:

```text
START_UTC                          = 2026-09-24T04:35:04Z
EXIT_UTC                           = 2026-09-24T04:36:00Z
RESULT                             = success
CONTEXT_COMPLETE                   = 70/70
GLOBAL_ERRORS                      = 0
USDTD_PROVIDER                     = COINGECKO
USDTD_CREDENTIAL_MODE              = DEMO_KEY
COINGECKO_KEY_CONFIGURED           = true
USDTD_REFRESH_OWNER                = UNIFIED_MARKET_CONTEXT
USDTD_DECISION_AUTHORITY           = NONE
USDTD_GATE_APPLIED                 = 0
```

Trading authority remained unchanged during post-key acceptance:

```text
MARKET_CONTEXT_EXECUTION_EFFECT    = NONE
MARKET_CONTEXT_READY_MUTATION      = false
MARKET_CONTEXT_STRATEGY_MUTATION   = false
MARKET_CONTEXT_PAPER_MUTATION      = false
MARKET_CONTEXT_TELEGRAM_MUTATION   = false
FINAL_QUALIFICATION_AUTHORITY      = RESEARCH_ONLY
FINAL_QUALIFICATION_READY_MUTATION = false
SIGNAL_DEV_ADMITTED_COUNT          = 0
BE_MUTATION                        = false
LIVE_ORDER_CHANGE                  = false
```

Forward USDT.D evidence at closeout:

```text
FORWARD_SIGNALS                    = 51
FORWARD_CAUSAL_ELIGIBLE            = 50
FORWARD_CAUSAL_UNAVAILABLE         = 1
FORWARD_TERMINAL_ELIGIBLE          = 21
PROMOTION_MIN_TERMINAL             = 30
AUTOMATIC_PROMOTION                = false
PROMOTION_STATUS                   = WAIT_SAMPLE
```

The credential change is therefore operationally complete, but USDT.D remains
non-authoritative. No promotion is allowed merely because the provider now uses
the Demo key.

Sanitized operational receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/sentinelx/deployments/
SPOT_V4_COINGECKO_DEMO_KEY-642f30fb/install.receipt.txt
SHA256 = 2e7268e6fd5869735d55013ec7e1b27aba4a555437c37e476f16f13765643ec7
```

Final credential verdict:

```text
FINAL_STATUS = PASS_COINGECKO_DEMO_KEY_PRODUCTION
```
