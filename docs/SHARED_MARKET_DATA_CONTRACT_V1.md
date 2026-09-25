# Shared Market Data Contract V1

Date: 2026-09-25

Status: **H1 IMPLEMENTED / ROOT ACTIVATION REQUIRED**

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
├── market/binance/spot/derived/{5m,15m,1h,4h,1d}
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

H2 begins only after the root bootstrap and verifier both pass.
