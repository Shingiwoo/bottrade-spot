# P2-A — Phase-8 immutable READY versus current Signal Dev entry availability

Date: 2026-10-20 | Phase: P2-A | Action: READ_ONLY source audit + regression tests | No promotion or trade-semantic change.

## Roadmap and scope

The operational P0–P5 roadmap requires source-backed BS decision quality: which market/coin, when ENTRY NOW/WAIT/SKIP, causal structural invalidation, risk and capture. UI cannot invent BUY or a trade plan from research. Owner chain remains Phase-6 Qualification -> Phase-7 Target/Exit -> Phase-8 Immutable Canonical READY -> independently gated Signal Dev PAPER consumer. SOP V2.1 is canonical, V2.2 entry timing is shadow. Research Web A2 stale is out of scope.

## Correction to prior session interpretation

At 2026-10-20T12:39:54.875575Z, original BS Phase-6 naturally qualified ETHFIUSDT and Phase-7 emitted one target/exit research candidate at 12:40:00Z. Exact Phase-8 audit **confirms ETHFIUSDT did become immutable Canonical READY** at 2026-10-20T12:40:01.952733Z with original plan hash and Signal ID. A previous report of zero Web exact-current READY must NOT be interpreted as no Phase-8 READY issuance.

Phase-8 canonical_ready_current is a registry-preserving count of immutable READY plans currently attached to Unified Opportunity contexts. It is NOT currently actionable entry count, and already-issued plans cannot be rewritten/revoked simply because Phase-6/7 later return to WAIT. The much larger canonical_ready_registry includes historical READY issuance.

## VPS production source audit

Root-protected source-matched receipt:
 /mnt/spot/research/ops_audit_receipts/root/p2a_phase8_signal_dev_exact_contract_20261020/audit.json
(mode 0600).

- Phase-8 original: SPOT_V4_CANONICAL_BS_PLAN_READY_V1, CANONICAL_ACTIVE, no duplicate owner; 10 current-context immutable READY and 2,817 total registry records at snapshot.
- All 10 have original immutable signal_id, plan_hash, Opportunity ID and Generation ID, and match the original Signal Dev lifecycle by **exact signal_id + opportunity_id + generation_id**. No symbol-only inference.
- All 10 were classified HISTORICAL_GENERATION_INACTIVE, 0 in active FAST Sonar admission denominator and 0 admitted. Raw historical SONAR_DECISION_MISSING codes must NOT be counted as ten missing decisions on active FAST episodes.
- The latest-generation-for-symbol field may be true even in HISTORICAL_GENERATION_INACTIVE when no current active FAST-strength episode exists; that is contract behavior rather than evidence of stale generation sequencing.
- Signal Dev admitted_count=0 and active_signal_count=0. Web P2-A separately enforces current BS plus PAPER READY identity, and its exact_canonical_ready_count=0 / best_coin_now=null does not mean original BS failed to issue a historical immutable READY.
- Phase-8 issuance, immutable historical plan storage, and Signal Dev PAPER admission are separate authority gates. No replays, manually triggered READY, synthetic input or Binance order was created.
- Different source evaluated_at values remain independently timestamped observations, never retrospectively combined as a new trade event.

## Regression coverage

Added tests/test_spot_v4_p2a_phase8_signal_dev_historical_readiness_20261020.py against the **existing** original build_fast_admission_lifecycle source:

1. An immutable READY without a current active FAST episode stays historical/inactive, does not enter admission denominator and does not mutate the source plan.
2. With an actual current FAST episode and absent Sonar decision, the episode is CURRENT_EVALUABLE and counts as active missing: it is NOT hidden as historical.
3. An older READY generation on the same symbol is suppressed and cannot inflate active denominator.
4. A genuine current Sonar WAIT decision is evaluated/covered but NOT admitted.
5. A newer admitted generation cannot retroactively admit an older suppressed generation.

Five focused direct Python tests PASS under the installed BS venv. Full repository pytest was not run because pytest is not installed in that production venv. No model/admission logic or production source file was changed.

Official Binance Spot REST endpoint/rate-limit documentation was checked. No new Binance call, order filter/price grid change, fee assumptions, client edit or order action in this session.

## Roadmap next decision

P2-A remains PARTIAL. Do NOT loosen Sonar, reinterpret historical READY as BUY, or 'fix' Phase-8 immutability which already works as contracted. The remaining gap is new exact-current FAST episode + causally valid Sonar actionable decision combined with source-verified structure, SL/RR, flow and executable quote. Acquire independent real forward evidence, then review any proposed semantic change. Trade Decision Board must keep historical immutable READY, currently PAPEr-admitted READY, and Primary4 discovery as distinct states.

Final: SOURCE_CONTRACT_PASS, NO_TRADING_CHANGE, no new owner, scheduler, collector, PAPER/READY/Telegram/BE/LIVE change.
