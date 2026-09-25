# H2.2 — Binance Spot 1m Historical Archive Downloader V1

Date: 2026-09-25

Status: **DEPLOYED_RUNTIME / STORAGE ACTIVE / BTC+ETH+BNB+SOL ARCHIVE COMPLETE**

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


## Production storage activation and batch 1 — 2026-09-25

The root storage initializer was executed. Effective least-privilege access was
verified at the actual H2.2 working subtree:

```text
/mnt/bottrade-data/market/binance/spot
```

SentinelX has traverse access through the project root and read/write ACL on the
Spot subtree and descendants. It does not require broad write access to sibling
historical trees.

Storage verification:

```text
2024 directory = present / writable
2025 directory = present / writable
2026 directory = present / writable
free disk before batch ~= 198.13 GiB
120 GiB disk guard = PASS
```

### Production batch 1

Bounded command semantics:

```text
symbol = BTCUSDT
start = 2024-01-01
max new/error files = 24
scheduler = none
```

A transient tool-level duplicate-session response occurred while the original
batch process was already running. The H2.2 flock correctly rejected the second
attempt with `SKIP_LOCKED`; no duplicate downloader was created.

The original production process completed:

```text
FINAL_STATUS = PASS_H2_2_PRODUCTION_BATCH1
run_id = 20260925T101304Z-1128455

planned archive files = 56
visited files = 24
work attempted = 24

DOWNLOADED = 24
SKIP_VALID = 0
ERROR = 0

bytes downloaded = 51,211,883
ZIP files = 24
CHECKSUM files = 24
PART files remaining = 0

coverage downloaded =
BTCUSDT 2024-01 through 2025-12

free disk after ~= 197.92 GiB
```

This batch intentionally stops after 24 files. BTCUSDT 2026 and the remaining
historical USDT universe have not yet been collected.

Production manifest:

```text
/mnt/bottrade-data/market/binance/spot/manifests/h2_2_archive_v1/latest_summary.json
```

Batch receipt:

```text
/mnt/bottrade-data/market/binance/spot/manifests/h2_2_archive_v1/batch1_btcusdt_2024_2025.receipt.txt
```

Summary SHA256:

```text
a42dd81c531a535acd23ce02c9061fd862e5dd9cfd9e9f1845e8a97574584adf
```

Trading-path safety remained unchanged:

```text
DECISION_AUTHORITY = NONE
READY_MUTATION = NO
PAPER_MUTATION = NO
TELEGRAM_MUTATION = NO
BE_MUTATION = NO
LIVE_ORDER_CHANGE = NO
SCHEDULER_ADDED = NO
```

The next H2.2 operation should be another bounded production batch. H2.3
normalization must not begin until sufficient raw coverage and integrity
evidence are available.


## BTCUSDT complete archive closeout — 2026-09-25

A second bounded production batch completed the currently available BTCUSDT
archive through the latest completed archive day:

```text
range = 2024-01-01 -> 2026-09-24
planned files = 56
visited files = 56
work attempted this batch = 32

DOWNLOADED this batch = 32
SKIP_VALID from batch 1 = 24
ERROR = 0

bytes downloaded this batch = 18,520,742
total ZIP files = 56
total CHECKSUM files = 56
residual .part files = 0
```

Coverage now consists of:

```text
2024 = 12 monthly archives
2025 = 12 monthly archives
2026 Jan-Aug = 8 monthly archives
2026 Sep 01-24 = 24 daily archives
```

The daily boundary was verified explicitly:

```text
first daily = BTCUSDT-1m-2026-09-01.zip
last daily  = BTCUSDT-1m-2026-09-24.zip
```

Raw archive timestamp semantics were also verified directly from the stored ZIP
content without normalization:

```text
2024 first timestamp = 1704067200000
digits = 13
=> milliseconds

2025 first timestamp = 1735689600000000
digits = 16
=> microseconds
```

This confirms the H2.2 raw-preservation design and leaves conversion to H2.3.

Batch receipt:

```text
/mnt/bottrade-data/market/binance/spot/manifests/h2_2_archive_v1/batch2_btcusdt_complete_2024_to_2026_09_24.receipt.txt
```

Latest summary SHA256:

```text
4f90fd35158b8e0e39ef034ce42843845ddcdf1f7433c7dc314c6899bdc7b69e
```

After BTCUSDT closeout:

```text
BTCUSDT archive coverage = COMPLETE through 2026-09-24
historical USDT universe remaining = 747 symbols
scheduler = none
trading-path mutations = none
```

H2.2 remains in progress for the broader archive universe. H2.3 normalization
has not started.


## ETHUSDT complete archive closeout — 2026-09-25

The next bounded H2.2 production batch completed ETHUSDT through the latest
completed archive day:

```text
range = 2024-01-01 -> 2026-09-24
planned files = 56
visited files = 56
work attempted = 56

DOWNLOADED = 56
SKIP_VALID = 0
ERROR = 0

bytes downloaded = 67,100,182
total ZIP files = 56
total CHECKSUM files = 56
residual .part files = 0
```

