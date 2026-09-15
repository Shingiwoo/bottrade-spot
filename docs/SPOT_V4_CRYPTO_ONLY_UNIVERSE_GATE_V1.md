# SPOT V4 — CRYPTO ONLY UNIVERSE GATE V1

Date: 2026-09-15
Scope: BS / Binance Spot universe hygiene only.

## Objective

Bot Screener (BS) must analyze crypto-native assets only. Non-crypto products must be rejected before indicator and strategy evaluation. Bot Executor (BE) is unchanged.

## Excluded asset classes

- stablecoins already covered by `STABLECOINS`;
- commodity/non-crypto-backed assets already covered by `NON_CRYPTO_BACKED_ASSETS` (`PAXG`, `XAUT`);
- benchmark proxies already covered by `BENCHMARK_PROXY_ASSETS` (`WBTC`);
- Binance bStocks / tokenized-equity assets covered by `TOKENIZED_EQUITY_ASSETS`.

Initial bStocks deny-set deployed on the VPS: `MUB`, `CRCLB`, `NVDAB`, `SNDKB`, `TSLAB`, `SPCXB`, `AMDB`, `EWYB`, `INTCB`, plus `AAPLB` as the official Binance tokenized-assets contract example.

The gate does **not** classify assets using a final-letter/suffix `B` heuristic. Example: crypto-native `ARB` remains eligible.

## Binance source contract

Binance Stocks Trading documents `GET /sapi/v1/equity/market/tokenized-assets`, returning tokenized `assetCode` values and their underlying equity symbols. This endpoint requires `X-MBX-APIKEY` but no signature. Spot `/api/v3/exchangeInfo` remains the existing BS tradability source. The runtime hotfix uses an explicit deny-set so BS does not acquire an API-key dependency merely to discover its public crypto universe.

Reference: Binance Developer Docs, Stocks Trading REST API / Market Data / Tokenized Assets.

## Runtime insertion point

Existing `BinancePublicClient.get_all_tickers()` already obtains `baseAsset` from Spot `exchangeInfo` and rejects `EXCLUDED_BASE_ASSETS` before market indicators are evaluated. V1 extends that existing exclusion set; it does not modify Strategy Matrix, Entry Timing, Rise Profile, exit policy, Telegram contract, BE, or LIVE order execution.

## VPS deployment

Runtime path: `/home/coin_screener_v4_0_0_rc1_1/app`.

Changed:

- `screener_v33/config.py`: add `TOKENIZED_EQUITY_ASSETS` to `EXCLUDED_BASE_ASSETS`;
- `tests/test_patch_333.py`: regression assertions for commodity-backed and tokenized-equity assets, plus `ARB` false-positive control;
- `tests/test_spot_crypto_only_universe_gate_v1.py`: focused universe-gate regression test;
- `README.md` and `CHANGELOG.md`: document crypto-only BS policy.

No service restart was required because this change affects the next Python process/import cycle used by the scanner. No BE or LIVE mutation was performed.

## Verification

The VPS project venv does not currently contain `pytest`, so verification was performed with direct Python assertions plus `py_compile`.

Result:

```text
CRYPTO_ONLY_GATE=PASS
BLOCKED_NON_CRYPTO=PAXG,XAUT,MUB,CRCLB,NVDAB,SNDKB,TSLAB,SPCXB,AMDB,EWYB,INTCB,AAPLB
ALLOWED_CRYPTO=BTC,ETH,ARB,SOL,XRP
```

The direct integration assertion exercised `BinancePublicClient.get_all_tickers()` with mixed crypto/non-crypto exchange-info fixtures and confirmed that only the crypto control symbols survived.

## Maintenance

When Binance adds/removes tokenized assets, refresh `TOKENIZED_EQUITY_ASSETS` from the official Stocks Trading tokenized-assets contract. Do not replace this with `endswith("B")` or another symbol-name heuristic.
