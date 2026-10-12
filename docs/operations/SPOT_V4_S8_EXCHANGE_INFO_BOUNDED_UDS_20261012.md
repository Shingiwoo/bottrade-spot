# S8 BS — Binance exchangeInfo response-size fail-closed remedy (2026-10-12)

**Scope:** S8 isolated Unix market-data client only. This is source-only, not a PAPER/Telegram/BE/LIVE change and not a runtime activation.

## Observed evidence and exact cause

- S8 BS transient cycle at immutable release `d23038e1d2cccbdf4d9c22b31df67560f1ce5e73` reported wrapper `cycle_exit=0` but Pure `FAIL_CLOSED_NATIVE_DISCOVERY_REFRESH`, Fresh `FAIL_CLOSED_REFRESH`, and downstream skipped. Candidate drop-ins were independently confirmed **rolled back**; current BS pointer is `1dfe`, public BS broker `3b433`, PAPER `51f13`, and three legacy timers remain active/enabled.
- Root-owned Fresh scanner traceback shows its first `client.get_all_tickers('USDT')` calls `get_spot_exchange_info()` → `GET /api/v3/exchangeInfo` without parameters → S8 public UDS → `MarketOnlyRejected('broker rejected or malformed public data')`. Pure native scanner log reports the same generic UDS broker rejection. Fresh **scanner and client Git blob parity are both true**, so this is **not** the old Git pin mismatch.
- Official Binance Spot documentation explicitly supports public `GET /api/v3/exchangeInfo` at `https://data-api.binance.vision`, and its `showPermissionSets` BOOLEAN controls only population of `permissionSets` (default true). No API keys are required. References:
  - https://github.com/binance/binance-spot-api-docs/blob/master/faqs/market_data_only.md
  - https://github.com/binance/binance-spot-api-docs/blob/master/rest-api.md#exchange-information
- Isolated VPS `control-plane` UID994 **unauthenticated** TLS-verified GET probes, with `requests.Session.trust_env=False`, no redirect, connect/read timeouts `(3,8)`, and no broker/PAPER startup, returned:

| Binance public GET | HTTP | Response bytes | Compared with 16 MiB broker limit |
|---|---:|---:|---|
| `/api/v3/exchangeInfo` (no params) | 200 | **17,744,052** | **OVER by 966,836 bytes** |
| `/api/v3/exchangeInfo?showPermissionSets=false` | 200 | **6,750,332** | Under |
| `/api/v3/exchangeInfo?permissions=SPOT&showPermissionSets=false` | 200 | 6,677,322 | Under, but changes universe filter: not used |
| `/api/v3/exchangeInfo?symbolStatus=TRADING&showPermissionSets=false` | 200 | 2,495,840 | Under, but changes universe filter: not used |
| `/api/v3/ticker/24hr?symbol=BTCUSDT` | 200 | 555 | Under |
| `/api/v3/ticker/24hr` all symbols | 200 | **1,909,237** | Under |

- VPS bounded streamed parse of the `showPermissionSets=false` exchangeInfo payload verified all **3,724** returned symbol entries still have `symbol, status, baseAsset, quoteAsset, isSpotTradingAllowed, orderTypes, filters`. That is all required by the current canonical Spot exchange-info mapping and market eligibility guard; the code does **not** read `permissionSets`. The remaining response was HTTP 200 JSON with no API key. GET ticker/24hr all-symbol list had 3,727 rows.
- S8 broker’s `MAX_RESPONSE_BYTES=16*1024*1024` rejects any upstream JSON body past 16 MiB with `MarketOnlyRejected('upstream response too large')`. Its generic fail-closed error is serialized as `{'ok':False,'reason':'MARKET_ONLY_DENIED'}`, and the UDS client then surfaces `broker rejected or malformed public data`. Given the verified size and call path, response-size overflow **explains the observed first-failing request**. Per-request wire category was not journaled during the earlier cycle, so this is a source+live-metric-supported diagnosis, not a claim to have viewed the vanished UDS frame.

## Minimal, source-only remediation

Change only `screener_v33/spot_v4/s8_public_market_uds_client_v1.py`: after validating the public GET path and its parameters against the existing exact allowlist, set `showPermissionSets=false` **by default only** when path equals `/api/v3/exchangeInfo`; preserve an explicit caller-provided value. This is performed before any UDS send, never rewrites arbitrary endpoints or authentication fields.

- Keep `MAX_RESPONSE_BYTES=16 MiB`, `MAX_PACKET_BYTES=8192`, Unix socket peer UID verification, no direct S8 Internet, credentialless broker, TLS, timeout and allowlist unchanged.
- Keep **all symbols** — do not add `permissions`, `symbolStatus`, or per-symbol filtering. No changes to canonical tradability, strategies, signal authority or trade execution.
- **Do not modify `screener_v33/client.py` or its exact Git blob** `acb3eddacfddd979abfa72b2be1c02caa05044d0`; Fresh Rotation’s S8 pin and the original Chat C #1153 handoff blocker resolution therefore remain intact.
- Keep legacy client behavior without S8 trusted-code opt-in unchanged.

## Verification / gates

Source branch uses updated UDS client tests asserting (a) default request adds `showPermissionSets=false` for exchangeInfo, (b) specified symbol retains its value, (c) explicit `showPermissionSets=true` remains caller choice and must still fail closed if the 16 MiB response cap is exceeded, (d) ticker and non-exchangeInfo routes are not changed, and (e) pre-existing `BinancePublicClient.get_spot_exchange_info()` still sees canonical eligibility fields with no direct HTTP session. Security tests for unsupported order endpoints, UID mismatch, oversized frames, and malformed responses remain required.

VPS exact branch Git archive source test result: **173 passed**, including original broker concurrency, egress, Fresh Rotation and native discovery tests. `client.py` source blob remains `acb3eddacfddd979abfa72b2be1c02caa05044d0`.

**Not yet proven:** an actual candidate broker plus BS cycle using these new immutable bytes. Do not patch installed d230/1dfe/3b433 source trees, run old one-shot root operators or promote S8 PAPER. A separately reviewed exact merged Git release, root-only source staging, BS/broker pointer approval and one bounded BS-only natural cycle are needed. If upstream failures persist, add safe categorical evidence rather than increasing limits or allowing signed endpoints.

## Chat C L3/L4 boundary

Draft [PR #1153](https://github.com/Shingiwoo/bottrade-spot/pull/1153) was based on prior Git main `95c978...` and reported a **historical** client pin mismatch. S8-only pin was already repaired through PR #1156; d230 root Fresh parity 2/2 PASS. L3/L4’s four real `PRE_GAINER` watch receipts and 720+10 source tests remain valuable but do **not** grant READY, deploy, or shared PAPER cutover permission. Independently rebase/retest L3/L4 with current main after BS broker source settles. Do not merge the draft as a substitute for runtime discovery remediation.
