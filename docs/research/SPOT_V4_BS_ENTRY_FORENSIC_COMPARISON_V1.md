# Spot V4 BS Entry Forensic Comparison V1

Status: **RESEARCH EVIDENCE ONLY — NO STRATEGY/RUNTIME MUTATION**

Frozen comparison window: **2026-09-21 05:20:46 WIB → 2026-09-22 06:30:48 WIB**  
Frozen snapshot: **2026-09-22 07:09:32 WIB**

This report compares three independent Spot V4 evidence planes over the same decision window:

- Fresh Rotation Top-10 → BS Signal DEV
- Pure BS Paper
- Pure BS Strategy Owner Native Shadow

The analysis is descriptive. It must not be used as direct promotion evidence on the same cohort.

## 1. Frozen inventory

| Cohort | Signal artifacts | Unique entry episodes | Unique symbols |
|---|---:|---:|---:|
| Fresh Rotation → BS DEV | 96 | 96 | 56 |
| Pure BS Paper | 70 | 66 | 44 |
| Pure BS Native Shadow | 75 | 32 | 31 |

The Shadow plane has 75 research signal artifacts but only 32 unique entry episodes because multiple owner cells can point to the same symbol/time/entry.

## 2. Normalized market outcome

All normalized outcomes use Binance Spot closed 5m candles beginning from the next causal 5m open after the decision timestamp.

| Metric | DEV | Paper | Shadow |
|---|---:|---:|---:|
| +4% within 1h | 2.11% | 15.15% | 18.75% |
| +4% within 4h | 24.14% | 26.15% | 25.93% |
| +4% within 8h | 38.96% | 47.62% | 39.13% |
| +4% within 12h | 56.86% | 66.67% | 60.00% |
| +4% by frozen snapshot | 43.75% | 59.09% | 46.88% |
| +8% by frozen snapshot | 22.92% | 24.24% | 21.88% |
| +12% by frozen snapshot | 12.50% | 10.61% | 15.62% |
| +20% by frozen snapshot | 3.12% | 0.00% | 9.38% |
| Median MFE | +3.021% | +4.613% | +3.139% |
| Median MAE | -1.232% | -2.759% | -2.088% |
| Median time to +4%, winners only | 193 min | 288 min | 99 min |

Interpretation boundaries:

- DEV has the cleanest adverse excursion distribution.
- Paper has the broadest +4% coverage over longer horizons, but with materially larger MAE.
- Native Shadow has the fastest successful +4% timing and several large movers, but it has no canonical SL/TP lifecycle and remains research-only.

## 3. Native DEV/Paper TP conversion

Fresh Rotation DEV native plan:

- TP1+ = 23 / 96
- TP2+ = 13 / 96
- TP3+ = 8 / 96
- TP4+ = 5 / 96
- TP5+ = 2 / 96
- TP6+ = 1 / 96
- TP7+ = 1 / 96
- median native risk ≈ 0.888%
- median TP1 return ≈ +4.017%

Pure BS Paper native artifacts:

- TP1+ = 14 / 70 artifacts
- TP2+ = 5 / 70
- TP3+ = 3 / 70
- median native risk ≈ 1.296%
- median TP1 return ≈ +4.009%

On unique Paper entry episodes, 39/66 later produced at least +4%, while only 12/66 reached native TP1 in the frozen native-plan view. This is evidence of conversion/invalidation loss, not proof that all such trades should have stayed open.

## 4. Forensic classification contract

