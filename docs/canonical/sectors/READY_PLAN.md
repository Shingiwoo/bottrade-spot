# READY + Immutable BS Plan Contract

OWNER SELECTION: `SPOT_V4_READY_AUTHORITY_CUTOVER_V1`

## Authority states

Before a valid cutover activation, or before its timestamp:

```text
READY OWNER = V4_RC1_PAPER_READY_OWNER
```

At/after a valid Phase-8D cutover timestamp:

```text
READY OWNER = SPOT_V4_CANONICAL_BS_PLAN_READY_V1
SCHEMA      = 2.0.0
```

Duplicate READY ownership is forbidden.

## Input

The Unified BS owner consumes the exact-generation Phase 1–7 evidence spine and
performs the final immutable-plan integrity check.

Unpromoted research sectors are not decision dependencies.

## Output

One immutable canonical BS trade plan carrying:

```text
signal_id
opportunity_id
generation_id
symbol
side
lane / strategy / profile keys
sector_authority
entry_plan
invalidation
targets
exit_profile
qualification
market_context
contract_versions
decision_at
plan_hash
canonical_ready = true
immutable = true
```

When lane/strategy/profile are not yet backed by promoted canonical sector
authority, their values remain explicit `null` and
`sector_authority.<sector>.authority=UNPROMOTED`.

Research annotations may not fill those canonical fields.

## Non-retroactive cutover

A Phase-8B candidate created before the READY cutover remains
`CANONICAL_PLAN_CANDIDATE`.

Only a complete plan first assembled at/after `cutover_at` may become
`CANONICAL_READY`.

Pre-cutover legacy READY artifacts remain historical and are not rewritten.

## Immutability

Once `CANONICAL_READY` is emitted:

- its exact plan hash is append-only in the READY registry;
- later WAIT/upstream changes cannot rewrite or delete the emitted READY plan;
- a later generation receives a different generation/plan identity;
- Telegram, Paper and BE may not rewrite BS decision fields.

## Consumer boundary

Phase 8D grants READY authority only.

At the initial Phase-8D cutover:

```text
Paper consumer    = NOT CONNECTED
Telegram consumer = NOT CONNECTED
BE consumer       = NOT CONNECTED
Live order change = NO
```

The new READY feed is isolated until separately reviewed consumer cutovers.

READY is a trade signal, not a screening/watch state.

## Signal Dev active-symbol consumer guard — 2026-09-24

Canonical READY identity remains immutable and generation-scoped. At the PAPER
consumer boundary, a later READY identity for a symbol that already has an
economically active PAPER position is not opened as additional exposure.

Active position absent means OPEN_NEW PAPER position. Active position present
means TRIGGER_ONLY_NO_NEW_POSITION with additional_capital=0.

Trigger-only consumption preserves the new READY identity as evidence and does
not rewrite either immutable canonical plan. The trigger is consumed once; a
later new position requires a fresh generation after the prior position closes.


## 2026-10-06 — S2 structural invalidation provenance in immutable READY plan

The immutable plan now carries structural invalidation provenance separately from execution/generation geometry through `invalidation.selected`, `invalidation.selection`, `invalidation.generation_candidate`, `invalidation.thesis_candidate`, `invalidation.structural_price`, and `invalidation.structural_risk_pct`.

`invalidation.generation` is retained as a compatibility alias for the selected candidate during this migration. New consumers must use `selected` plus `selection` rather than infer stop ownership from execution timeframe. READY cannot invent or widen a stop; it only adopts the exact selected Qualification/Target geometry.


## 2026-10-06 — S5 immutable execution-readiness provenance

Canonical READY plan schema now persists `entry_plan.execution_mode`, plus `qualification.active_resistance_gate` and `qualification.execution_readiness_gate`.

This makes the immutable plan auditable as NORMAL_RETEST, SHALLOW_ACCEPTANCE, or REACCELERATION instead of recording only a generic qualified state. READY does not recompute the gate; it adopts the exact Phase-6 evidence.


## 2026-10-06 — S6 immutable momentum/flow provenance

Canonical READY now persists `qualification.momentum_flow_gate` alongside S4 resistance and S5 execution-readiness provenance. The immutable plan therefore records whether the accepted entry was `MOMENTUM_FLOW_HEALTHY`, `RELOAD_READY`, or `MIXED_CONFIRMATION_CAUTION`.

READY does not recompute RSI/MACD/flow/RS. It adopts the exact Phase-6 gate produced from closed-candle causal evidence.


## PR #916 S4 current-state Parent/Timing revalidation — 2026-10-07

