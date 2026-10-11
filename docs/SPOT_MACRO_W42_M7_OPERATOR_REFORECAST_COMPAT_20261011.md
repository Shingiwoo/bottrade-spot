# Weekly Macro M7 operator revision compatibility — 11 October 2026

Macro path remains observational and operator-authored. This patch does not enable auto reforecast.

- Historical W41 R1 uses SOP V1.1 and remains immutable.
- W42 M1 uses SOP V1.4; matching M7 revision validation must accept V1.4.
- M7 must reject mismatched revision SOP vs active baseline.
- At weekly rollover M7 ignores the previous week's revision pointer when determining new revision sequence/parent. Immutable past revision files are retained.
- No reaction or revised BTC path is fabricated. Do not publish M7 without independently verified M2, M3 rates/DXY and flow evidence, after freeze and source provenance checks.
- Production M7 has a small intentionally different OVERRIDE_FIELDS list. Use narrow patcher against live file and preserve unrelated bytes. No replacement of entire runtime source.
- File is SentinelX-owned, so direct Git-exact staging can be deployed without root; do not alter W42 transient timers or macro scheduler flags.

Tests: 3 W42 and 12 legacy M7 tests (one pytest-parametrized case separately skipped under temporary lightweight runner). No live trades or signals affected.
