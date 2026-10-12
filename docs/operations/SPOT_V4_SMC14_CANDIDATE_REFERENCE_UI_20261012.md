# BOTTRADE-SPOT — SMC14 Candidate Detail reference (2026-10-12)

Scope: collapsible informational glossary for the 14 existing Native HTF
SMC detector labels in Candidate Detail. Web frontend source only.

Grounded in PR #1131 deployed Native HTF source (screener_v33/spot_v4/native_htf_structure_v1.py pattern_evidence):
1H, 4H and 1D on closed candles. Current Candidate Workspace API does not
return per-symbol SMC pattern evidence. The UI therefore explicitly shows
DATA BELUM TERSEDIA DI UI and does not infer pattern detection, BUY, READY
or PAPER state from the glossary. The 14 patterns are distinct from the
14 Strategy Matrix cells.

Source: spot_v4_web/static/candidate-workspace.js. Tests:
tests/test_spot_v4_smc14_ui_reference_v1.py. No additional Binance calls,
backend route, Telegram, BE, writer or scheduler. No production deployment
in this source-only change. Later per-coin statuses require a separately
verified read-only API projection with timeframe, as-of and closed-bar cutoff.
