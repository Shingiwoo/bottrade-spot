# FRED Daily Historical Macro Auto-Refresh — isolated production design

## POST-DEPLOY PRODUCTION RECEIPT — 7 Nov 2026 20:29 WIB — PASS SERVICE CANARY / NATURAL_NEXT_PENDING

- Source PR [#1885](https://github.com/Shingiwoo/bottrade-spot/pull/1885) merged as exact Git SHA `6dbaee95396f3035965659328aee9268aa6179a9`. Guarded VPS checkout `/home/bottrade-spot-sync` clean detached at that SHA. Original installed `/opt/spot-v4-macro-fred-daily-v1/screener_v33/spot_v4/macro_fred_daily_history_v1.py` blob `37f8709436275a77d0a91b2e9a7fcf36c6696c76` matched pre-fix Git and was backed up privately as `/opt/spot-v4-macro-fred-daily-v1/.fred_daily_history_before_6dbaee95.py` (mode 0600). Only **existing source module** replaced atomically with exact merged Git blob `dc1038a1d7ff6c63242ecb36c3415c47cd10f935`. Candidate source syntax compile PASS and post-service source-parity PASS. No secret touched; no new service, timer, or restart of Web/BS/PAPER.
- At 2026-11-07 **14:29:17–14:29:19 CET** (20:29 WIB), the **same existing** `spot-v4-fred-daily-v1.service` was started once to recover only isolated FRED data. It completed `inactive/success/ExecMainStatus=0`, four official FRED reads, `latest_status=UPDATED`, `baseline_mutation=false`, `canonical_macro_pointer_mutation=false`, `m9f_reaction_eligible=false`, `ready_paper_telegram_be_live_mutation=false`. Existing CLI `--audit` returned **`CACHE_VALID`**, `series_count=4`, `as_of_utc=2026-11-07T13:29:19.379770+00:00`, immutable snapshot SHA256 `d073f96365e2540bd43eeb78a42cf459b5c4e18de01ac685e19b04eedff2db3f`.
- `spot-v4-fred-daily-v1.timer` remains **active/enabled**, unchanged `OnCalendar=*-*-* 05:15:00 UTC`, next fire as sampled `2026-11-08 06:20:46 CET` (12:20:46 WIB). Canonical Unified BS/PAPER/storage-housekeeping timers remain active. Web `/health` HTTP200 `UPDATING` while BS in progress, Web authority NONE. Disk 48% used, 203G available. Exact source and provenance preserved, fallback backup accessible to authorized operator only.
- **Acceptance classification:** `PASS_SOURCE_DEPLOYED / PASS_EXISTING_SERVICE_CANARY / PASS_CACHE_AUDIT / NATURAL_NEXT_PENDING`. A manual *afternoon* read does not prove the original midnight source-date bug absent at 12:15 WIB. Record native natural trigger 8 Nov and cache pointer status *after* that trigger before closing the recurrence observation. Original 4–7 Nov FRED_HTTP_400 logs remain historical; no invented evidence for their error message body.


## 7 November 2026 — FRED daily `realtime_*` vintage rollover fix (existing owner, no new unit)

**Incident:** existing `spot-v4-fred-daily-v1.timer` at `05:15 UTC` (12:15 WIB +0–10m jitter) failed 4–7 Nov, with identical `FRED_HTTP_400` on the allowlisted DCOILWTICO, DGS10, DGS2, DTWEXBGS and `WAIT_SOURCE`, exit2. Existing credential has valid format and permissions, and the four public FRED reads succeeded **without key replacement** in a read-only 7-Nov ~20:22 WIB probe (`DAILY_HISTORY_READY`). A controlled FRED v1 future-`realtime_start` probe returned HTTP400; its sanitized error category referred to the real-time/date parameters (not the key). This strongly supports (but cannot prove from missing historical HTTP error bodies) that the original 05:15 UTC request reached FRED while **New York had crossed midnight but St. Louis (Central time) had not**. FRED API docs explain date-only `realtime_start`/`realtime_end` behavior; no FRED credential or provider migration required.

**Minimal code fix:** `screener_v33/spot_v4/macro_fred_daily_history_v1.py` now uses **`ZoneInfo('America/Chicago')`** for the same single FRED vintage date in both native four-source request and result validation. It no longer constructs an early New-York-next-day vintage which the upstream rejects at the winter 12:15 WIB timer firing. No provider IDs, 4-source requirement, source freshness/age, unit, cache model, M9F gating, URL, key, scheduler cadence, M1/M7/BS/READY/PAPER/Telegram/BE/LIVE are changed. If FRED unexpectedly responds with the wrong date, vintage mismatch still fails closed.

**Evidence before patch:** full read-only four-source FRED probe on 7 Nov returned `DAILY_HISTORY_READY` with DGS2/DGS10 latest observation 5 Nov, DTWEXBGS latest 30 Oct, DCOILWTICO latest 3 Nov and no missing source. Historical Nov4–7 failures remain audited; old cache pointer must not be considered fresh. **QA before deployment:** candidate source + regression tests on Git branch, direct isolated 6/6 stdlib assertion cases PASS at winter NY/Central gap, after Central midnight, summer NY/Central gap, normal date, negative mismatched response, and invalid credential no-network. `pytest` package is absent on VPS; do not claim full pytest suite PASS from these direct checks.

**Deployment/acceptance:** no new timer/service. Stage with exact merged Git SHA, preserve byte backup of only the installed FRED source module, Python `compile` and byte parity, then atomic replace of the **existing** `/opt/spot-v4-macro-fred-daily-v1/screener_v33/spot_v4/macro_fred_daily_history_v1.py`; do not touch secret. Existing FRED oneshot may be run once after preflight (not concurrently) to restore **only** the isolated cache, and then `--audit` must return CACHE_VALID. Keep FRED timer at 12:15 WIB. **Natural next scheduled post-patch run remains a separate observation**: do not claim the midnight bug is fixed end-to-end from an afternoon canary alone. Last legitimate isolated `latest.json` snapshot remains retained. No fallback to keyless CSV/third-party data.


Date: 2026-10-08 (Asia/Jakarta)
SOP basis: `SOP-Weekly-Macro-BTC.md`; `SOP-ANALISIS-CRYPTO-v2.1.md`.
Scope: read-only FRED network operations; **isolated local daily cache writes only**.

## Data contract

Official FRED daily series:
- DGS2 — US Treasury constant maturity 2Y (% annual yield)
- DGS10 — US Treasury constant maturity 10Y (% annual yield)
- DTWEXBGS — broad trade-weighted USD index, **not ICE DXY**
- DCOILWTICO — Cushing WTI daily spot price, **not CL futures**

Each FRED row retains its **original daily observation date**, separate
FRED vintage date and UTC fetch time. A successful fetch is not proof of an
intraday observation. Data is usable as historical fundamental context
only. No M9F reaction provider is implied, and `REACTION_AUTO=0` remains.

## Low-load automated refresh

- One systemd timer: `spot-v4-fred-daily-v1.timer`.
- `OnCalendar=*-*-* 05:15:00 UTC`, corresponding to 12:15 WIB,
  `RandomizedDelaySec=10min`, `Persistent=true`.
- One service invocation runs **four** allowlisted FRED HTTPS GETs and exits.
  No continuous process, no new Python dependency and no paid service.
- Reads existing root-owned 0600 key from
  `/etc/bottrade-spot/secrets/fred_api_key`. It never prints this key or
  request URLs containing it.
- Service runs with `ProtectSystem=strict`, `ReadWritePaths` restricted to
  the isolated cache, `NoNewPrivileges=true`, root because the existing key
  is root-readable only. No app trading config or unit modified.

## Cache (not canonical macro state)

Isolated state root:
`/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_fred_daily_history_v1`

- `snapshots/YYYY-MM-DD/<sha256>.json`: write-once content hash.
- `latest.json`: points only to the latest fully validated FRED cache.
- `deploy.receipt.txt`: status written by operator cutover only.
- `.refresh.lock`: flock prevents overlapping jobs.

Only complete four-source reads may advance the cache pointer. Missing
FRED values, stale observations, corrupt payloads, wrong source family or
HTTP errors never overwrite a previous valid snapshot. Audit verifies
content hashes and fails closed on pointer path traversal or tampering.

An explicit `load_fred_m9b_historical_records()` helper exposes only
`historical_macro_series` for M9B, bounded by a 48-hour cache age.
It **does not** publish a new M9B weekly packet, change M1 frozen baseline,
alter active M7 revision, create M3 snapshots or mutate READY/Paper/Telegram/BE/LIVE.

## Safe operator cutover

`deploy/weekly_macro_fred_daily/cutover_daily_refresh.sh` requires root
and the exact 40-character GitHub merge SHA. It:

1. Confirms the existing root FRED secret and existing macro feature flags.
2. Refuses to overwrite an existing FRED service or install directory.
3. Stages code and unit files from **exact Git SHA**.
4. Proves Python syntax and dry-run with network disabled.
5. Runs a one-time 4-series read-only FRED HTTP canary, writes one isolated
   cache snapshot and audits its immutable digest.
6. Installs only the new FRED module code and the new service + timer.
7. Enables the timer and launches one explicit hardened systemd service
   canary to verify real sandbox permissions and successful cache refresh.
   That adds four one-time FRED reads, with no new subscriptions.
8. Verifies active timer, checks three existing web APIs
   and the Unified BS timer, issues a receipt.
9. If installation fails, disables/removes the newly installed FRED
   timer/service and its staged code. The successfully audited isolated
   cache is not deleted; no canonical pointers were ever modified.

**Do not run this script through an unprivileged SentinelX agent.** Use a
root-authorized interactive operator terminal; do not paste FRED key.
Do not start the FRED service manually while an automatic run is active.

Expected success receipt:
`FINAL_STATUS=PASS_FRED_DAILY_ISOLATED_REFRESH_TIMER`

## Remaining work

- Live root-authorized exact-SHA cutover and an audited natural daily timer
  firing must pass before claiming scheduled refresh is active.
- M9B can consume isolated FRED history using the helper as a distinct
  evidence source during a future audited weekly packet build. This PR does
  not switch the M9B canonical source pointer.
- M9F live reaction sources US2Y/US10Y/DXY/WTI still require separate,
  timestamped, licensed intraday providers and five real event canaries.