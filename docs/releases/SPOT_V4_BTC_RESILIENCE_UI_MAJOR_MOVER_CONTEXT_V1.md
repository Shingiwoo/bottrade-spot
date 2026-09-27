# SPOT V4 BTC Downside Resilience UI + Major-Mover Context V1

Date: 2026-09-28
Status: research/presentation implementation
Canonical behavior change: NO
Decision authority: NONE
Execution effect: NONE

## Scope

This change exposes the existing SPOT_V4_MARKET_PRESSURE_RESILIENCE_V2 telemetry in the Live Monitor and completes the bounded runtime derivatives context used by the Major-Mover precursor.

UI changes:
- Captured timestamp is split into date and WIB time on separate lines.
- The eight summary cards are made more compact.
- A compact BTC/USDT + USDT.D reference strip is shown below the eight cards.
- Rotation Candidates and Market Movers display BTC-downside-resilience badges when actual risk-off pressure was observed.
- Badge levels: BTC↓ LEADER, BTC↓ STRONG, BTC↓ RS+.
- Badges remain ranking hints only and never change READY/admission.

Major-Mover context changes:
- New SPOT_V4_MAJOR_MOVER_CONTEXT_V1 sidecar.
- Bounded to six current Sonar/Micro candidates per refresh; no global futures scan.
- Cache TTL is 285 seconds, so Binance derivatives/reference data refreshes approximately every five minutes.
- Fetches Binance USD-M OI 1H/8H/24H/72H-low reservoir context, funding, global account positioning, top-trader accounts, top-trader positions and taker buy/sell ratio.
- Refreshes BTC/USDT reference price and reuses persisted Unified Market Context USDT.D.
- The context sidecar runs before Major-Mover Precursor and remains fail-open.

## Catalyst policy

Catalyst data is not synthesized. The context collector accepts only a verified optional feed at research/spot_v4_major_mover_catalyst_v1/latest.json. When no verified feed exists, catalyst remains UNAVAILABLE_EXTERNAL_RESEARCH_REQUIRED. This preserves SOP V2.1 external-verification requirements.

## Resilience badge contract

A badge is emitted only when Market Pressure Resilience has at least one actual risk_off_frame. Classification is inherited from SPOT_V4_MARKET_PRESSURE_RESILIENCE_V2:

- COUNTER_MARKET_LEADER -> BTC↓ LEADER
- DEFENSIVE_OUTPERFORMER -> BTC↓ STRONG
- RELATIVE_OUTPERFORMER -> BTC↓ RS+

No badge is shown when BTC/USDT.D did not produce an actual risk-off test.

## Safety

- no Canonical READY mutation
- no Strategy/Profile mutation
- no Paper authority change
- no Telegram authority change
- no BE/live-order change
- missing derivatives/catalyst remains fail-open
- normal +10/+20/+30% mover path remains unchanged

## Validation

- targeted manual regression: 38/38 PASS
- Python compile: PASS
- JavaScript node --check: PASS
- live adapter projection against current runtime: PASS
- current Rotation Candidate badges observed on NMR/ACM/PSG during the validation snapshot
- current Market Mover badges observed on QNT/GLMR/RARE/CVX/QI and other symbols with valid risk-off evidence
- bounded derivatives integration probe: 6/6 selected symbols returned available derivatives context