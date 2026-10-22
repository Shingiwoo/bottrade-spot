# Macro BTC W43 M9E DOL / Unit / Scheduler Repair

2026-10-23. Scope: isolated Macro M2 official event pipeline, not trading.
- W43 initial job MAJ-dcecf2200bf9cb2e78a5d431 ran attempt=0 and expired 2026-10-22T18:30:00Z. Do not rewrite this historical due-job, do not claim it ran at 19:30 WIB.
- M9E still uses date-specific DOL HTML as first attempt, but if HTTP not 200 for event Oct22 it queries the exact official PDF 102226.pdf at https://oui.doleta.gov/press/2026/102226.pdf. PDF is accepted only with HTTPS trusted final DOL URL, PDF byte signature, bounded pages, explicit Oct22 publication, week ending Oct17, SA claims integer, and previous revised value. Uses optional open-source pypdf reader; absent reader/source HTTP403 -> WAIT_OFFICIAL, never fabricated.
- M2 state normalization: frozen forecast unit THOUSAND_PERSONS requires original DOL CLAIMS_PERSONS between 50k and 1m, division by 1000 before publishing/surprise. Source metadata retains raw_actual and raw_previous_revised with raw_actual_unit and normalization rule. Other M2 event types remain unaffected.
- Timer every five minutes explicitly sets Automation enabled and EVENT_AUTO=1; all weekly publication, macro reforecast, reaction, M7, postweek flags OFF. Source failure remains WAIT_OFFICIAL or EXPIRED; source endpoint 403 is not an M2 verification.
- Past expired W43 Oct22 job requires a **separate, explicitly verified reconciliation**, with actual observed timestamp, after official PDF acquisition. No original due-job change or retroactive claim that polling occurred at release time.
- Today's Oct23 two S&P Global Flash PMI events have no approved M9E source adapter. They remain UNSUPPORTED; UMICH final existing adapter covered but publication verified only after release date, phase check.
- No API keys, no new paid services. pypdf is open source; dependencies must be available in isolated runtime and tracked.

## Production acceptance
Verified official first-party ETA hosted PDF: https://oui.doleta.gov/press/2026/102226.pdf (9 pages; 548860 bytes; SHA256 6bc739a9ccf4035720b6f09b6108c9800bb3d35bedb358938eaefa009ab974f8). Direct runtime read correctly extracted Initial Claims 194000 and previous revised 200000, with published release date 2026-10-22 and measurement week ending 2026-10-17.

After installer starts scheduler, the missed original job transitions to EXPIRED with attempt=0. Independently, operator can run scripts/spot_v4_macro_w43_dol_late_official_reconcile_v1.py in dry-run mode and then once with --commit-late-reconciliation. It requires matching document SHA256 and active immutable W43 baseline, original EXPIRED attempt=0, writes new OFFICIAL_ACTUAL evidence with observed_at **now**, and a dedicated immutable operator receipt. Never claims original T0 ran or edits its attempt history; M1/M3/M7 and execution remain untouched.
