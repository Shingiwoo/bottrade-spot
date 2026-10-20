# P2-A — Source-exact qualified structural risk observation

2026-10-21 | Original P6 evidence only | Read-model, no admission or trading authority

## Roadmap / governing constraints

Current P0–P5 operational roadmap: prioritize true P2-A candidate decision quality before P2-B FAST entry/SL changes, P3–P5 capture/strategy calibration. SOP-ANALISIS-CRYPTO-v2.1 is canonical; V2.2 entry timing is shadow. The existing Web API and Trade Decision Board are read-only; no alternative scorer, BUY, signal producer, market collector or READY owner is created.

Original production observation around 2026-10-20T23:17–23:21Z: AUSDT and ENSOUSDT naturally reached Phase6 qualified research, Phase7 research target/exit and immutable Phase8 READY on same exact Opportunity and Generation (snapshots changed over minutes). Both were HISTORICAL_GENERATION_INACTIVE in original Signal Dev because no current active matching FAST episode. They were therefore not actionable despite their real BS structural risk plans.

AUSDT P6 entry reference 0.0976 and original 5m buffered structural invalidation 0.0963502, selected risk approximately 1.28053 percent. ENSOUSDT earlier P6 entry reference 0.65 and structural invalidation 0.645, selected risk approximately 0.76923 percent. These are as-of source examples, NOT current trade prices or buy suggestions. P7 original default TP1 can be 4%+ while its research proxy to the 4h high may be below 4%; room_evidence is marked RESEARCH_ANNOTATION and used_for_decision=false. Do not call that research proxy authoritative market-room or final execution suitability.

## Bounded read-only projection

The existing P2-A exact original P6 projector (spot_v4_web/comparative_market_rs.py) adds optional qualified_structural_risk_source_observational only after ALL existing source gates pass: exact Opportunity/Generation/current MarketContext, closed-bar provenance, source 20-minute age, original research model/authority, causal entry geometry and no future/outcome source.

Additional requirements: qualification_pass=true, qualification_status=QUALIFIED_RESEARCH_CANDIDATE; finite positive original entry price, strictly lower finite original invalidation anchor, selected risk 0–100%, mathematically matches the entry-minus-invalidation distance within 0.02 percentage points, causal boundary verified, execution role, forbidden stop widening, canonical_sl=false. Any mismatch omits this observation. No values inferred from recent Binance quotes, P7 target ladders or P8 immutable plan.

The comparator only forwards this source evidence to the existing P2-A read-model when P6 Opportunity/Generation and MarketContext exactly match the current original Market RS source. It does not remove original risk or room gaps, set best_coin_now, change ranking, emit SL/TP, change Web/Telegram operator CTA, order or Signal Dev/BE/LIVE. It marks not_executable_sl=true, rr_not_established_by_p6=true, candidate_only=true, decision_authority=NONE. The full executable risk/quote and RR comparability gate remains HOLD.

## Test and release discipline

7 new focused positive/negative tests: exact qualified source and no trade, unqualified source, wrong generation, wrong MarketContext, canonical_sl/widening/unverified causality, NaN/inf/risk-bound violations, price/risk mismatch. 7 prior exact P6 tests and 4 P0 READY identity presentation tests. Git documentation sync PASS required.

Deploy only to new immutable presentation release containing exactly the two source changed files, verify their source SHA256 against Git, retain previous immutable Web release, atomically swap only presentation/current and restart only fresh-rotation-web.service with automatic rollback. Natural /api/latest may not have a qualified source-exact candidate at the same snapshot; in that case verify null/fail-closed rather than synthesize a qualified candidate. Do not claim live qualified risk presence unless naturally observed after deployment.

No Binance API change, no scheduler, BS/Signal Dev restart, immutable plan changes, PAPER/BE/LIVE, or market/quote collection changes.

**Roadmap P2-A remains PARTIAL.** Next: verify real Phase7/P8 R:R, source proxy room vs 4% default TP1, immediate flow and executable current quote only when independent same-generation active FAST/Sonar decision is present.