For a **new MEDIUM/SWING first READY**, Phase 8 now requires both:

1. the exact Parent Thesis + Lane Timing tuple recorded by Phase 7; and
2. a fresh read of the current canonical Parent Thesis + Lane Timing producers.

The current tuple must match the Phase-7 tuple exactly:

~~~text
opportunity_id
generation_id
market_context_id
lane
parent_thesis_id
lane_entry_timing_id
~~~

A changed/degraded parent, closed timing window, stale generation, or a new
timing identity between Phase 7 and Phase 8 is fail-closed as
WAIT_CANONICAL_ADMISSION_DEPENDENCY.

FAST is an explicit Parent/Timing bypass and does not receive the
MEDIUM/SWING-only canonical_admission object inside its immutable plan.

The immutability rule remains stronger after emission: an already-emitted
CANONICAL_READY is returned from the immutable registry before new upstream
admission checks. Later Parent/Timing changes cannot rewrite or revoke that
historical READY artifact.


## PR #916 S5 re-entry lineage guard — 2026-10-07

Before first MEDIUM/SWING READY, the admission dependency additionally verifies
that the current generation is not the execution-failed generation recorded by
the Parent Thesis.

G1 execution fails
+ parent thesis survives
-> G1 cannot become READY again

fresh exact G2
+ same healthy parent thesis
+ current timing open
-> G2 may proceed to first READY

A terminal Parent Thesis (INVALID / new_thesis_required=true) cannot be re-entered
by attaching a fresh child to the old thesis ID. A genuinely new thesis lifecycle
is required.

This guard is pre-READY only. Existing immutable READY registry semantics remain
unchanged.


## 2026-10-20 — P2-A immutable READY history vs PAPER admission

The Phase-8 canonical_ready_current count includes immutable READY plans already issued and still attached to Unified Opportunity contexts. It does NOT assert fresh Sonar actionable decision, current PAPER admission, open position or entry-now permission. Historical READY remains immutable when later Phase-6/7 return to WAIT. Signal Dev FAST lifecycle classifies an exact matched plan HISTORICAL_GENERATION_INACTIVE when no current FAST-strength episode exists, even if latest-generation-for-symbol is true. Historical raw SONAR_DECISION_MISSING reasons are not current active missing-coverage incidents. Web/comparison may show exact-current READY only after its stricter BS/PAPER identity contract; no symbol-only fallback.

Audited by exact signal_id, opportunity_id, generation_id: docs/operations/SPOT_V4_P2A_PHASE8_SIGNAL_DEV_READY_AVAILABILITY_AUDIT_20261020.md. No changes to original READY issuance, immutable plans, Signal Dev, Sonar policy, PAPER, Telegram, BE, LIVE, or Binance orders.


## 2026-10-20 — FAST active-episode admission reason observability

The original Signal Dev FAST lifecycle optionally exposes active_gate_diagnostics, calculated solely from its existing active admission denominator rows. It reports original signal/Opportunity/Generation/current FAST episode and Sonar decision reason codes, grouping WAIT causes without changing any status or authority. Historical immutable READY cannot reenter admission. Missing active Sonar decisions remain visible. Cause groups overlap, and their sum is not a trade count. No new READY, order, Telegram signal, PAPER/BE/LIVE effects or ranking. See docs/operations/SPOT_V4_P2A_ACTIVE_FAST_GATE_DIAGNOSTICS_20261020.md.


## 2026-10-21 — Same-consumer Sonar missing provenance
The original FAST lifecycle audit may add active_gate_diagnostics.missing_sonar_asof, with the gate-captured Sonar snapshot age and same-cycle FAST Strength episode start for existing active Sonar-MISSING rows. This is historical point-in-time observation, not proof of persistent Sonar outage. A later Sonar decision cannot retroactively authorize immutable READY issued before the current FAST episode. The new field has authority NONE, no admission/READY/PAPER/BE/LIVE effect, and does not change existing lifecycle counts. See docs/operations/SPOT_V4_P2A_SONAR_MISSING_ASOF_CONSUMER_20261021.md.


## 2026-10-21 — P2-A qualified P6 risk reference is NOT executable SL
An optional P2-A Web comparison field may display original Phase6 qualified research structural reference only with exact current Opportunity, Generation, MarketContext and causal source checks. The selected 5m invalidation and numerical structural risk are research observations, not a PAPER/BE order stop. Phase6 does not establish final executable R:R, live quote suitability or actionable Sonar. Thus the Web must retain structural RR/room/flow comparison gaps and best_coin_now=null. No new READY owner, BS promotion, historical replay, order, Telegram route or BE/LIVE change. See docs/operations/SPOT_V4_P2A_SOURCE_EXACT_QUALIFIED_RISK_OBSERVATION_20261021.md.


