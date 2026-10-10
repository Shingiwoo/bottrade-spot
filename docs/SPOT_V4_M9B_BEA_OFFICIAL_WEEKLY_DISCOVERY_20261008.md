# M9B Official BEA Weekly Calendar Discovery — 8 October 2026

SOP: SOP-Weekly-Macro-BTC v1.3 and SOP-ANALISIS-CRYPTO-v2.1.
Mode: opt-in read-only / research Git SHA, no service or trading changes.

## Why this matters
The existing M9E calendar automation watches a **verified schedule
subset**, not a complete seven-day U.S. macro event inventory.
At this cutover, its current week overlay held two verified events
(Oct 8 Department of Labor claims and Oct 9 University of Michigan
sentiment). Neither event certifies coverage of BEA, BLS, Census,
the Federal Reserve, Treasury auctions, Fed speakers, or geopolitics.

## New auto-discovery, no paid API
A new pure HTML parser and bounded HTTPS reader
`macro_m9b_bea_week_discovery_v1.py` pulls only the fixed official
https://www.bea.gov/news/schedule/full page when explicitly invoked.
Uses standard-library `HTMLParser`, America/New_York DST-aware
source times, Asia/Jakarta release times, exact seven-day week
boundaries, a source SHA256 and immutable discovery IDs.
Network: one bounded HTTPS call, no credentials, no extra cron,
no periodic background task, no data writes.
Rejects oversized/unstructured/invalid tables and redirects outside
the official HTTPS BEA host. Results are **discovered events**,
not approved M9E schedules, consensus, actuals, importance ratings,
or M9B full-week verified inventory.

The M9B research CLI flag is:
`--bea-live-calendar-probe --calendar-overlay-root PATH
 --week-id YYYY-MM-DD/YYYY-MM-DD`.
The existing root overlay read uses hash + baseline/revision identity
validation. The probe fails if attempted with `--publish` or
`--output`. It compares source name + time to approved M9E metadata.
Unmatched results are reported, never auto-published or injected
into a frozen baseline.

## Actual VPS source canary (2026-10-08 ~10:18 UTC)
- Verified approved M9E overlay event count: 2.
- BEA HTTPS official schedule: retrieved and parsed (not mock).
- For week Oct 5–11 WIB: **two** unrepresented BEA items:
  - Tuesday Oct 6 **19:30 WIB**, U.S. International Trade in Goods
    and Services, August 2026 (NEWS).
  - Tuesday Oct 6 **21:00 WIB**, Services Supplied Through
    Affiliates, 2024 (DATA, importance not assigned).
- This is an **observed gap**, not proof that these events were
  scheduled/known at the original M9E approval time, and not
  proof that BEA is the entire U.S. macro calendar.

## Other official coverage remains missing
The BLS publishes a free, updated .ics calendar at
https://www.bls.gov/schedule/news_release/bls.ics .
A one-shot live VPS request returned **HTTP 403 Access Denied**.
Do not bypass robots/access restrictions. BEA, Census and the
Federal Reserve official websites returned HTTP 200 from the VPS;
only the BEA schedule has been parsed/validated in this phase.
No official BEA API key or paid vendor was added.

## Status and safety
- M9B weekly calendar remains PARTIAL.
- Full-week/event weekend inventories remain UNVERIFIED.
- All source discoveries are read-only, no manual calendar update
  required for the *probe*, but no automatic recurring fetch
  is yet installed and no event is approved without review.
- `SPOT_V4_MACRO_WEEKLY_AUTO` and
  `SPOT_V4_MACRO_REACTION_AUTO` remain OFF.
- No revision/M1 baseline changes, telegram or trades.