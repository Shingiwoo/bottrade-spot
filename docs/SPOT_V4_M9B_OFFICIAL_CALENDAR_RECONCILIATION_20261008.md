# M9B Official Weekly Calendar Reconciliation — 8 October 2026

**SOP basis:** SOP-ANALISIS-CRYPTO-v2.1.md and SOP-Weekly-Macro-BTC.md v1.3.
**Purpose:** reconcile existing approved M9E calendar subset with official
BEA, Census and FOMC date-only discovery WITHOUT event double counting.
No new external API or HTTP request beyond the three existing opt-in
read-only probes. No real-time market signal.

## Root problem

Earlier audits independently returned "2 BEA missing events" and "2
Census + 1 Fed missing events". These were **five official source rows**,
but one BEA and one Census row referenced the **same U.S. International
Trade in Goods and Services report, August 2026, 6 Oct 19:30 WIB**.
Summing source rows would double count a single economic catalyst.

## Strict match contract

New pure `macro_m9b_official_calendar_reconciliation_v1.py`:
- Accepts only existing M9B BEA / Census / Fed audit objects.
- Reconciles the known U.S. International Trade in Goods and Services
  aliases only when **(a) report identity, (b) reference month/year,
  (c) original timezone-aware release instant** all match exactly.
- Does NOT merge unrelated economic releases based on the same date,
  minute, broad category, partial name, or a guessed match.
- Fed FOMC minutes use their specific meeting reference date plus the
  published *U.S. Eastern release DATE*. No invented release clock,
  WIB conversion, or event impact.
- Rejects mismatched audit week, missing source, duplicate same-provider
  event or timestamp without timezone: source status PARTIAL.
- Lists unmatched source rows and unique *candidate discoveries*,
  with provider IDs, source schedule URLs, time precision and approval
  status. A discovered event is not a canonical M9E event.
- Does not claim complete U.S. calendar or complete weekend inventory:
  BLS, Treasury auctions, Fed speakers and other event families still
  need separate source validation.
- Output flags remain `calendar_inventory_verified=false`,
  `weekend_inventory_verified=false`,
  `m9b_weekly_calendar_promotion=false` and
  `m9f_reaction_eligible=false`.

The original standalone BEA and Census+Fed flags are unchanged; when
the two are invoked together, M9B now reports a consolidated read-only
`official_calendar_* ` audit field in the JSON preview.

## One-time actual VPS proof, 2026-10-08 11:13 UTC

Exact current official web fetches against approved M9E overlay:
- M9E approved subset: 2 events.
- BEA unmatched: 2 source rows.
- Census unmatched: 2 source rows.
- FOMC minutes unmatched: 1 date-only row.
- Raw unmatched official rows: **5**.
- Cross-provider same-trade duplication: **1**.
- Unique uncovered candidate discoveries: **4**.
- Three official HTTPS calls total; no added call in reconciliation.
- M9B weekly calendar: **PARTIAL**, M9B gate: **WAIT_SOURCE**.
- Canonical macro M1/M7 pointer SHA unchanged; no packet publication.

These four are *unapproved research candidates*, not a complete week's
list of U.S. catalysts. The approved M9E overlay remains unchanged.

## Safety and next

Git-first only. No deployment to active trading runtime, no new
cron/timer/service, no provider subscription or credential, no Telegram,
Paper, BE or LIVE effects, and no automatic M9B/M9F activation.

Next bottlenecks: independent BLS official inventory access without
bypassing HTTP 403; FOMC exact publication clock if used for intraday
reaction; genuine DXY / intraday US2Y/US10Y; missing institutional,
liquidity and pre-pricing evidence. Fail closed whenever unavailable.