- **GOOD_PLAN_NATIVE_TP1** — native DEV/Paper plan reached TP1 or higher.
- **GOOD_ENTRY_BAD_SL** — native SL occurred before TP1, market later reached +4%, drawdown before the first +4% was <=2%, and native risk was <=2%.
- **VALID_SETUP_WRONG_GENERATION** — SL occurred before TP1 and market later reached +4%, but the original generation required >2% pre-+4 drawdown or otherwise failed the clean-entry band.
- **TRUE_BAD_SETUP_CANDIDATE** — complete 12h evidence, failed +4%, MFE <3%, MAE <=-3%. This is not a permanent symbol blacklist.
- **NO_EDGE_STALLED** — complete 12h evidence, failed +4%, MFE <3%, without deep <=-3% adverse move.
- **NEAR_MISS_3_TO_4** — complete 12h evidence, MFE >=3% but <4%.
- **PROVISIONAL_INCOMPLETE** — no +4% yet and 12h horizon incomplete.
- Shadow winners use **GOOD_DISCOVERY_CLEAN_ENTRY** when pre-+4 MAE <=2%, otherwise **GOOD_DISCOVERY_POOR_ENTRY**.
- **late_chase_candidate** is an independent flag: an earlier same-symbol episode had already reached +4% before this entry, and the new entry was >=3% more expensive.

## 5. Classification results

### Fresh Rotation → BS DEV

| Class | Count |
|---|---:|
| GOOD_PLAN_NATIVE_TP1 | 23 |
| GOOD_ENTRY_BAD_SL | 13 |
| VALID_SETUP_WRONG_GENERATION | 6 |
| TRUE_BAD_SETUP_CANDIDATE | 3 |
| NO_EDGE_STALLED | 13 |
| NEAR_MISS_3_TO_4 | 4 |
| PROVISIONAL_INCOMPLETE | 34 |

Independent late-chase candidates: **7**.

Strong bad-SL examples include SEI, XPL, EGLD, TST, FLOW, CVX and GRAM.

Strict true-bad candidates on currently mature evidence: **OG, TRUMP, USTC**. These remain candidate labels only; no blacklist is implied.

### Pure BS Paper

| Class | Count |
|---|---:|
| GOOD_PLAN_NATIVE_TP1 | 12 |
| GOOD_ENTRY_BAD_SL | 11 |
| VALID_SETUP_WRONG_GENERATION | 17 |
| TRUE_BAD_SETUP_CANDIDATE | 9 |
| NO_EDGE_STALLED | 2 |
| NEAR_MISS_3_TO_4 | 4 |
| PROVISIONAL_INCOMPLETE | 11 |

Independent late-chase candidates: **10**.

Paper's main weakness is not absence of movers; it is conversion quality. Several failed native plans later moved materially, including KMNO, EPIC, SAGA, FTT, SUI and ZAMA.

### Pure BS Native Shadow

| Class | Count |
|---|---:|
| GOOD_DISCOVERY_CLEAN_ENTRY | 12 |
| GOOD_DISCOVERY_POOR_ENTRY | 3 |
| TRUE_BAD_SETUP_CANDIDATE | 3 |
| NO_EDGE_STALLED | 4 |
| NEAR_MISS_3_TO_4 | 1 |
| PROVISIONAL_INCOMPLETE | 9 |

Independent late-chase candidates: **4**.

The 12 clean Shadow winners include AR, BAND, CETUS, COOKIE, EPIC, KMNO, ONE, SKL, SYN, WCT, XNO and ZIL.

## 6. SL-first then recovery evidence

Across DEV and Paper, **47** unique entry episodes hit native invalidation before TP1 and later reached at least +4%.

Pre-+4 excursion:

- median pre-+4 MAE = **1.8959%**
- 24/47 remained within **2%** adverse excursion before +4%
- 39/47 remained within **3%**
- only 8/47 required >3% drawdown before recovery
- median native risk among these episodes = **0.9471%**

This separates two failure modes:

1. **Micro-invalidation / bad SL geometry** — market invalidated the native plan but remained within a relatively small absolute drawdown before expanding.
2. **Wrong generation / early entry** — market eventually expanded, but only after a materially deeper reset.

The distinction must be preserved. Widening every SL would mix these failure modes and is not supported by this cohort.

## 7. DEV generation / re-arm evidence

For generation >1:

- REARM_NO_4PCT_EDGE = 8
- REARM_MOVER_PLAN_FAILED = 3
- REARM_NATIVE_SUCCESS = 1

Examples:

