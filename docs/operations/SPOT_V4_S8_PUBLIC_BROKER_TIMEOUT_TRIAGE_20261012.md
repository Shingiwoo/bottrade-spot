# S8 Chat B — Pure Discovery Unix broker timeout, bounded concurrency remediation
Date: 2026-10-12. Scope: source-only S8 public-market broker; no runtime cutover, PAPER, BE or LIVE.

## Root-verified actual failure

User's root read-only BS state excerpt from isolated S8 1dfe cycle:

```text
PURE {'status': 'FAIL_CLOSED_NATIVE_DISCOVERY_REFRESH', 'scanner_returncode': 2}
NATIVE {'cycle_status': 'ERROR', 'exit_code': 1,
'log_path': '/var/lib/bottrade-spot-s8/bs/logs/discovery_20261012T065612Z.log'}
2026-10-12 08:56:26,185 ERROR coin_screener Screener gagal: timed out
.../screener_v33/spot_v4/s8_public_market_uds_client_v1.py line 74
TimeoutError: timed out
```

The Pure wrapper itself passed its 3/3 Git source blob parity. Its native scanner exited 1, yielding wrapper code 2; upstream Fresh Rotation is independently blocked by exact client blob mismatch, tracked in draft PR #1154. All later Unified stages skipped. No READY, Telegram, PAPER or BE/LIVE changes.

## Structural concurrency cause and remaining uncertainty

The broker in deployed immutable release `3b433d6758c152d1a01166e0ae2fd08971e51303` uses `socketserver.UnixStreamServer` and therefore processes one Unix connection at a time, while S8 scanner is configured for 8 discovery and 6 revalidation workers. The UDS client times out after 12 seconds; the approved public Binance upstream GET has connect/read timeouts (3, 8) seconds, plus variable response consumption. Thus a stalled HTTP request can serialize the queue long enough to cause secondary client timeouts.

**Do not overclaim:** the trace pinpoints an actual UDS client timeout. Because the deployed broker lacks per-request queue/upstream latency telemetry, it cannot prove whether the specific observed timeout was queue wait, slow Binance upstream, or another slow transport. This change removes a deterministic serial bottleneck and makes overload fail closed; upstream live resilience remains to be checked in a later BS-only test.

## Source-only proposed fix

`scripts/ops/spot_v4_s8_public_market_unix_broker_v1.py`:

- Replace `UnixStreamServer` with `ThreadingMixIn + UnixStreamServer`; preserve real Unix peer credential verification, dedicated socket ownership/mode and exact public-only allowlist.
- Strict `MAX_INFLIGHT_REQUESTS = 16`, `BoundedSemaphore` admission. Invalid limits (including bool) are rejected; saturation immediately closes the new socket before any HTTP dispatch. Never fallback to direct network in BS or PAPER.
- Each accepted production request uses a **new** `credentialless_session()`, with no inherited proxy/auth/cert/cookies and with TLS verification. No mutable `requests.Session` object is shared across concurrent requests. Fake session injection remains restricted to offline tests; real runtime constructor always uses `session=None`.
- Only pre-existing GET market-data paths allowed, hard response cap 16 MiB, upstream status and JSON validation retained. No signed endpoints, order routes or Telegram proxy.
- `daemon_threads = True` and bounded worker threads: there is no persistent new scheduler or candidate runtime promotion.

This is a broker source update, not a change to `/opt/.../releases/3b433` or `1dfe`. The existing broker service `spot-s8-public-market-bs.service` **still points to 3b433**, and currently is inactive/disabled. A reviewed exact-SHA immutable broker release and constrained service pointer change are required before any new natural cycle. Do not modify the installed root-owned release in place. The earlier BS pointer to 1dfe remains unaffected.

## Test evidence

VPS `control-plane`, SentinelX UID994 non-root, source reconstructed via exact Git commit into `/mnt/spot/ext/tmp`, immutable release Python venv pytest, no live Binance calls:

- Initial targeted test detected incorrect acceptance of boolean `max_inflight=True`; corrected with `type(max_inflight) is int`.
- Concurrency + older broker tests **19/19 PASS**.
- Broader market-only security and UDS client contract set **109/109 PASS**. Tests include real local kernel Unix sockets, four simultaneous fake upstream GET calls that cannot complete in a serial server, unique private sessions, over-capacity immediate denial with zero new upstream calls, peer credential restrictions, and strict GET-only public API routing.
- No candidate service, legacy timer, PAPER unit, Telegram notifier, BE or LIVE order touched. No production run after code change.

## Release integration and next gates

1. Review this PR and separate draft PR #1154 (mode-specific Fresh Rotation client provenance). Keep both changes in Git source until reviewed.
2. Create exact immutable release(s) and do frozen source/hash/regression verification. Do not rewrite existing release `3b433` or `1dfe`.
3. Under root operator authorization, update **only** the S8 public-only BS broker's pointer to the vetted broker release and the BS-only immutable code root as needed; check UID977/UID979, AF_UNIX and network sandbox before activation. Keep legacy timers and PAPER guard untouched.
4. Run exactly one isolated BS-only transient cycle using the reviewed source SHA and explicitly capture nested Pure/Fresh statuses and broker denial/timeout counters or bounded journal traces. The result remains fail closed if Binance upstream itself times out. Do not fabricate READY.
5. Do **not** attempt shared PAPER cutover until the independent L3/L4 reconciliation and notifier journal approval.

Official Binance public-only market-data references: https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market and https://github.com/binance/binance-spot-api-docs/blob/master/faqs/market_data_only.md .
