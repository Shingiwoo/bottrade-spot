# Spot V4 SGT-2 Origin Strategy Lineage V1

Date: 2026-09-26

Status: **PASS_SGT2_RESEARCH_DIAGNOSTIC**

## Purpose

SGT-2 follows SGT-1 and separates:

1. technical Strategy pattern;
2. RS-vs-BTC selection overlay;
3. later entry/retest state.

No threshold is invented or changed. Existing Strategy Matrix rules are only
partitioned by rule ownership.

## Rule split

Selection overlay keys:

- rs_15m_vs_btc_pp
- rs_1h_vs_btc_pp
- rs_4h_vs_btc_pp

All other current cell rules remain on the technical pattern side.

Momentum is explicitly NOT declared complete after the split:

- FAST_MOMENTUM = UNDER_SPECIFIED_AFTER_RS_SPLIT
- MEDIUM_MOMENTUM = UNDER_SPECIFIED_AFTER_RS_SPLIT
- SWING_MOMENTUM = UNDER_SPECIFIED_AFTER_RS_SPLIT

This prevents a loose positive-return/EMA condition from being silently
promoted as a complete benchmark-neutral Momentum definition.

Reversal remains excluded because the current Matrix already marks those cells
under-specified.

## Historical scope

2024 through 2026-09-24, Phase-A Top-10 historical universe.

The replay evaluates BTC for benchmark-neutral technical positive control and
the other nine Phase-A symbols for Pattern-vs-Full-Matrix comparisons.

Lane outcome horizons stay frozen:

- FAST = 6h
- MEDIUM = 48h
- SWING = 168h

Future outcome is used only after an event is causally frozen.

## Pattern versus current full Matrix

The pure technical pattern layer is intentionally broader. The RS-vs-BTC
overlay materially improves precision and therefore should remain a selection
filter.

Selected results:

| Cell | Pattern +4% | Current full Matrix +4% | RS overlay precision lift | Full/Pattern event retention |
|---|---:|---:|---:|---:|
| FAST_BREAKOUT | 6.77% | 31.27% | +24.50 pp | 3.30% |
| MEDIUM_BREAKOUT | 37.32% | 61.01% | +23.69 pp | 6.05% |
| MEDIUM_TREND_FOLLOWING | 38.18% | 60.83% | +22.64 pp | 9.85% |
| SWING_BREAKOUT | 61.83% | 74.46% | +12.62 pp | 9.63% |
| SWING_TREND_FOLLOWING | 61.63% | 74.03% | +12.41 pp | 11.57% |

Momentum diagnostic:

| Cell | Pattern +4% | Full Matrix +4% | Lift |
|---|---:|---:|---:|
| FAST_MOMENTUM | 6.76% | 37.91% | +31.15 pp |
| MEDIUM_MOMENTUM | 37.38% | 66.73% | +29.35 pp |
| SWING_MOMENTUM | 61.66% | 78.20% | +16.54 pp |

Momentum pattern-only figures are diagnostic only because those pattern
definitions are under-specified after RS extraction.

Conclusion:

RS-vs-BTC is valuable, but it should be stored as a selection overlay rather
than being inseparable from the semantic Strategy identity.

## BTC benchmark-neutral positive control

Once RS-vs-self is removed from the technical pattern definition, BTC can be
used as a technical positive control.

For 2024:

| Cell | Events | +4% | +10% | MFE P50 |
|---|---:|---:|---:|---:|
| MEDIUM_BREAKOUT | 1,189 | 28.01% | 2.86% | 2.33% |
| MEDIUM_TREND_FOLLOWING | 641 | 28.39% | 3.12% | 2.32% |
| SWING_BREAKOUT | 641 | 60.53% | 22.62% | 5.67% |
| SWING_TREND_FOLLOWING | 488 | 62.09% | 22.13% | 5.70% |

The BTC result confirms that technical Breakout/Trend logic can exist
independently from altcoin selection overlays. It does not imply BTC should be
traded by the altcoin Spot BS.

FAST technical rules remain too permissive for a strong benchmark-positive
control, and Momentum still requires a dedicated benchmark-neutral definition.

