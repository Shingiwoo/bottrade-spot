# P2-A — Active FAST admission blocker observability

Date: 20 October 2026. Scope: read-only original FAST admission lifecycle diagnostics.

## Source and roadmap contract

The current P0–P5 roadmap requires BS to expose source-backed candidate ENTRY NOW, WAIT, SKIP and their evidence. Historical immutable READY issuance must not be confused with currently actionable PAPER admission. SOP-ANALISIS-CRYPTO-v2.1 remains canonical; V2.2 entry timing is shadow only. Research Web A2 is outside scope.

On a live VPS sample around 13:33–13:35 UTC, original FAST lifecycle showed five active-denominator READY rows: four Sonar WAIT and one temporarily missing decision. The missing case acquired WAIT_RECLAIM on a subsequent natural cycle. Current blockers included READY frozen before the current FAST-strength episode, TP1 previously passed, structural invalidation previously breached, Sonar WAIT, weak immediate flow, relative strength and leader strength. These snapshots are not permanent error or independent performance evidence.

## Existing owner, unchanged policy

Only screener_v33/spot_v4/fast_admission_lifecycle_v1.py adds active_gate_diagnostics derived from its own already-classified active_rows, not from external sources, a symbol-only join or another scheduler.

The diagnostic reports exact original signal ID, Opportunity, Generation, current FAST episode, READY timestamp, Sonar decision/action and original gate reason codes. It groups reasons in overlapping multi-label categories. Totals for causes may exceed the active row count and are never trades, signals or a score. Original rows, counts, coverage, lifecycle states and admission decisions are retained unmodified.

Fields explicitly state decision_authority=NONE, execution_effect=NONE, changes_admission=false, changes_ready=false, no BE/LIVE mutation. No plan, SL/RR, ranking, market data call, Binance order, Telegram delivery, READY/PAPER or Sonar threshold changes.

## Quality and deployment

Source baseline was SHA256 e9049cbfa7b9a5fbcefb93f3ca826541691b5d1f2f6ab0902c1b38388314d909. Isolated patched source is SHA256 3c21716bcf2da542e7c989854b0e1df8bfb63e0b86bb229b323bd2c0ad3618ed. Five new tests, seven existing FAST tests and five Phase-8 consumer tests PASS (17 focused tests) under the existing BS Python runtime. Full pytest suite is not claimed.

Deploy only after Git merge and documentation validation: protected original source and lifecycle output backup, bounded pause of only the Signal Dev timer, inactive owner and MainPID=0, atomic exact one-file replacement, restore timer in failure trap. Verify a naturally published lifecycle output containing active_gate_diagnostics with active_gate_rows and covered/missing equal to original counts. On failure restore previous source; do not force a synthetic signal or bypass Sonar.

P2-A remains PARTIAL until a fresh original generation, actionable Sonar, approved structural SL/RR, flow and executable quote align in one causal snapshot.
