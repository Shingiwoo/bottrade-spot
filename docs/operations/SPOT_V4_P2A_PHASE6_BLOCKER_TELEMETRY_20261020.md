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
