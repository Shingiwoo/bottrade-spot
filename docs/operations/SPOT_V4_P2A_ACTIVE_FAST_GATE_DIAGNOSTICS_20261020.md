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


## Production cutover and natural acceptance — 20 October 2026, 21:08 WIB

**Result: DEPLOYED_ACCEPTED_SOURCE_OBSERVABILITY; P2-A remains PARTIAL.**

- Original change landed on remote `main` at Git commit `2b25e7191b71b59d7f164d5bf4927ebbb5134ab1`, containing the original source, five focused tests, canonical READY contract and changelog. The corresponding source PR is [#1350](https://github.com/Shingiwoo/bottrade-spot/pull/1350); its PR state was reported `OPEN` by the API when acceptance was recorded even though the resulting change was already verifiable in `main`. This publication discrepancy must not be concealed or used to fabricate merge status.
- Original production module SHA256 `e9049cbfa7b9a5fbcefb93f3ca826541691b5d1f2f6ab0902c1b38388314d909`; new production module and commit source SHA256 `3c21716bcf2da542e7c989854b0e1df8bfb63e0b86bb229b323bd2c0ad3618ed`. Source matches original tested staging.
- Stopped only the original Signal Dev timer, waited without terminating the active service until `ActiveState=inactive` and `MainPID=0`; switched precisely the original `fast_admission_lifecycle_v1.py` module atomically at `2026-10-20T14:08:34Z`. Its pre-cutover source and lifecycle snapshot are retained protected for rollback. Restored original Signal Dev timer; Unified BS and Web not restarted.
- A **natural** Signal Dev cycle at `2026-10-20T14:08:45.998367Z` published the new `active_gate_diagnostics`. The audit validator confirmed the extension's row count, covered count and missing count equal the unchanged original lifecycle counters, with `decision_authority=NONE`, `execution_effect=NONE`, `changes_admission=false`, no BE/LIVE effects.
- Natural admission-denominator snapshot: **9** latest-generation READY with active FAST strength; **3** covered/evaluated Sonar decisions; **4** current Sonar missing; other two were not marked with `SONAR_DECISION_MISSING`, and those fields are not an exhaustive status partition. Multi-label causes observed: 5 `ready_predates_current_episode`, 5 `sonar_not_entry_actionable`, 4 `current_leader_strength_missing`, 4 `current_sonar_decision_missing`, 2 `relative_strength_not_strong`, 1 `plan_invalidation_already_breached`, 1 `plan_target_already_passed`. These are overlapping explanation counts, **not** seven separate trade opportunities.
- Root-protected acceptance and rollback evidence: `/mnt/spot/research/ops_audit_receipts/root/p2a_fast_active_gate_cutover_20261020T1407Z/ACCEPTED.json` (`0600`), plus `events.log`, `fast_admission_lifecycle.before.py`, and `lifecycle.before.json`. Three services/timers `active`; `/health` `FRESH`, Web authority `NONE`.
- Focused test count: new 5 + pre-existing FAST 7 + previous Phase-8 consumer 5 = **17/17 PASS**. Git documentation sync PASS. Full pytest suite and user-browser visual validation were not performed; do not imply otherwise.

**Next roadmap P2-A:** distinguish *truly missing* active Sonar decisions from stale or nonactionable ones using timestamp-exact naturally generated cohorts, then validate newly frozen READY within the same FAST episode and complete approved structural SL/RR + flow/liquidity before considering any actionable coin verdict. No threshold relaxation, historical READY replay, order placement or P2-B/P3–P5 promotion.
