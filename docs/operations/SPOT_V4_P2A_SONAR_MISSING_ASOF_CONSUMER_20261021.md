# P2-A Sonar MISSING as-of consumer evidence

21 October 2026. Scope: original FAST lifecycle read-only diagnostics; NO trade admission changes.

The P0-P5 roadmap P2-A requires truthful WHY/BLOCKER/NEXT. SOP V2.1 is canonical and entry timing V2.2 is shadow. A Phase-8 immutable READY does not become actionable merely because a new FAST episode starts. Research Web A2 is out of scope.

At 22:08:46Z the original Signal Dev lifecycle had eight FAST active rows: four covered, four raw Sonar MISSING. In the later Sonar registry PYTHUSDT had WAIT_RECLAIM for the same episode, while Strength had closed REZUSDT, WALUSDT and ZAMAUSDT. These are independent source timestamps, NOT proof of a producer outage or authority to backfill an old event. ZROUSDT had actionable BREAKOUT_CONFIRMATION but an old READY predating its active episode; the original gate blocked it correctly.

The active Signal Dev runner has a separate S8 opt-in source path and is NOT identical to Git main. This repair must never replace that runner. Only the original lifecycle module with identical source SHA on VPS/Git is changed.

The existing original lifecycle module adds an optional nested active_gate_diagnostics.missing_sonar_asof field, computed only from same-cycle gate_by_signal and original active_strength already used by admission. For active raw SONAR_DECISION_MISSING cases it captures exact signal/opportunity/generation/FAST episode, gate Sonar snapshot age vs max age, gate and episode identity proof, and READY time compared with current episode start. Unverifiable values remain UNVERIFIED; no later Sonar file is reread. The nested field is authority NONE and changes_admission/READY/PAPER/BE/LIVE false. All original rows, counts, Sonar gate, ranking and admission remain unchanged.

Tests: six new source regressions + 17 earlier focused FAST/Phase8 tests PASS; no full pytest suite claim. Deploy only after Git merge by stopping the existing Signal Dev timer, waiting boundedly for inactive PID=0, atomically replacing exactly one lifecycle module with protected source backup, and restoring timer. Verify natural consumer output: nested missing count equals original active_decision_missing, all other status/counts and authority unchanged. Roll back on failure; do not manually generate signals.

Official Binance Spot General REST docs explain asynchronous data sources and rate limits; this repair performs no Binance API call or order. P2-A remains PARTIAL pending fresh same-generation Sonar actionable, structural SL/RR, flow and executable quote evidence.
