# Shared Market Data Contract V1

Date: 2026-09-25

Status: **H1 ACTIVATED / H2.1 FUTURES CACHE ADOPTION PREPARED**

## Purpose

Provide one VPS-local historical market-data layer that can be read by Spot BS,
Futures/BF, Bottrade Execute/BE, Alpha-Coin research, and operational tooling
without making any trading component the owner of historical OHLC archives.

Canonical path:

```text
/mnt/bottrade-data
```

The shared data layer is infrastructure only. It has no READY, PAPER, Telegram,
BE-decision, sizing, or live-order authority.

## Access model

```text
producer/data-builder = write
bot consumers         = read-only
```

Filesystem owner:

```text
root:bottrade-data
```

Reader accounts frozen in H1:

```text
bottrade-dev
bottrade-execute
alpha-coin
sentinelx
```

Current Spot canonical services run as root and therefore already have
filesystem authority after the path exists. Non-root bot accounts are added to
the shared reader group. H1 does not force service restarts.

## Directory layout

```text
/mnt/bottrade-data/
├── market/binance/spot/raw/klines/1m/{2024,2025,2026}
├── market/binance/spot/normalized/parquet
├── market/binance/spot/derived/{5m,15m,1h,4h,1d,W1}
├── universe/spot-usdt
├── replay/{anchors,features,outcomes}
├── metadata/{checksums,manifests,provenance}
└── tmp
```

Raw 1m data is the canonical historical price source. Higher timeframes are
derived deterministically rather than downloaded as separate authorities.

## Storage guard

Current VPS filesystem audit before activation:

```text
filesystem size  = 415,381,426,176 bytes
used             = 200,398,290,944 bytes
available        = 214,966,358,016 bytes
usage            = 49%
```

H1 freezes:

```text
shared dataset budget = 60 GiB
minimum free space    = 120 GiB
fail closed           = true
```

A later downloader must refuse additional writes if either guard would be
violated.

## Historical source policy

Primary source:

```text
Binance Spot public historical market data
quote universe = USDT
raw interval   = 1m
historical start = 2024-01-01
```

At the H1 audit Binance exchange information reported 496 currently trading
Spot USDT symbols. This current universe is only an operational census; H3 must
reconstruct historical availability rather than assume all 496 existed in
2024.

USDT.D is not required for H1/H2 historical storage:

```text
usdt_d_required = false
missing         = explicit null / NOT_AVAILABLE
inference       = forbidden
```

## Manifest contract

Every downloaded source artifact must have a JSON manifest containing at least:

```text
manifest_id
schema_version
provider
product
symbol
interval
period_start
period_end
source_url
source_file
source_sha256
source_checksum_verified
downloaded_at
byte_size
row_count
first_open_time
last_open_time
causal_usage
provenance
```

Allowed causal-use labels:

```text
MARKET_DATA_ONLY
REPLAY_FEATURE_SOURCE
OUTCOME_LABEL_SOURCE
```

Market data by itself is not a historical decision. H4 must freeze a replay
anchor using only data available at or before replay time before H6 joins
future outcomes.

## Checksum policy

Official archive checksum is verified before an artifact can be marked valid.
A local SHA-256 is retained in the manifest. Corrupt, missing-checksum, or
partially downloaded files are not promoted into normalized/derived data.

## Activation boundary

The repository provides:

```text
ops/shared_market_data/shared_market_data_contract_v1.json
ops/shared_market_data/bootstrap_shared_market_data_v1.sh
ops/shared_market_data/verify_shared_market_data_v1.py
```

The connected SentinelX agent is user `sentinelx` and cannot write under
`/mnt`. Therefore H1 filesystem activation requires one explicit root command
from the operator. The bootstrap is idempotent and performs no service restart.

## Safety

```text
READY_MUTATION       = NO
PAPER_MUTATION       = NO
TELEGRAM_MUTATION    = NO
BE_MUTATION          = NO
LIVE_ORDER_CHANGE    = NO
SERVICE_RESTART      = NO
HISTORICAL_DOWNLOAD  = NO
```

H1 root activation passed on 2026-09-25. H2.1 adopts existing BF USDⓈ-M caches into the shared layer using same-filesystem hardlinks; legacy BF paths remain preserved.


## H1 activation receipt — 2026-09-25

Operator root activation completed successfully:

```text
FINAL_STATUS=PASS_H1_SHARED_MARKET_DATA_FOUNDATION
verifier status=PASS
usage_bytes=281
filesystem_free_bytes=214964768768
failures=[]
```

No service restart or trading mutation occurred.

## H2.1 existing Bottrade Futures cache adoption

Existing BF research cache is already Binance USDⓈ-M Futures market data, sourced
from `fapi.binance.com/fapi/v1`. It is not Spot data and must remain product-
separated.

Legacy roots:

```text
/mnt/future/research/bf_production_parity_replay_20260906_15_v1/cache
/mnt/future/research/bf_production_parity_replay_20260906_15_v1/cache_character_train_v1
```

Observed logical sizes:

```text
cache                    = 2,648,490,349 bytes
cache_character_train_v1 = 5,336,910,452 bytes
combined                 = 7,985,400,801 bytes
```

The shared adoption target is:

```text
/mnt/bottrade-data/market/binance/futures/usdm/imported/
  bf_production_parity_replay_20260906_15_v1/
    cache/
    cache_character_train_v1/
```

Adoption mode:

```text
HARDLINK_ZERO_COPY
```

Both source and shared roots are on the same filesystem device, so regular
files can share the same inode. The legacy BF directories are not renamed,
deleted, or rewritten. This preserves current BF consumers while exposing the
same bytes through the shared market-data layer.

Important constraints:

```text
legacy_path_preserved      = true
physical duplicate target  = ~0 bytes
file content mutation      = forbidden
hardlinked file chmod/chown = forbidden
shared directories only    = root:bottrade-data / 2750
```

The adoption manifest is:

```text
/mnt/bottrade-data/metadata/manifests/
  futures_usdm_existing_cache_adoption_v1.json
```

The manifest records every source root, shared root, logical bytes, file count,
and full inode parity result.

Current cache coverage observed before adoption:

```text
BF cache:
  klines symbols = 528
  1m ~= 2026-09-05 .. 2026-09-15
  5m ~= 2026-09-03 .. 2026-09-15
  1h ~= 2026-08-29 .. 2026-09-15
  4h ~= 2026-08-12 .. 2026-09-15
  1d ~= 2026-05-18 .. 2026-09-15

BF character-training cache:
  klines symbols = 533
  1m ~= 2026-07-31 .. 2026-09-12
  5m ~= 2026-07-29 .. 2026-09-12
  1h ~= 2026-07-24 .. 2026-09-12
  4h ~= 2026-07-07 .. 2026-09-12
  1d ~= 2026-04-12 .. 2026-09-12
```

Mark-price, funding, and cached exchange-info artifacts remain clearly
identified as Futures data and are never exposed as Spot OHLC.


## H2.3 normalization addendum — 2026-09-25

H2.3 adds W1 to the deterministic Spot derived interval set. W1 is anchored
Monday 00:00 UTC.

Canonical normalized Spot timestamps are epoch milliseconds UTC. 2024 archive
timestamps are retained as milliseconds; 2025+ archive microseconds are
integer-divided by 1000. Raw archives remain immutable.

H2.3 product-local manifests live below
market/binance/spot/manifests/h2_3_normalize_derive_v1, consistent with the
H2.2 operational manifest convention.
