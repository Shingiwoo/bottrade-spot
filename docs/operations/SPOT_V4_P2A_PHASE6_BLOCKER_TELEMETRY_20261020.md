# P2-A — Original BS Phase-6 source qualification gate diagnostics
2026-10-20 | No trading semantic changes | Source-side observability, not a new scheduler

## Roadmap scope

The P0–P5 roadmap prioritizes P2-A valid coin selection and source-backed WHY/BLOCKER/NEXT. The canonical objective requires BS to produce real entry, invalidation, risk and target plans; Web/research must not synthesize them. SOP V2.1 is canonical and V2.2 timing remains shadow. Research Web A2 is out of scope.

The owner chain already exists: original BS Phase-5 Entry Policy -> Phase-6 Final Qualification -> Phase-7 Target/Exit -> Phase-8 Canonical READY. No new owner, route, research collector, market API call or trade signal is authorized.

## Verified production bottleneck

Original production VPS vmi3305168, 2026-10-20 around 19:15 WIB:
- Phase-6 source counted 65 current contexts, 3 ENTRYABLE_RESEARCH_CANDIDATE and zero QUALIFIED_RESEARCH_CANDIDATE. Example blockers: AUSDT WAIT_LANE_EVIDENCE (CANONICAL_LANE_REVIEWABLE_OWNER_NOT_AVAILABLE); KERNELUSDT WAIT_ACTIVE_RESISTANCE (WAIT_INSIDE_ACTIVE_RESISTANCE); PEPEUSDT WAIT_EXECUTION_READINESS (WAIT_5M_RECLAIM_OR_HL).
- Phase-7 had 65 WAIT_FINAL_QUALIFICATION rows; no completed target/exit plan or canonical admission. This is expected fail-closed behavior, not a demonstrated missing SL/RR calculation defect.
- A later natural original P6 snapshot 2026-10-20T12:24:59.470577Z contained 7 ENTRYABLE_RESEARCH_CANDIDATE, 0 qualified; 3 active resistance, 3 missing canonical reviewable Lane owner, 1 15m entry structure reset. All 7 lacked fully approved structural risk/invalidation. These are changing market snapshots, NOT independent evaluation cohorts.

Original P6 aggregates all qualification_statuses but did not expose an entryable-only funnel explaining zero qualified. This is an operational telemetry gap and NOT a reason to change entry/risk thresholds.

## Minimal original-owner source change

Modify only existing scripts/spot_v4_final_qualification_v1.py:
- After unchanged build_qualification_registry and original event classification, append p2a_qualification_gate_diagnostics to the existing latest_summary.json document.
- Report original exact P6 research source model, evaluated_at, entryable research count, qualified vs blocked, source status and reason-code counters, approved structural risk availability and source Opportunity + Generation identities for audit.
- Invalid source model, authority, shadow or side-effect invariants give SOURCE_UNVERIFIED with NONE authority and NO candidate data.
- All details remain non-authoritative: decision_authority=NONE, execution_effect=NONE, promotion_allowed=false, no trade ranking. Helper does not change latest P6 registry, event list, P6 qualification logic, P7/P8 inputs, or existing summary fields.
- No new polling, Binance data requests, SL/TP/RR calculation, threshold changes, READY/PAPER/Telegram/BE/LIVE mutation. Spot REST API/rate-limit documentation was reviewed; public endpoint usage is unchanged.

## Test, cutover and rollback

Four focused tests cover correct original-source counts/no input mutation, fail-closed source authority, explicit missing-reason reporting and qualified research still having no trading authority. Tests were run directly as pure Python callables under trusted BS source venv because that runtime does not install pytest. Do not claim the full legacy pytest suite passed.

Original scripts/spot_v4_final_qualification_v1.py SHA256 at production baseline was 9e8be5e99f89f7206da800e6f6a77a66e1525f375c3e8b287e0bae1c9e7abbdc, matching Git main exactly.

Deploy only after source branch merged, pinned source test, protected rollback copy, original BS owner fully idle, bounded timer pause, atomic single-file switch and timer restoration. First natural P6 summary must contain the new diagnosis while actual source qualification counts/authority remain consistent. On failure roll back the source; never manually create a synthetic P6 cycle or fake event. No native L3 ledger bridge changes.

## Follow-up roadmap P2-A

