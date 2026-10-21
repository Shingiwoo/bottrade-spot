# ETF Farside read-only resiliency R2 — 21 Oct 2026

## Incident & causality
- Production ETF one-shot at 21 Oct 19:40 WIB failed while Farside returned Cloudflare HTTP 521 from the same VPS, from both `/btc/` and `/bitcoin-etf-flow-all-data/`. Subsequent read about half an hour later returned HTTP 200, parser succeeded. No evidence that BOTTRADE's read-only requests caused Farside's external origin outage.
- Earlier on 21 Oct the 07:40 service had also failed transiently, with the old logger recording only `SourceUnavailable`. The exact original parser cause was not retained.
- No whole Macro Web outage: endpoints HTTP200; stored immutable ETF evidence remained readable even while producer service reported failed.

## Change / contract
- Keep public Farside `https://farside.co.uk/bitcoin-etf-flow-all-data/` as **only approved evidence source**. Do NOT silently fail over to `/btc/`: it has a different, unsupported table schema and cannot populate 15 trading-day issuer-validated historical flows without a new parser and tests.
- On temporary network and partial-table failures: a **maximum of 2 fetches per scheduled run**, separated by 3 seconds. No infinite/repeated hammering, paid APIs, browser scraping or X login.
- Validated ETF evidence and `latest.json` remain immutable/unchanged on network failure. Ingest remains exit code 1 (systemd failure is a real source failure, not concealed). Next scheduled run tries again.
- Separate atomic `last_poll.json` operational receipt stores only `SUCCESS / SOURCE_UNAVAILABLE`, timestamp, bounded error code (including `HTTP_521`), attempt count and authority NONE. No URLs/response bodies/tokens. This is explicitly NOT a macro official actual and is not eligible to alter M1/M2/M3/M7 or trading.
- Reader adds `institutional_flow.source_check` (HEALTHY, DEGRADED, UNKNOWN), including protected stale marker. `institutional_flow.status` still means **verified stored data exists**, not that the last ingest succeeded. Frontend displays a separate source-check explanation while preserving timestamp, flow and multi-day figures.
- A fourth gentle scheduled fetch at **21:40 WIB** provides another chance after a temporary evening origin outage; existing 07:40/12:40/19:40 remain. Max 4 scheduled jobs a day, max 8 HTTP requests total when all retries fire.
- Non-authority: `decision_authority=ready_effect=execution_effect=NONE`; no changes to Unified BS trading, READY/PAPER/LIVE, M1 frozen baseline, M3/M7 reforecast, or snapshot 07 WIB.

## QA / deployment
- Tests: previous source parser, immutable evidence, daily Macro, M9A, new retry and outage-status tests.
- JavaScript `node --check`, Python compile, `systemd-analyze verify`, source date and literal fixture checks.
- Git-first PR, backup previous producer and timer, copy current Web release and surgically overlay only the seven changed Macro/ETF assets/modules. Validate all Web routes and API, then atomic symlink cutover with rollback.
- Future source outages should report source check `DEGRADED` with the exact verified code, while showing last known good ETF trade date. A successful later ingest reports `HEALTHY` and updates latest only when source truly changes.
