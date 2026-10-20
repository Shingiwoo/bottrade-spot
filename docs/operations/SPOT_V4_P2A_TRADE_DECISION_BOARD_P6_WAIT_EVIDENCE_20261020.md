# P2-A — Trade Decision Board displays exact-current P6 WAIT provenance
2026-10-20 | Web presentation only | source test and controlled deployment

## Roadmap and observed blocker
The operational roadmap P0–P5 prioritizes BS candidate selection and truthful WAIT/SKIP/WHY/NEXT evidence. Primary4 discovery is not an actionable coin ranking, and the UI may not create trade entry, SL/TP, RR or BUY. SOP V2.1 is canonical; V2.2 timing recheck remains shadow. Research Web A2 stale is out of scope.

On an inspected native P6 production snapshot, 68 final-qualification research contexts exist, 0 have approved candidate_invalidation, execution_invalidation, selected_structural_risk_pct or risk_policy. Structural geometry may contain reference invalidation levels, but these are NOT approved trade SL or RR. The Board already withholds immutable plans unless verified independently by BS/PAPER.

Existing P2-A source comparison API includes exact-original P6 research entry policy WAIT state and execution readiness for current Opportunity+Generation+Market Context. Trade Decision Board JS was not showing it. A coherent live snapshot showed CVXUSDT WAIT_RETEST / WAIT_5M_RECLAIM_OR_HL and KITEUSDT WAIT_RETEST / WAIT_15M_STRUCTURE_RESET. These are mutable observed states, NOT READY or actionable BUY.

## Read-only change
The existing Board app.js adds one decisionBoardExactP6WaitEvidence helper and additive detail under decisionBoardCurrentEvidence. It neither changes Board action, sorting, ranking, filters, operator WHY/BLOCKER/NEXT, nor the immutable plan panel.

Only current CANDIDATE or CANONICAL_WAIT with exact current source Opportunity, Generation, canonical lane, absence of independent exact READY and uniquely matching original P2-A Primary4 source P6 may show the research WAIT detail. The producer already validates P6 Market Context and closed-bar causality; the JS additionally verifies original model marker, research-only authority, explicitly unapproved structural risk, allowed WAIT status, supported TFs and fresh monotonic P6/MC/UI timestamps. Missing or mismatched data falls back to the existing current BS explanation.

The raw discovery canonical_ready=true hint DOES NOT establish an exact current READY identity: only independent original BS+PAPER signal and immutable plan hash do. So the legacy hint must not suppress a causally verified research WAIT. Verified exact READY blocks this overlay.

Display: BS CURRENT · P6 RESEARCH; exact source WAIT policy / structure reason; WAIT saja, SL/RR belum disahkan. Neither geometry reference nor prior exploratory risk numbers are shown as executable plan.

## QA and release
16 hermetic Node positive/negative cases cover source-exact WAIT, raw discovery hint, wrong IDs, missing/duplicated source, exact READY, forged authority, future/stale packet, invalid risk label and entryable research not eligible as WAIT. Also run node --check on the entire JS plus previous 7 original P6 source and 4 P0 READY regressions.

Deploy via a separate versioned immutable presentation release (only static/app.js delta), retain old pointer and root-only receipt, atomic symlink switch, scoped existing fresh-rotation-web restart; verify health/API FRESH and newly served JS bytes, test natural UI helper on actual current source snapshot and leave operator visual/browser QA open if not independently performed.

No Binance market API, network polling, new BS owner, Telegram route, READY/PAPER/BE/LIVE or Spot execution change. P2-A remains PARTIAL pending source-verified complete SL/RR, flow and execution liquidity, macro context and full candidate selection verdict. Research Web A2 is deprioritized.


## Immutable JS cache-busting prerequisite
During pre-cutover inspection on 2026-10-20 12:06 UTC, /static/app.js returned Cache-Control: public, max-age=31536000, immutable. A one-file app.js release would not reliably reach browsers still using the original script URL. Therefore update only the existing script query version in static/index.html to suffix p2a-boardwait-2000ea9e-20261020; the underlying JS path and API routes are unchanged. Confirm root GET is no-cache, new script GET returns pinned updated JS bytes, and previous immutable release is preserved. Source PR #1344 merged at SHA 2000ea9e2b9ed455968c3ea78e9fcfd0032d65e2; cache version follow-up merged separately. This is an asset delivery requirement, NOT a feature or trading strategy change.