Use source blocker breakdown to identify independent opportunities with correct canonical Lane owner, 5m/15m structure readiness and resistance clearance. Only after Phase-6 truly qualifies should Phase-7 risk/target evidence be expected. P2-A stays PARTIAL until approved causal risk/entry/flow and execution liquidity are available. Never turn observation into best-coin BUY.

## Controlled production deployment and natural acceptance — 2026-10-20

**Result: DEPLOYED_ACCEPTED_SOURCE_P6_DIAGNOSTICS.** Source merged in [PR #1347](https://github.com/Shingiwoo/bottrade-spot/pull/1347), Git SHA `8f2e60975966abbafd521947ebb1202d1fea4926`. Only original P6 producer script changed; no source qualification registry, order, risk/entry threshold, market request or trading authority logic changed.

- Baseline source matched original Git and VPS, SHA256 `9e8be5e99f89f7206da800e6f6a77a66e1525f375c3e8b287e0bae1c9e7abbdc`. New original P6 script source SHA256 `3c150472f9347a2aa4223af64d664f3d4bd981cfec4120f353e2ca13a846d26a`.
- Initial activation attempt **FAILED CLOSED** around 12:30 UTC because Unified BS unit was actively running (`ActiveState=activating`, nonzero `MainPID`); no replacement occurred, timer restored. The next bounded attempt paused only `spot-v4-unified-bs-v1.timer`, waited until the **original owner was inactive and PID=0**, atomically installed the single signed source, imported it, then restored the timer. Cutover completed **2026-10-20T12:33:10Z (19:33:10 WIB)**.
- Original protected source backup, pre-cutover registry/summary, events log, read-only source attestations and final acceptance receipt (mode `0600`) are in `/mnt/spot/research/ops_audit_receipts/root/p2a_p6_qualification_gate_cutover_20261020T1232Z/`.
- An initial bounded natural acceptance observation ended just before a natural P6 publication and returned `NATURAL_ACCEPTANCE_NOT_OBSERVED_WITHIN_BUDGET`. **Do not interpret this timing result as a failed pipeline.** Independent follow-up confirmed the first naturally published P6 output **2026-10-20T12:39:54.875575Z** included `p2a_qualification_gate_diagnostics.status=PASS_RESEARCH_GATE_DIAGNOSTICS`, with matching current registry timestamps, zero authorization and mutation, and internally consistent counts.
- Natural snapshot at 12:39:54Z: **8 entryable research candidates, 7 blocked, 1 qualified**. The **ETHFIUSDT** Opportunity `UO-6ca50cade4157e1b30ce`, Generation `UG-eea276833ba945c1b026`, naturally attained `QUALIFIED_RESEARCH_CANDIDATE` with source-selected structural risk ~0.6354% and candidate invalidation present. This was a spontaneous market/qualification outcome; the new diagnostic helper did not create or promote it.
- Original Phase-7 research snapshot evaluated at 12:40:00Z reported **one `TARGET_EXIT_PLAN_RESEARCH_CANDIDATE`** and `canonical_admission_pass=1` **in Phase-7's research gate**, alongside 67 `WAIT_FINAL_QUALIFICATION` rows. This is not proof of final Phase-8 canonical READY or permission to execute.
- Separate Web `/api/latest` at 12:40:47Z remained FRESH with **zero exact current READY, zero PAPER READY, zero OPEN PAPER**, and `best_coin_now=null`. Therefore **do not advertise ETHFIUSDT as BUY / actionable entry**. Both original Unified BS and Signal Dev timers and Web service remained active; Native L3 bridge SHA256 `72bebdbc852b51958e7cc8bd8be845ed2552f3e3da476cadf62c494a260eb542` unchanged.
- Four source-focused diagnostic regression functions PASS directly under the existing BS venv, Python compilation PASS, documentation sync PASS. Full historical repository pytest was **not** run because pytest is not installed in the production venv.

**Roadmap conclusion: P2-A remains PARTIAL.** We now have trustworthy original-source data to diagnose WHY Phase-6 candidates are blocked, plus a naturally advancing P6/P7 example. Continue to validate Phase-8 immutable READY provenance and comparable approved risk/flow/quote evidence *before* best-coin verdict. No changes to LIVE, BE, orders, READY authority, or original BS entry semantics.
