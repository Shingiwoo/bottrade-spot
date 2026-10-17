# P2-A — Comparative Coin Selection from existing BS, observational only

**Date:** 18 October 2026 WIB. Baseline exact Git main 9f64f0c9546a8a34a8d92c7d8e0c7b3c8a047414. Scope: existing Web Candidate Reconciliation, no new scanner/scheduler/API endpoint/panel, trade authority, READY, PAPER, Telegram, BE or LIVE.

## SOP basis and verified missing comparability
Primary SOP-ANALISIS-CRYPTO-v2.1.md requires RS vs BTC at 1H/4H/24H, forward RS, entry structure and location, immediate persistent taker flow/liquidity, macro BTC/USDT.D and structural invalidation/risk before calling a coin best for trading. V2.2 is an entry-timing addendum SHADOW, not canonical.

Existing GET /api/v3/live-root.candidate_reconciliation contains exact original Unified BS Opportunity ID and episode, canonical Lane only if verified, disposition, WHY/BLOCKER/NEXT, primary4_slot and existing exact READY identity. It does NOT project comparable multi-horizon RS, forward RS slope, liquidity/flow, structural entry/invalidation RR, nor exact Market Context ID joined to the candidate comparison. Existing Primary-4 is ordered for protected discovery visibility, not trade suitability.

Real isolated patched Web GET from actual original BS at 2026-10-17T22:19:02Z: 79 current rows; 60 qualified exact Opportunity/episode IDs; 0 exact READY. Four Primary-4 discovery candidates were USTCUSDT (WAIT_RETEST_CANDIDATE → HEALTHY_RETEST_ACCEPTANCE), DUSKUSDT (WAIT_REQUALIFICATION → FRESH_REQUALIFICATION), APEUSDT and LSKUSDT (PHASE7_NOT_COMPLETE → CANONICAL_PLAN_ADVANCE). All four lanes UNCLASSIFIED at this snapshot. These are observed fluctuating source values, never BUY advice.

## Bounded improvement, no ranking hallucination

- New pure function in spot_v4_web/comparative_selection.py is called by the existing build_candidate_reconciliation and only adds candidate_reconciliation.comparative_selection to existing /api/v3/live-root response. No separate API, UI control, scanner, signal scheduler, provider or new owner.
- Compare a single exact snapshot. Identity requires exactly one same-symbol current row, an Original BS Opportunity ID, positive integer episode, identity_quality EXACT_OPPORTUNITY and PURE_BS membership. Ambiguous same-symbol owners never count as exact. Preserve existing Primary-4 order without changing its selector, cards or Trade Decision Board.
- Preserve original BS WHY/BLOCKER/NEXT source codes and only exact canonical lane or UNCLASSIFIED. Report exact READY only when already-established exact active BS+PAPER provenance, Generation, signal ID and plan hash match. Even then entry_plan_authorized remains false in this read-only comparator.
- The five lacking data dimensions are explicitly named. best_coin_now stays null, with no new score/rank, because available data is not yet sufficient to compare actual trade suitability. Native CONFIRMED pattern is not promoted to READY or used to pretend suitability.
- Every comparison outcome carries decision_authority NONE, and ready/paper/be/live mutation false. Existing reconciliation input/output rows and existing UI remain unchanged.

## Tests and next step

Pure negative controls cover duplicate symbols, missing/boolean/zero episode, weak source, symbol-only, wrong READY identity, no generation/signal/plan hash, Native-only and market-rank false positives, exact READY visible without selecting fake winner, and original reconciliation integration. P1 native and existing K1/K2 regression also run. No Binance public GET or live trading API changed.

Next P2-A increment: bind real closed-bar, source-identity-consistent original BS multi-horizon RS, flow/liquidity and structural risk with Market Context + Generation, and only then assess cross-candidate quality; afterwards render a compact explanation using the existing Trade Decision Board. This first increment establishes explicitly that discovery order is not tradeability order.

Status: P2A_COMPARISON_READONLY / IDENTITY_GUARDS / NO_BEST_COIN_WITH_MISSING_SOP_EVIDENCE / PRIMARY4_AND_READY_UNCHANGED.
