# P2-A Sonar MISSING as-of consumer evidence

21 October 2026. Scope: original FAST lifecycle read-only diagnostics; NO trade admission changes.

The P0-P5 roadmap P2-A requires truthful WHY/BLOCKER/NEXT. SOP V2.1 is canonical and entry timing V2.2 is shadow. A Phase-8 immutable READY does not become actionable merely because a new FAST episode starts. Research Web A2 is out of scope.

At 22:08:46Z the original Signal Dev lifecycle had eight FAST active rows: four covered, four raw Sonar MISSING. In the later Sonar registry PYTHUSDT had WAIT_RECLAIM for the same episode, while Strength had closed REZUSDT, WALUSDT and ZAMAUSDT. These are independent source timestamps, NOT proof of a producer outage or authority to backfill an old event. ZROUSDT had actionable BREAKOUT_CONFIRMATION but an old READY predating its active episode; the original gate blocked it correctly.

The active Signal Dev runner has a separate S8 opt-in source path and is NOT identical to Git main. This repair must never replace that runner. Only the original lifecycle module with identical source SHA on VPS/Git is changed.

The existing original lifecycle module adds an optional nested active_gate_diagnostics.missing_sonar_asof field, computed only from same-cycle gate_by_signal and original active_strength already used by admission. For active raw SONAR_DECISION_MISSING cases it captures exact signal/opportunity/generation/FAST episode, gate Sonar snapshot age vs max age, gate and episode identity proof, and READY time compared with current episode start. Unverifiable values remain UNVERIFIED; no later Sonar file is reread. The nested field is authority NONE and changes_admission/READY/PAPER/BE/LIVE false. All original rows, counts, Sonar gate, ranking and admission remain unchanged.

Tests: six new source regressions + 17 earlier focused FAST/Phase8 tests PASS; no full pytest suite claim. Deploy only after Git merge by stopping the existing Signal Dev timer, waiting boundedly for inactive PID=0, atomically replacing exactly one lifecycle module with protected source backup, and restoring timer. Verify natural consumer output: nested missing count equals original active_decision_missing, all other status/counts and authority unchanged. Roll back on failure; do not manually generate signals.

Official Binance Spot General REST docs explain asynchronous data sources and rate limits; this repair performs no Binance API call or order. P2-A remains PARTIAL pending fresh same-generation Sonar actionable, structural SL/RR, flow and executable quote evidence.


## Production acceptance — 2026-10-21 05:21 WIB

**Deployment verdict: DEPLOYED_ACCEPTED_READ_ONLY.** Original model source landed in [PR #1354](https://github.com/Shingiwoo/bottrade-spot/pull/1354), Git main SHA `5adf7106492c9d6f6603f29c3db81081d9759c4d`. No runner, Sonar producer, READY, PAPER, Telegram, BE or LIVE change.

- Original active source SHA256 `3c21716bcf2da542e7c989854b0e1df8bfb63e0b86bb229b323bd2c0ad3618ed`; new active original lifecycle module SHA256 `0f5ba3c50ab8c4fac5e8dd33785d873b797386d71140545272af85b09d219b59`. Hash exactly equals merged Git and tested staged version.
- Before cutover, original Signal Dev service was activating. Stopped only `spot-v4-canonical-signal-dev-paper-v1.timer`, waited until the existing owner service was idle (`MainPID=0`), installed one model file atomically at **2026-10-20T22:21:41Z**; timer restored with failure rollback protection. Existing Signal Dev runner S8 opt-in script was left untouched.
- A naturally generated original Signal Dev lifecycle at **2026-10-20T22:21:48.414745Z** exposed `active_gate_diagnostics.missing_sonar_asof`: active cohort 3, original active missing count 1, missing with fresh-at-consumer gate Sonar snapshot 1, and original immutable READY predating the current Strength episode 1. **ZROUSDT** was the exact missing current case. The nested diagnostic's counts equal the original lifecycle counters, source identity is verified, later Sonar data was not used, and the new field explicitly has NONE decision authority / zero trading mutations. Market conditions can change; this is a point-in-time receipt, not a permanent Sonar shortage.
- Original Unified BS, Signal Dev timers and Web service were all `active`; Web health `FRESH`, authority `NONE`. No Binance trade API calls or new order.
- Root-only acceptance, original source rollback and pre-change output snapshot retained at `/mnt/spot/research/ops_audit_receipts/root/p2a_sonar_missing_asof_cutover_20261020T2221Z/ACCEPTED.json`, `events.log`, `lifecycle_model.before.py`, `lifecycle.before.json`. The receipt was permission `0600` on acceptance.
- Six new focused plus 17 existing source regressions PASS (**23/23**), Git documentation sync PASS. Full repository pytest, forward profitability and GUI browser tests not claimed.

**Roadmap decision:** P2-A remains `PARTIAL`; no BUY is authorized. The fix enables truthful source-cycle distinction between missing-at-consumer and subsequent Sonar coverage, while preserving old READY episode causality. Next: forward observe actual newly frozen current FAST generation, original Sonar actionable and validated BS structural SL/RR, flow and executable quote before comparing coins.
