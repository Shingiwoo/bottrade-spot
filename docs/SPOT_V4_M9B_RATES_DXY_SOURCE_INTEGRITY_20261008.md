# M9B Rates/DXY Source Integrity — 8 October 2026

Basis: SOP Weekly Macro BTC v1.3 and SOP Analisis Crypto v2.1.
Mode: Git-first, offline/read-only, no production trading changes.

## Issue addressed
M9B previously accepted a generic cross-market number and retrieval
timestamp without instrument identity, risking broad USD index FRED
DTWEXBGS being confused with genuine ICE DXY. It could also return
READY_FOR_REASONING even when rate sources were labeled PARTIAL.

## Hardening
- Known USD proxy identifiers such as DTWEXBGS and broad
  trade-weighted indexes are blocked from being relabeled as DXY;
  rate/DXY source stays UNAVAILABLE with explicit reason.
- Daily-only US2Y/US10Y observations remain PARTIAL/delayed if used as
  quote sources, never masquerading as intraday quotes.
- The top-level M9B gate refuses READY_FOR_REASONING when a required
  rate/DXY source is PARTIAL or stale.
- The FRED history adapter exposes daily 2s10s curve spread in basis
  points, preserving same-day observation date and cache snapshot SHA.
- An optional manual Treasury Atom XML file parser compares true
  daily 2Y/10Y observations to the FRED same-date values. It uses only
  the offline file supplied by an operator, refuses DTD/XXE, future
  data, invalid dates, rate mismatches and oversize files.
- Operator-supplied XML content is NOT proof of trusted TLS origin.
  The report explicitly marks source_origin_verified=false.
- Root-only exact SHA operator canary now stages all imported M9B
  BTC, FRED, M9E and Treasury modules; canary also asserts FRED
  daily-curve context and genuine ICE DXY still unavailable.

## Live source limitation
One bounded read-only HTTPS request to official US Treasury XML feed
from the VPS timed out (14 seconds, zero bytes) on October 8.
Therefore the Treasury crosscheck was tested using controlled synthetic
XML fixtures, not a real Treasury live fetch.

The existing FRED daily cache previously passed a root-only source
canary. This phase has not re-run that root-protected canary.
No additional paid or credentialed provider was used.

True DXY / intraday US2Y-US10Y remain WAIT_SOURCE. M9B overall remains
nonready until those and the seven-day event inventory are verified.

No runtime deployment, automation change, M1/M7 mutation, macro
publication, Telegram, READY, PAPER, BE or LIVE effect was introduced.