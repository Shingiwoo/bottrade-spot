# Chat C L3.6 — Stage provenance replay validation

Date: 2026-10-11 UTC; branch stacked above source-only L3.5 Draft
PR #1115 (base exact SHA 628b530b0aa88dfc9eb8c7e95517a6bcfa991740).
**SOURCE ONLY / NOT A CAUSALLY COMPLETE NATURAL STAGE REPLAY /
NO LIVE STAGE CARRYOVER / NO MERGE OR PRODUCTION DEPLOYMENT**.

## Scope and critical boundary

The optional review_movement_stage_provenance_v1() is defined within
the existing Unified Opportunity owner
screener_v33/spot_v4/unified_opportunity_v1.py. No new engine,
scheduler, runner, writer, source packet, strategy, or BE connection
has been created. It calls the existing L3.5
validate_movement_episode_snapshot_join_v1() on an actual
Opportunity/Phase2 current-snapshot-shaped packet plus exact Phase3
and optional Generation rows, using a prior episode snapshot receipt.
It never rewrites context IDs on a prior L3.1 state or passes
fabricated adapted state to replay_movement_stages_v1().

**L3.5 stage_carryover_authorized=false is unchanged.** L3.6
also returns stage_carryover_authorized=false and
transition_applied=false on ALL paths. Even its positive result,
PARTIAL_CAUSAL_TRANSITION_PROPOSAL_NO_CARRYOVER, is **NOT**
a valid READY/PAPER/Telegram/BE/LIVE signal or persisted state.

## Required independent source proof

1. Current snapshot: exact stable symbol + Opportunity ID +
   episode_index via L3.5. The Phase2 current market_context_id must
   be the real time-scoped _snapshot_id(opportunity_id, observed_at)
   and match any supplied current Phase3/Generation.
   A prior episode receipt must show earlier valid hashed
   snapshot, matching SAME stable Opportunity episode. Rotation
   is normal; it does not authorize inherited trading state.
2. Prior L3.1 state: exact model, matching old snapshot ID, same
   Opportunity ID/symbol, no execution authority, last source close
   <= prior evaluated_at <= prior snapshot observed_at. Stage must
   be a known one; missing history is UNAVAILABLE, not inferred.
3. Current Native HTF: causal model, complete, nontrading,
   source cutoff parity for 1h/4h/1d, no future/stale bars;
   1h source-close time strictly newer than prior stage source.
   Latest closed price must preserve prior base support.
4. Current Phase3: causal, geometry_complete, closed 5M and 15M
   source cutoffs, THESIS not canonical SL, right-confirmed 15M
   invalidation anchor before the current source cutoff,
   close still above the anchor. Any confirmed LL since the
   prior stage blocks positive continuation.
5. Adverse events: newly observed bearish 1H BOS/CHoCH,
   base support breach, thesis invalidation breach, or
   falsely confirmed/mismatched breakout blocks review.
   The selected first/second leg pattern must be BULLISH,
   CONFIRMED at the current 1H close, with previously confirmed
   right-side pivots and exact source provenance. A bilateral
   pattern needs closed bullish breakout direction.
6. Only exactly one attested L3.2 structural fact with
   exact 1h/4h/1d cutoffs, current context ID, native
   source-as-of, positive close, no trading effect, and
   L3.1-supported transition is considered. The current
   first/second reclaim, impulse BOS or held HL has its
   own independent positive closed-candle checks.
   A fresh second-leg Generation must be ACTIVE_RESEARCH,
   not EXPIRED/TERMINAL/INVALIDATED, ID distinct from old,
   parent bound to old owner Generation, with started_at
   after prior source close and no later than current close.
7. A positive candidate is STILL PARTIAL because the current
   Native HTF last_event and bounded Phase3 latest_points
   cannot prove an exhaustive history of intervening
   bearish CHoCH/BOS/reclaims between the two snapshots.
   L3.4 5M phase event continuity, causal natural RS/flow,
   calibrated thresholds and missing intermediate source
   observations remain separately unproven.
   No market performance or Stage READY is concluded.

## Test evidence and coin coverage

New tests/test_spot_v4_movement_stage_provenance_l3_6.py:
**37/37 PASS**. Synthetic fixture scenarios execute the real
L3.5 validator and source-only L3.6 review. Positive
fixture-only candidates for LUMIAUSDT, MBLUSDT, STRKUSDT,
CHIPUSDT remain PARTIAL with no carryover authorization;
also test FIRST_RECLAIM_ACCEPTED, IMPULSE_CONTINUATION_ACCEPTED
and PULLBACK_SUPPORT_HELD. Negative tests cover support
break, bearish BOS/CHoCH/CHoCH variant, false neckline/reclaim,
bearish pennant breakout, unconfirmed/future pivots,
future source receipt, crossed packet/source cutoffs,
stale snapshot, cross-episode/cross-symbol, invalid
thesis, missing Phase3 geometry, 15M LL after prior
stage, expired/reused or unbound Generation, forged
prior trading authority, and nonmutating inputs.

