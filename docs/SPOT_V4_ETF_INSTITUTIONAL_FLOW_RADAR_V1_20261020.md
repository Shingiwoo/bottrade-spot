# Institutional BTC ETF Flow Radar V1 — BOTTRADE-SPOT

Status: research-only / presentation-only. Git-first, no new paid account/API, no X login. SOP-Weekly-Macro-BTC-v1.4 Annex E/V1.4-G "aggregate before narrative".

- Source: https://farside.co.uk/bitcoin-etf-flow-all-data/ (US$m). btcfundflows.com is only a link and comparison pending timestamp/unit verification; it does not supply verified flows.
- Source validation: HTTPS same-origin final URL, status 200, bounded 1.7 MB response, single Farside table with expected columns, unique UTC-safe trading dates, 15 complete most recent rows, all issuer cells finite, total-versus-issuer sum within rounding tolerance.
- Missing '-' cells remain unavailable; zero only when Farside explicitly publishes 0.0. All-null market-holiday rows are excluded from trading-day windows.
- Aggregates: latest total, BlackRock IBIT, net non-IBIT, 12 ETF issuer breakdown, 5 and 15 last trading-day total. SELECTIVE_INFLOW means positive IBIT and positive total BUT net other ETFs negative; NOT broad accumulation.
- BTC reaction always NOT_VERIFIED; ETF flow USD never converted to "BTC purchased" without independently verified unit and methodology.
- Append-only evidence content hashes, atomic active pointer, fail-closed read-only GET integrated into existing /api/v3/macro-roadmap as institutional_flow. Data age >3 UTC calendar days explicitly STALE; no auto trading, READY, signal, macro rebase or M7 effect.
- Producer: scripts/spot_v4_etf_flow_radar_v1.py, Python stdlib only. Separate systemd service/timer, as sentinelx user, ProtectSystem=strict; read/write only research/spot_v4_institutional_flow_radar_v1. Twice a day (07:40/19:40 WIB) to reflect different possible Farside update times.
- UI /macro: Institutional Flow Radar under today's scenario, before macro calendar; numbers in USD millions with 12-issuer table, last 5 dates, freshness, Farside source link and disclaimer. Live Monitor: concise 3 numbers + class/status in existing Macro modal.
- Historical website data can be revised, so archive prior immutable snapshots. Original timestamp in Farside is TRADING DATE, not publication timestamp; do not misstate it.
- Source gaps: source URL unreachable, table mismatch, future date, insufficient complete history, stale dates -> UNAVAILABLE/STALE. Existing Macro continues working independently.
- QA: synthetic parser/path tests, source checks on current Farside page, JS syntax, complete existing M2/M9E tests, live HTTP GET status and rollback.

## 2026-10-25 — Source verification: BLOCKED on incomplete Farside latest trade date

Read-only direct query from the **pre-existing Farside URL** on 2026-10-25 01:15 UTC verified 837,113 bytes and 699 structurally parsed date rows. The most recent date (2026-10-23) has `total_usdm=-137.9` but the `HODL` issuer cell is explicitly **missing**. Therefore 14/15 of the latest trading-day rows have complete fund breakdown, and the producer raises `LATEST_FIFTEEN_INCOMPLETE` per existing intended fail-closed rules. This explains `spot-v4-etf-institutional-flow-v1.service` exit status 1 while its timer remains `active/enabled` for its next natural poll.

Last hash-verified evidence at trade date 2026-10-22 remains valid and `institutional_flow.status=AVAILABLE` while within 3 UTC calendar days, but `source_check.status=DEGRADED` with `error_code=LATEST_FIFTEEN_INCOMPLETE`. As that evidence ages, reader will appropriately report STALE. This is **not** a stale Web cache, disabled scheduler, or missing historical source data. No missing HODL number has been inferred, substituted with zero, synthesized from a noncomparable provider, or published. No production source code, validator, snapshot or timer was modified during the investigation.

**BLOCKED reason:** publisher's incomplete latest date in verified external source, outside BS runtime control. Existing timer can retry at next scheduled source poll. Check again after source provides a complete issuer row. Don't relax 15-day/source-sum validation or claim verified 23 Oct flow in the UI. No trading authority affected.
