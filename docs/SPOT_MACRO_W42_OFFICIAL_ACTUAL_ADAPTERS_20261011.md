# W42 official M2 actual adapters, October 11 2026

Scope: presentation-only macro context, no READY, ranking, orders, or auto publish.

1. CPI release October 14: BLS public API series CUUR0000SA0, September 2026 unadjusted vs September 2025, percentage YoY, 0.1 rounding.
2. PPI release October 15: BLS public API WPSFD4, September vs August 2026 seasonally adjusted final demand percentage MoM, 0.1 rounding. Preserve preliminary index footnotes.
3. Retail release October 15: official Census retail/sales.html September report. Require October 15 date and exact reference month; percentage MoM headline.

Official actual is not consensus surprise. Missing consensus remains UNAVAILABLE; do not infer BTC reaction or predict path.
Fails closed on missing September data, wrong host, wrong series, invalid values, HTTP403, pre-release polling, or untrusted redirect.
W42 descriptive-only V1.4 partial clusters are explicitly accepted as partial timing (no manufactured cluster boundaries).
Other three W42 events remain unsupported by M2 actual adapters; the calendar itself remains partially covered.

Root deployment after existing 00:02 WIB W42 activation:
- Install one-time transient timer for 00:08 WIB (6 minutes after W42) via exact Git SHA.
- Abort if W42 pointer or success receipt missing, or runtime hash changed.
- Backup only two macro modules; atomic replace with rollback, no trading change or service restart.
- Tests 44 PASS across new adapters and existing M2/M9E regression.

Official references:
https://www.bls.gov/developers/api_signature_v2.htm
https://www.bls.gov/ppi/fd-id/ppi-final-demand-intermediate-demand-aggregation-indexes-by-title-and-series-id.htm
https://www.census.gov/retail/sales.html