Related selected source regression: **708/708 PASS**
(5267 pre-existing warnings; includes L1-L3,
Opportunity, Market Context, Generation, Native HTF,
Parent Thesis and selected S8 OS/network/source controls).
The source patch initially caused an unintended L3.4
helper insertion, which was reverted BEFORE the final
clean 708/708 test run. It was NOT committed as behavior.
Full repository pytest, strict S7 and real runtime
parity are NOT claimed to pass.

### Frozen natural-data coverage (independent of synthetic fixtures)

Read-only connected VPS files, exact top-level symbol events,
from 2026-10-10T00:00Z through 2026-10-11T12:40:00Z:

| Symbol | Opportunity events / distinct IDs | Phase2 events / distinct IDs | Phase3 events | Generation events / opened | 1m OHLC-lite cache in checked dataset | Full natural T0 eight-stage verdict |
|---|---:|---:|---:|---:|---|---|
| LUMIAUSDT | 49 / 42 | 121 / 53 | 86 | 60 / 1 | Present, no volume/taker | PARTIAL / SOURCE_INSUFFICIENT |
| MBLUSDT | 30 / 30 | 53 / 34 | 40 | 34 / 0 | Not found | UNAVAILABLE / SOURCE_INSUFFICIENT |
| STRKUSDT | 93 / 63 | 300 / 74 | 218 | 122 / 4 | Not found | UNAVAILABLE / SOURCE_INSUFFICIENT |
| CHIPUSDT | 54 / 38 | 253 / 53 | 207 | 85 / 3 | Not found | UNAVAILABLE / SOURCE_INSUFFICIENT |

Owner events = *change-event logs*, NOT complete immutable
as-of 1H/15M/5M, volume, RSI/MACD/forward RS, BTC, USDT.D,
pivot confirmation, and failed-reclaim histories. A missing
1M file in the checked outcome cache is NOT proof no
public Binance historical OHLCV exists elsewhere; it
only means the exact frozen natural packet needed for
this session was NOT verified. The previous exact LUMIA
source window/hashes at earlier T0 cutoffs remain in
docs/operations/CHAT_C_L3_LUMIA_NATURAL_T0_IDENTITY_AUDIT_20261011.md.
Counts above come from a later fixed 12:40 UTC audit
cutoff and are not interchangeable with that earlier receipt.

**CAUSAL NATURAL CONFIRMED POSITIVE TRANSITIONS: 0.**
The four positive test coins use *controlled producer-shaped
fixtures only*. No T0 live/forward evidence is invented,
and no profit, hit-rate, expectancy, trigger timing
improvement, or automated discovery is asserted.

## Ownership, governance, disposition

L3.6 is a read-only research reviewer of SOURCE-level
candidate transitions, not an integration of old stage into
the current snapshot. No changes to
build_registry(), Phase2 _snapshot_id(), L3.1–L3.5
canonical guards, S8 source, strategy/entry/SL/TP,
BE/PAPER/LIVE, Telegram, root cron, systemd or payment.
L3.5 validator remains permanently
stage_carryover_authorized=false in this branch.

Before any stage adoption: obtain complete independently
frozen natural multi-timeframe/flow/RS/structure source
history for all intended lanes and negative controls;
resolve intervening bearish event reconstruction;
create a separately gated L3 stage migration proof
without context rewrites; complete whole regression,
strict S7 governance and Chat B S8 release
reconciliation against latest main. Do NOT merge
stacked Draft PRs or deploy now.

FINAL_STATUS=PARTIAL_L3_6_CAUSAL_PROVENANCE_REVIEW_SOURCE_ONLY
NEW_TESTS=37_PASS
SELECTED_REGRESSION=708_PASS
COIN_FIXTURE_COVERAGE=4_OF_4_SYNTHETIC
NATURAL_T0_CONFIRMED_STAGE_TRANSITIONS=0
NATURAL_T0_COMPLETE=NO
STAGE_CARRYOVER_AUTHORIZED=FALSE
STAGE_TRANSITION_APPLIED=FALSE
S7_STRICT=BLOCKED_PREEXISTING
S8_RELEASE=NO_GO
MAIN_MERGE=NONE
PRODUCTION_DEPLOYMENT=NONE
READY_PAPER_BE_LIVE_MUTATION=NO
