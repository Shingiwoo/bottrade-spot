# H2.2 — Binance Spot 1m Historical Archive Downloader V1

Date: 2026-09-25

Status: **DEPLOYED_RUNTIME / LIVE PILOT PASS / STORAGE ACTIVATION PENDING ROOT**

## Purpose

Build the raw historical foundation required before H2.3 normalization,
historical universe reconstruction, causal replay, lookahead audit, historical
A2, temporal validation, and calibrated Expected Move.

Roadmap contract:

```text
source = Binance Spot
quote universe = USDT pairs
interval = 1m
range = 2024-01-01 -> latest available completed archive day

root =
/mnt/bottrade-data/market/binance/spot/raw/klines/1m/
  2024/
  2025/
  2026/
```

H2.2 stores raw official archive ZIPs. It does not normalize candles.

## Official source semantics

Source:

```text
https://data.binance.vision/
public S3 bucket = data.binance.vision
```

Binance Public Data provides daily and monthly archives plus one
`.CHECKSUM` file per ZIP for SHA-256 integrity validation.

Important timestamp boundary documented by Binance:

```text
Spot archive timestamps through 2024-12-31 = milliseconds
Spot archive timestamps from 2025-01-01   = microseconds
```

H2.2 intentionally preserves raw archive bytes. Timestamp normalization belongs
to H2.3.

## Historical symbol discovery

H2.2 does not use current `/api/v3/exchangeInfo` as the historical universe.

Instead it enumerates public S3 prefixes:

```text
data/spot/monthly/klines/<SYMBOL>/
data/spot/daily/klines/<SYMBOL>/
```

and selects archive symbols ending in `USDT`.

Reason:

```text
current exchangeInfo
!=
historical exchange universe
```

A symbol absent today but present in 2024/2025 must remain discoverable.

Live archive discovery acceptance on 2026-09-25:

```text
archive-driven USDT symbols = 748
BTCUSDT present = yes
source policy = ARCHIVE_DRIVEN_NOT_CURRENT_EXCHANGEINFO
```

This is archive availability evidence only. H3 will reconstruct whether each
symbol actually existed and had data at each historical timestamp.

## File selection policy

For each symbol:

```text
full requested calendar month
-> monthly archive

partial boundary month or month lacking monthly archive
-> daily archive fallback
```

Daily files covered by a selected monthly archive are not duplicated.

Default end date is yesterday UTC because daily public archives are published
after the trading day has completed.

## Local layout

```text
/mnt/bottrade-data/
└── market/binance/spot/
    ├── raw/klines/1m/
    │   ├── 2024/<SYMBOL>/monthly|daily/*.zip
    │   ├── 2025/<SYMBOL>/monthly|daily/*.zip
    │   └── 2026/<SYMBOL>/monthly|daily/*.zip
    └── manifests/h2_2_archive_v1/
        ├── downloader.lock
        ├── events.jsonl
        ├── latest_summary.json
        └── plan-<run_id>.json
```

Official `.CHECKSUM` files are stored beside ZIPs.

## Integrity / resume behavior

For every selected archive:

1. fetch current official `.CHECKSUM`;
2. parse expected SHA-256 and verify referenced filename;
3. if local final ZIP already matches, emit `SKIP_VALID`;
4. if local ZIP hash differs, quarantine it as `.invalid.<hash-prefix>`;
5. resume a `.part` download with HTTP Range where supported;
6. verify final SHA-256 against official checksum;
7. verify ZIP CRC;
8. atomically rename `.part` to final ZIP;
9. append an immutable-ish event record to `events.jsonl`.

This also detects an official archive replacement because the remote checksum is
refetched on every run.

## Operational safety

Defaults:

```text
single process flock = yes
requests = sequential
bounded retries = 4
request timeout = 20 sec
minimum free disk = 120 GiB
raw ZIP mutation = no after valid final write
normalization = deferred to H2.3
scheduler = none
```

The downloader has no trading authority:

```text
DECISION_AUTHORITY = NONE
READY_MUTATION = NO
PAPER_MUTATION = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
```

## CLI

Archive discovery only:

```bash
python3 scripts/spot_v4_h2_2_binance_spot_1m_archive_v1.py \
  --root /mnt/bottrade-data \
  --discover-only
```

Plan only:

```bash
python3 scripts/spot_v4_h2_2_binance_spot_1m_archive_v1.py \
  --root /mnt/bottrade-data \
  --start 2024-01-01 \
  --plan-only
```

Bounded download batch:

```bash
python3 scripts/spot_v4_h2_2_binance_spot_1m_archive_v1.py \
  --root /mnt/bottrade-data \
  --start 2024-01-01 \
  --max-files 100 \
  --source-git-sha <EXACT_SHA>
```

The `--max-files` control exists specifically so historical collection can be
performed in bounded operational sessions.

## Verification

Dependency-free deterministic assertions:

```text
6 / 6 PASS
```

Covered:

- official checksum shape;
- checksum filename mismatch fail-closed;
- full-month monthly preference;
- partial-month daily fallback;
- pre-listing absence does not fabricate files;
- year/symbol/cadence storage layout;
- valid/invalid ZIP verification.

### Live BTCUSDT archive pilot

Scratch path:

```text
/mnt/spot/ext/tmp/h22-live-pilot-20260925
```

Pilot:

```text
symbol = BTCUSDT
period = 2024-01
cadence = monthly
planned files = 1
downloaded = 1
bytes = 2,169,570
checksum = PASS
ZIP CRC = PASS
errors = 0
status = PASS
```

Immediate rerun:

```text
DOWNLOADED = 0
SKIP_VALID = 1
ERROR = 0
IDEMPOTENT_SKIP_VALID = PASS
```

## Storage activation boundary

The target root already exists:

```text
/mnt/bottrade-data
owner = root
group = bottrade-data
```

The SentinelX account currently cannot traverse/read the root, so production
historical storage initialization requires one root operator action.

The installer grants SentinelX traverse-only access to the project root and
read/write access only to:

```text
/mnt/bottrade-data/market/binance
```

It does not grant broad access to unrelated data trees.

No historical bulk download is started by the installer.

## Not included in H2.2

- candle timestamp normalization;
- 5m/15m/1h/4h/1d/W1 derivation;
- historical ranking/universe reconstruction;
- historical causal replay;
- MFE/MAE labels;
- temporal calibration.

Those remain H2.3+.


## Bounded-batch progression acceptance

A second live BTCUSDT pilot verified that bounded sessions advance rather than
loop over already valid files:

```text
requested range = 2024-01-01 -> 2024-02-29
planned files = 2
max new/error files = 1

Jan 2024 = SKIP_VALID
Feb 2024 = DOWNLOADED

visited files = 2
work attempted files = 1
errors = 0
BOUNDED_BATCH_ADVANCE = PASS
```

`SKIP_VALID` does not consume the batch work slot. This allows repeated
`--max-files N` runs to progress naturally through the historical archive.


## Exact-SHA runtime deployment closeout — 2026-09-25

Merged/deployed Git SHA:

```text
23b4ced2e5ed772c402f1050f6aa42dc4bb62ee2
```

Runtime files:

```text
/home/coin_screener_v4_0_0_rc1_1/app/scripts/spot_v4_h2_2_binance_spot_1m_archive_v1.py
/home/coin_screener_v4_0_0_rc1_1/app/ops/install/spot-v4-h2-2-binance-archive-storage-v1-install.sh
```

Runtime SHA256:

```text
downloader =
ae142d91b0d6943606c91dbea8ea44f9e49baa257fbc268e69ecd3fa727ba364

storage installer =
3af7d820355bfb668cc5c6fcee77632373404bce875553262593a70747528875
```

Runtime acceptance:

```text
RUNTIME_HASH_PARITY = PASS
RUNTIME_DISCOVERY_SMOKE = PASS
ARCHIVE_USDT_SYMBOL_COUNT = 748
PRODUCTION_STORAGE_ACTIVE = NO
ROOT_STORAGE_INITIALIZATION_REQUIRED = YES
BULK_DOWNLOAD_STARTED = NO
SCHEDULER_ADDED = NO
```

Deployment receipt:

```text
/home/coin_screener_v4_0_0_rc1_1/research/h2_2_binance_spot_1m_archive_v1/deployment_receipt.txt
```

The production downloader is installed and ready, but the target historical
storage remains intentionally inactive until the bounded root ACL initializer is
run. No bulk historical transfer has started.
