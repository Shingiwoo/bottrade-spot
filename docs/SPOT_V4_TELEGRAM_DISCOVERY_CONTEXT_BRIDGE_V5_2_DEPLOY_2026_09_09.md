# Spot V4 Telegram Discovery Context Bridge V5.2 — Deployment Evidence

Date: 2026-09-09

- PR: #9
- Merged/deployed SHA: `a94896df564409b32792ba75f6b7253fcde5b55b`
- Runtime: `/home/coin_screener_v4_0_0_rc1_1`
- Scope: Telegram presentation/observability only
- Presentation version: `SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5_2`
- Discovery bridge: `SPOT_V4_TELEGRAM_DISCOVERY_CONTEXT_BRIDGE_V1`
- Runtime helper blob: `0047c6bd3347b7a48c575ab78ff1b2a1e2d78290`
- Exact Git blob parity: PASS

## ZEC 20:33 WIB regression

The original Telegram snapshot used detection price `1157.66`, current price `1263.2`, and update time `2026-09-09 20:33 WIB`.

V5.2 selected only discovery evidence whose `snapshot_as_of <= 20:33 WIB` and rendered:

- Move `+9.12%`
- CHoCH 15M at `2026-09-09 11:14 WIB`
- BOS 15M at `2026-09-09 18:29 WIB`
- Structure `CHOCH→BOS 15M TERKONFIRMASI`
- Room `+0.00%`
- Support `VALID`
- Wait reason: execution readiness `2/4`, below minimum
- Signal entry remains `BELUM`

A later discovery state around 20:45 WIB was not backfilled into the 20:33 WIB Telegram snapshot. `NO_FUTURE_ARMED_BACKFILL=PASS`.

## Safety invariants

- Strategy change: NO
- READY policy change: NO
- Qualification threshold change: NO
- Cohort reset: NO
- Paper execution change: NO
- Live-order change: NO
- Service restart: NO
- APP manifest regenerated: NO

## Runtime evidence

Receipt:
`/mnt/spot/ext/tmp/spot_v4_telegram_discovery_context_bridge_v5_2_a94896d.deploy.receipt.txt`

Backup:
`/mnt/spot/backup/telegram_v5_2_20260909`