- **SEI**: G1 invalid, G2 invalid, G3 reached native TP4. G1/G2 still belonged to a real mover and had relatively small pre-+4 excursion.
- **EGLD**: multiple invalidated generations still preceded +4/+8 movement; later lower entry reached TP7.
- **BICO**: early generation later produced meaningful MFE, but later higher re-entries became weak/chase-like.
- **1000SATS / SAND / GIGGLE**: repeated generations did not produce a +4% edge in the frozen evidence.

Therefore the data does **not** support a blanket ban on generation 2+. It supports fresh structural requalification plus anti-chase checks before re-arm.

## 8. Direct cross-pipeline examples

### DUSK

- DEV entry: 0.0772; MFE +16.32%; MAE -0.65%
- Paper entry: 0.0841; MFE +6.78%; MAE -3.80%
- Paper entry was about 8.94% more expensive.

### SEI

- DEV entry: 0.05308; MFE +21.72%; MAE -0.45%
- Paper entry: 0.05843; MFE +10.58%; MAE -1.42%
- Paper entry was about 10.08% more expensive.

### SYN

- Shadow entry: 0.22594; MFE +21.01%; pre-+4 MAE about -0.59%
- Paper entry: 0.26478; MFE +2.15%; MAE -7.77%
- Shadow entered about 14.67% lower.

### ONE

- Shadow entry: 0.004205; MFE +23.45%
- Paper entry: 0.004328; MFE +2.40%
- Shadow triggered roughly 7h43m earlier.

These examples support keeping discovery source and entry-timing authority as separate dimensions.

## 9. Architecture implication for the next experiment

The evidence supports testing, not promoting, the following separation:

```text
DISCOVERY
├─ Pure BS opportunity universe
└─ Fresh Rotation opportunity universe
        ↓
UNIFIED OPPORTUNITY
        ↓
STRATEGY / PROFILE
        ↓
15M CAUSAL STRUCTURE
        ↓
5M NATIVE TRIGGER
        ↓
ENTRY GEOMETRY
        ↓
STRUCTURAL INVALIDATION
        ↓
FINAL BS QUALIFICATION
```

Fresh Rotation appears useful for breadth and earlier rotation discovery. Native Shadow contributes useful timing information. Paper demonstrates broad opportunity coverage but also larger adverse excursion and conversion loss.

No rule is promoted by this document.

## 10. Frozen evidence provenance

VPS evidence root:

```text
/home/market-intelligence-research/bs_signal_window_inventory_v1/
window_20260920T222046Z_20260921T233048Z/
```

Key frozen files:

- `dev_signal_96.jsonl`
- `pure_bs_paper.jsonl`
- `pure_bs_shadow_native.jsonl`
- `comparison_signal_artifacts.csv`
- `comparison_entry_episodes.csv`
- `direct_overlap_pairs.csv`
- `normalized_outcomes.jsonl`
- `sl_then_recovery_pre4_forensics.json`
- `forensic_classification_194.csv`
- `forensic_summary.json`
- `FORENSIC_REPORT.md`

Important hashes:

- DEV 96 frozen JSONL: `d193d13017219574577fb37777b69e2aa77ff9423b52a810c3270a178dacce4d`
- Pure BS Paper JSONL: `32e358b81265f55c178fb53b8b16bfc3fbee1e3bc452113da9bf61e445d5e94d`
- Pure BS Native Shadow JSONL: `3e64c4b6972598bb43a0fe380059a65f16438062e9e1313829fa48c7758482bf`
- Normalized outcomes: `8ef9ff80c8ced38ebd42abe9b1d026054b57c4ff98a95b268e8bf56b2737c336`
- SL→recovery pre-+4 forensic: `729598a154dedd924694cb6f0078fda666c8f4536e5d9a99e33a7ea8eb5621de`
- 194-entry forensic classification CSV: `cfe628c652bb084fe610c7a2a1e391c853564b54bd4d847632b06baf7f89d813`

## 11. Promotion boundary

This report is evidence collection only.

It does **not** change:

- canonical READY authority
- strategy matrix promotion state
- entry policy
- invalidation policy
- target policy
- Telegram canonical signal behavior
- BE handoff
- live trading

Any candidate rule derived from this cohort must be frozen first and validated on a chronological holdout or new forward cohort.