## 2026-10-21 — P2-A P7 RR versus research room is not executable
Web may show P7 source TP1 RR and separate Phase2/4h room proxy only with exact current original P6 qualification/risk, Opportunity, Generation and MarketContext. Room is RESEARCH_ANNOTATION, NOT USED FOR DECISION; proxy below TP1 is an observation, never a canonical resistance veto, BUY/SKIP, realized expected move or new RR gate. Fees/slippage, real quote, FAST episode and Sonar must be independently confirmed. Original missing risk/flow/room gaps, best_coin_now=null, READY/PAPER/Telegram/BE/LIVE unchanged. See docs/operations/SPOT_V4_P2A_P7_RR_VS_ROOM_PROXY_20261021.md.


## 2026-10-21 — Original P6 causal resistance zone room as research evidence
Web may project verified original P6 5m active resistance zone, room and original gate status only for the exact current Opportunity/Generation/MarketContext, with causal zone timestamps. Zero room/inside active resistance remains source observation; do not create a second resistance veto or assumed remaining move. A WAIT policy often has no Spot quote request, not a proven failed liquidity check. No live executable quote, approved SL/target, independent BUY, READY/PAPER/Telegram/BE/LIVE mutation or new strategy. Details: docs/operations/SPOT_V4_P2A_EXACT_P6_RESISTANCE_ROOM_20261021.md.


## 2026-10-21 — P2-A top-book liquidity size and age are NOT execution authority
The original P6 entryable-only top-of-book quote may be observed in Web with its best bid/ask base-asset quantity, one best-level quote-asset notional, and BS pre-request source-clock age. Those are NOT exchange event timestamps, true full depth, actual fillability, executable order size, validated exchange filters, fee/slippage-net RR, current Sonar entry or READY/PAPER/BE/LIVE permission. P6 WAIT normally has NO quote request by design: source quote absence cannot be called measured illiquidity. No new Binance request, market source, gate, score, Telegram or execution authority. See docs/operations/SPOT_V4_P2A_TOP_BOOK_QUOTE_AGE_BASE_QTY_20261021.md.


## 2026-10-21 — Optional explicit-budget Spot L100 ask sweep is research, not trading
The original on-demand SOP data packet may compute a Decimal-based visible L100 ask sweep only with an explicit operator-provided quote-asset budget, without an additional Binance endpoint call. Covered visible L100 depth is only a cancelable snapshot, not guaranteed fill, current exchange quote, net fee/slippage RR, exchange filter compliance, READY/PAPER/BE/LIVE permission or independent coin ranking. Missing intended budget yields no new field; insufficient visible depth yields WAIT rather than imagined execution. P2-A source code is NOT activated on VPS because live SOP packet script differs materially from Git source; hash-pinned runtime reconciliation required first. See docs/operations/SPOT_V4_P2A_EXPLICIT_BUDGET_VISIBLE_ASK_L100_20261021.md.


## 2026-10-21 — Native on-demand SOP visible-depth budget compatibility
The existing optional, explicit quote-asset budget research flag from merged Git is now active in the older on-demand VPS SOP packet via a narrow, parity-tested compatibility graft. Default behavior is preserved; no default order size, extra depth call, live quote clock, account fee/filter verification, simulated fill guarantee, READY/PAPER/Telegram/BE/LIVE permission or BS admission mutation. Upstream Git and native VPS script remain source-divergent; future source sync may NOT overwrite this runtime blindly. Protected rollback and accepted source SHA are documented in docs/operations/SPOT_V4_P2A_EXPLICIT_BUDGET_VISIBLE_ASK_L100_20261021.md. P2-A remains PARTIAL.


## 2026-10-21 — Original on-demand Spot depth provenance contract
A single original on-demand SOP depth reader is now aligned on VPS with source provenance metadata, including local response time and update sequence NOT exchange event time. All previous payload values and L100 budget analysis unchanged. Neither visible depth nor this local timestamp establishes fillability, signed fees, exchange order filters, net RR, valid current FAST/Sonar or new READY/PAPER/BE/LIVE authority. Remaining unrelated Git/VPS runtime script divergence deliberately not synced. Acceptance runbook: docs/operations/SPOT_V4_P2A_EXPLICIT_BUDGET_VISIBLE_ASK_L100_20261021.md.
