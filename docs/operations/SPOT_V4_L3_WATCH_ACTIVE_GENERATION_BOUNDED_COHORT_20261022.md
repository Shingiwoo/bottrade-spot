# L3 Native WATCH — bounded active-Generation sampling repair (2026-10-22)

**Classification:** Bug in observation scheduling of current deployed Unified BS owner, not a new research strategy or canonical trading policy. Existing Stage + Native WATCH remain in one owner; default non-WATCH Stage behavior unchanged.

## Audit: real S8 production evidence

Native WATCH schema 1.1/reader-first is active with UID979 `spotv4bs`; Web is FRESH. Real natural Stage cycle evaluated 2026-10-22 04:05:59 UTC with `native_watch_checked=5`, `native_watch_appended=0`, `CURRENT_GENERATION_MISSING=5`, while independent read-only current S8 owner snapshot verified 69 exact four-way joined Opportunity/Market Context/Phase3/Generation identities, of which **15 had `generation_alive=true` and signed `ACTIVE_RESEARCH` Generation objects**. Thus `CURRENT_GENERATION_MISSING` for the five scanned rows was genuine, but not evidence that every one of the 69 lacked Generation. The pre-existing 300-second rotation of all 69 sorted rows could repeatedly spend all five slots on ineligible Generation rows, even with an active cohort available.

## Repair

Existing `scripts/spot_v4_unified_opportunity_v1.py` Stage owner retains its same lock, same Binance public candles, same ledger, same Stage owner, same no-execution contract, same five-per-cycle bounded HTF cohort, and the same original rotation if Native WATCH opt-in is OFF.

When Native WATCH is ON: partition exact four-way eligible identities into current active Generation (`generation_alive is True`, dict `status=ACTIVE_RESEARCH`, `UG-` ID, exact symbol) and all other rows. Select at most **three active + two non-active**, with deterministic disjoint five-minute rotation inside both classes. If one class is small, fill from the other without exceeding five, without repeats; ensure neither class is permanently starved. **This controls sampling priority only** and does not confer valid 1h/15m source, fabricate Generation, alter pattern confirmation, bypass Stage/Generation/HTF causal check, emit READY or trading instructions. The validator remains the final arbiter. Up to 5 HTF fetches and up to 3 supplemental FAST 15m reads per cycle if relevant; no autonomous scanner or HTTP endpoint.

## Tests and admission

- Unit tests: 15 active/54 inactive => 3+2 per cycle; full cohort coverage within 27 cycles; exact old opt-out selection for 70 cycles; all active/all inactive/tiny lists including zero; forged/inconsistent Generation status/ID/symbol never promoted into active sampling; no in-place mutations.
- Existing true runner tests verify durable idempotence, Stage causality, separated no-READY authority, WATCH opt-in and zero-receipt diagnostics. Baseline 18 PASS for two focused modules; broader integration and docs/governance acceptance required before production.
- Immutable source deployment must target existing S8 UID979 BS unit only. Keep previous release and original producer drop-in for rollback. Do not change PAPER, Web, Macro or Telegram services.
- Post-deploy verify one **newly started natural BS Stage cycle** with `native_watch_enabled=true`, `checked<=5`, legitimate status and fewer sampled nonactive blockers as expected. A positive watch receipt requires genuine live exact current Generation and causal closed bars; if none, report blockers, never fake receipt.

Reference: Binance Spot public market klines are GET /api/v3/klines; this change neither modifies endpoint, interval, timestamp semantics nor creates order capabilities. The SOP v2.1 primary and experimental entry-timing v2.2 remain unchanged; FAST/MEDIUM/SWING ownership stays WATCH-only.