## Origin Strategy lineage

SGT-2 freezes each current full-Matrix MATCH_START before Discovery and keeps
that origin valid only through its own lane horizon.

Lineage selection is causal:

- same symbol;
- origin time <= READY time;
- READY time <= origin time + origin lane horizon;
- no future outcome is used;
- all valid origins are preserved;
- no single owner is forced.

H6 results:

- H6 anchors = 323
- H6 Pullback anchors = 301
- anchors with an expansion origin = 175
- Pullback anchors with a valid Breakout/Momentum/Trend origin = 153
- Pullback relabel share = **50.83%**

Expansion origin cell counts among those relabeled Pullbacks:

- FAST_BREAKOUT = 22
- FAST_MOMENTUM = 8
- MEDIUM_BREAKOUT = 65
- MEDIUM_MOMENTUM = 41
- MEDIUM_TREND_FOLLOWING = 63
- SWING_BREAKOUT = 145
- SWING_MOMENTUM = 102
- SWING_TREND_FOLLOWING = 144

These counts overlap because origin lineage is deliberately multi-label.

## PEPE 2024-04-19 re-confirmation

The H6 PEPE anchor at 12:59 UTC was:

- entry-state lane = FAST
- entry-state strategy = PULLBACK
- entry-state profile = PULLBACK_EXPANSION

SGT-2 preserved valid origin expansion matches:

- MEDIUM_BREAKOUT
- MEDIUM_TREND_FOLLOWING
- SWING_BREAKOUT
- SWING_MOMENTUM
- SWING_TREND_FOLLOWING

Therefore the historical PULLBACK label is an entry-state description for this
case, not a complete description of the setup origin.

## Architecture conclusion

The data supports this separation:

Market Regime
-> technical origin Strategy
-> selection overlays (RS/BTC/USDT.D/flow/liquidity)
-> setup lifecycle
-> entry state / retest
-> plan

Required fields for the next shadow contract:

- origin_strategy_matches[]
- origin_strategy_first_seen_at
- origin_strategy_valid_until
- origin_pattern_snapshot
- selection_overlays.relative_strength_vs_btc
- selection_overlays.flow
- selection_overlays.market_regime
- entry_state_strategy
- entry_state_observed_at

A later Pullback/retest may refine execution but must not overwrite the origin
Breakout/Momentum/Trend lineage.

## Next action

**SGT-3 Forward Origin Strategy Shadow**

Run the split contract against the current broad pre-admission Spot discovery
inputs, including Fresh Rotation candidate pool and Early Spot Expansion, with
no decision authority.

Goals:

1. verify the same lineage behavior on live forward data;
2. measure how often an origin expansion appears before Fresh Rotation READY
   admission;
3. preserve exact point-in-time origin evidence;
4. keep RS-vs-BTC as a selection overlay;
5. do not change current production Strategy/Profile authority.

After the forward shadow is stable, repeat the historical test on Phase-B 40
before any production promotion.

## Safety

DECISION_AUTHORITY=NONE

EXECUTION_EFFECT=NONE

PRODUCTION_MUTATION=false

STRATEGY_MUTATION=false

READY_MUTATION=false

PAPER_MUTATION=false

TELEGRAM_MUTATION=false

BE_MUTATION=false

LIVE_ORDER_CHANGE=false

No service restart or production deployment is required.

## Provenance

Implementation Git SHA:
0f5543d467454d4b96aba368960115513ada4e14

Script SHA256:
fa32cd4490ce14453c9f454c48f46a53b475fc2d71eb90315bde1c4626a81cc9

Summary SHA256:
5e756a23e5e9f72aa35e703092c3e9d4572fb64f0663efbefef80acb906d500d

Pattern events SHA256:
7f004d264998a79c9b087122ecc15edaf3d9f4ba92bae80556ff0f821c493247

Full Matrix origin events SHA256:
c318eb25cab6c5e05fe68f9d7aa83c6b545de1bf43f58d659d7aada0ef92e7b3

H6 origin lineage SHA256:
0a48f5eb64e5cf726a07c7aca4f2505bf3be280d3c5eaa42e021af5e73f83c57