Coverage:

```text
2024 = 12 monthly archives
2025 = 12 monthly archives
2026 Jan-Aug = 8 monthly archives
2026 Sep 01-24 = 24 daily archives
```

Daily coverage boundary:

```text
first daily = ETHUSDT-1m-2026-09-01.zip
last daily  = ETHUSDT-1m-2026-09-24.zip
```

Raw timestamp semantics were verified directly from stored ETHUSDT archives:

```text
2024 first timestamp = 13 digits -> milliseconds
2025 first timestamp = 16 digits -> microseconds
```

Receipt:

```text
/mnt/bottrade-data/market/binance/spot/manifests/h2_2_archive_v1/batch3_ethusdt_complete_2024_to_2026_09_24.receipt.txt
```

Latest summary SHA256:

```text
02c6ea2010da404dcd8737abc7b4a0019a10262f5f596d618073cd67596ba8e5
```

Runtime health after completion:

```text
H2.2 downloader processes = 0
A2 incremental timer = active
F4 Web service = active
free disk ~= 197.67 GiB
```

Historical archive progress:

```text
BTCUSDT = COMPLETE through 2026-09-24
ETHUSDT = COMPLETE through 2026-09-24
remaining archive USDT symbols = 746
```

H2.3 normalization remains intentionally not started.


## BNBUSDT complete archive closeout — 2026-09-25

The next bounded H2.2 production batch completed BNBUSDT through the latest
completed archive day:

```text
range = 2024-01-01 -> 2026-09-24
planned files = 56
visited files = 56
work attempted = 56

DOWNLOADED = 56
SKIP_VALID = 0
ERROR = 0

bytes downloaded = 57,522,665
total ZIP files = 56
total CHECKSUM files = 56
residual .part files = 0
```

Coverage:

```text
2024 = 12 monthly archives
2025 = 12 monthly archives
2026 Jan-Aug = 8 monthly archives
2026 Sep 01-24 = 24 daily archives
```

Daily coverage boundary:

```text
first daily = BNBUSDT-1m-2026-09-01.zip
last daily  = BNBUSDT-1m-2026-09-24.zip
```

Raw timestamp semantics were verified directly from stored BNBUSDT archives:

```text
2024 first timestamp = 1704067200000
digits = 13
=> milliseconds

2025 first timestamp = 1735689600000000
digits = 16
=> microseconds
```

Receipt:

```text
/mnt/bottrade-data/market/binance/spot/manifests/h2_2_archive_v1/batch4_bnbusdt_complete_2024_to_2026_09_24.receipt.txt
```

Latest summary SHA256:

```text
066a482cbe8114b1cc90312a53a4ba25a900dd399f5c4cb00c03675946007a1d
```

Runtime health after completion:

```text
H2.2 downloader processes = 0
A2 incremental timer = active
F4 Web service = active
free disk ~= 197.44 GiB
```

Historical archive progress:

```text
BTCUSDT = COMPLETE through 2026-09-24
ETHUSDT = COMPLETE through 2026-09-24
BNBUSDT = COMPLETE through 2026-09-24
remaining archive USDT symbols = 745
```

H2.3 normalization remains intentionally not started.


## SOLUSDT complete archive closeout — 2026-09-25

```text
range = 2024-01-01 -> 2026-09-24
DOWNLOADED = 56
ERROR = 0
bytes downloaded = 60,724,206
ZIP = 56
CHECKSUM = 56
PART = 0
2026 Jan-Aug = 8 monthly
2026 Sep 01-24 = 24 daily
raw 2024 timestamp = milliseconds
raw 2025 timestamp = microseconds
summary SHA256 = f46921acf87c581a61140059244116f0ec51e420abbbe100d70d0c22c113a243
receipt = /mnt/bottrade-data/market/binance/spot/manifests/h2_2_archive_v1/batch5_solusdt_complete_2024_to_2026_09_24.receipt.txt
```

Progress:

```text
BTCUSDT = COMPLETE
ETHUSDT = COMPLETE
BNBUSDT = COMPLETE
SOLUSDT = COMPLETE
remaining historical archive symbols = 744
H2.3 = NOT STARTED
```


## Scope revision — Top-10 then 40

On 2026-09-25 the H2.2 rollout was intentionally narrowed for efficiency:

```text
Phase A = 10 anchor coins
Phase B = total 40 coins after Phase A analysis
748 archive symbols = all-time discovery reference, not immediate download target
```

The frozen Phase-A cohort is:

```text
BTCUSDT
ETHUSDT
SOLUSDT
XRPUSDT
BNBUSDT
DOGEUSDT
PEPEUSDT
ADAUSDT
TRXUSDT
AVAXUSDT
```

Selection is based on continuity from 2024-01-01 through 2026-09-24 and median
daily quote volume across the full window.

Automation and resource limits are documented in:

```text
docs/releases/SPOT_V4_H2_2_ARCHIVE_AUTOCOLLECTOR_V1.md
```
