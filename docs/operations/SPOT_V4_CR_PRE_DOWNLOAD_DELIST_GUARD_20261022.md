# Capital Rotation — pre-download filter delisting Binance Spot (2026-10-22)

Change ID: SPOT_V4_CR_PRE_DOWNLOAD_SPOT_DELIST_GUARD_20261022.

## Pre-download sequence

On a NON-dry-run call of the existing Capital Rotation history backfill source:

1. Fetch current Spot exchangeInfo once. Check exact USDT symbol remains TRADING.
2. Fetch Binance machine-readable spot delist schedule once, using the separate market-data-only X-MBX-APIKEY from BINANCE_DELIST_READ_ONLY_API_KEY (never logged, never a BE order API key).
3. Exclude exact scheduled pairs, delisted/not listed pairs and paused/non-TRADING spot pairs before any history download or market-state writes.
4. If the schedule key is missing, a source is unavailable, or the JSON schema is invalid, fail CLOSED with HOLD. No universe, candle, manifest, or signal state is modified.
5. Existing --dry-run stays completely read-only and network-free, but does not certify live delist status.
6. Historical compressed market data and manifests remain intact. No deletion, no pruning, no order API and no BE/PAPER/READY change.

Official references: https://www.binance.com/en/support/announcement/list/0000000000000000000000000000000161 ; https://developers.binance.com/docs/wallet/others/delist-schedule ; Spot GET /api/v3/exchangeInfo.

The exact pair rule matters: removing BONK/FDUSD does NOT remove BONKUSDT. EPIC and QUICK are scheduled for delisting 2026-10-28, so a present TRADING flag alone is insufficient.

## Tests and rollout limit

23 tests PASS: scheduled but TRADING pairs are skipped; other quotes not accidentally blocked; nontrading/unlisted pairs skipped; missing key, malformed sources and network failures fail closed; CLI --dry-run remains no-write.

The protected trusted operator in /opt was previously refused by tool safety checks and is NOT replaced, rerouted or executed by this source change. NO timer or historical writer is activated by this PR. The automatic updating stage requires a separately authorized canonical writer and a dedicated read-only market-data key. If the key is unavailable, HOLD with no downloads.

Rollback: Git revert the source patch. No production source or market files are changed by this source-only release.
