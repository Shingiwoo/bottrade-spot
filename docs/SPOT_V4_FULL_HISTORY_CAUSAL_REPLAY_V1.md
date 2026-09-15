# SPOT V4 Full-History Causal Replay V1

**Status:** `RESEARCH EVIDENCE / PAPER-PROD DESIGN INPUT / NOT LIVE`

**Documentation impact:** `DOC_IMPACT=DOC_ONLY`

**Repository baseline reviewed:** `main@eb1fb83e82571c0fc09f50083be19283bface17e`

**Date:** 2026-09-15

**Parent research documents:**

- `docs/SPOT_V4_ENTRY_EXIT_RESEARCH_CONSOLIDATION_V1.md`
- `docs/SPOT_V4_LSK_MAJOR_MOVER_HTF_EXIT_RESEARCH_V1.md`
- `docs/SPOT_V4_CAUSAL_RISE_PROFILE_SELECTOR_VALIDATION_V1.md`

---

## 1. Purpose

Pengujian ini menjawab permintaan untuk menjalankan strategy entry/re-entry yang sudah dibekukan dalam riset sebelumnya terhadap seluruh historical runtime evidence yang tersedia, bukan terhadap strategy/signal generator runtime terbaru.

Tujuan utama:

```text
apakah edge yang terlihat pada frozen Sep-04..Sep-13 cohort
masih terlihat ketika periode diperluas kembali ke awal runtime evidence Aug-13?
```

Test tidak mengubah runtime, canonical READY, Telegram, PAPER execution, BE, atau Live.

---

## 2. Strategy contract yang dibekukan

### Initial

```text
15M bullish structural shift / CHoCH
→ meaningful causal LH ditembus
→ latest confirmed 15M low = HL
→ 1H tidak hard-bear
→ structural risk <= 4%
→ entry pada closed trigger
→ structural 15M SL
```

### Continuation

```text
15M owner bullish
→ causal 5M HH
→ pullback membentuk HL
→ retracement .382-.618
→ 5M close break prior HH
→ latest 15M high = HH
→ 1H tidak hard-bear
→ structural risk <= 4%
→ entry
→ structural .618-boundary SL
```

### Re-entry

```text
baseline SL
→ sweep pre-existing structural liquidity
→ reclaim
→ 15M acceptance
→ meaningful BOS
→ retest
→ causal 5M LH + break
→ fresh generation / fresh plan
```

Frozen qualifier:

```text
risk >= 1%
retest -> entry <= 120m
risk <= 4%
```

No current runtime strategy, Strategy Matrix output, or later signal-entry mutation is used to create these entries.

---

## 3. Exit benchmark contract

Empat allocation lama dibandingkan dengan entry yang identik:

```text
TP1_100    = 100% close at +4%
60_20_20   = 60% at +4%, 20% at +8%, 20% runner
50_20_30   = 50% at +4%, 20% at +8%, 30% runner
30_30_40   = 30% at +4%, 30% at +8%, 40% runner
```

Benchmark runner:

```text
after TP2 +8%
→ runner floor moves to entry / BE
→ remainder closes at 24h if still alive
```

Same-candle TP/SL ambiguity tetap conservative: stop diasumsikan terjadi lebih dahulu.

Hybrid yang diuji:

```text
BASELINE INITIAL/CONTINUATION = 30/30/40
QUALIFIED RE-ENTRY            = 100% TP1
```

Profile-specific 1H major-mover routing tidak digunakan karena `SPOT_V4_CAUSAL_RISE_PROFILE_SELECTOR_VALIDATION_V1` membuktikan current Rise Profile belum valid sebagai hard 5M-vs-1H router.

---

## 4. Important methodology correction: future universe membership leakage

Percobaan pertama full-period monolithic menemukan 8,193 baseline candidates, tetapi hasil tersebut **tidak dipakai sebagai final evidence**.

Root cause:

```text
symbol muncul di runtime event pada tanggal lebih akhir
→ symbol masuk ke full-period symbol set
→ replay dapat menghasilkan candidate pada tanggal sebelum runtime pertama kali melihat symbol itu
```

Itu bukan future-price leakage, tetapi tetap merupakan **future universe membership leakage**.

Final replay memperbaikinya:

```text
same event-derived shard universe as prior replay
+
NO candidate before symbol first runtime event timestamp
```

Historical period juga dipecah menjadi non-overlapping shards agar symbol universe dan market availability tidak dibackfill dari akhir bulan ke awal bulan.

Final evidence di dokumen ini hanya berasal dari corrected causal-sharded replay.

---

## 5. Final evaluation window

Available runtime event history:

```text
first runtime event ≈ 2026-08-13 08:20 UTC
latest evidence used for market fetch = 2026-09-15 03:10 UTC
mature entry cutoff = 2026-09-14 03:10 UTC
```

Entry sesudah mature cutoff tidak dinilai karena belum mempunyai full 24h forward horizon.

Corrected shards:

| Cohort | Entry window / mature cutoff |
|---|---|
| A | Aug-13 08:20 UTC -> Aug-21 00:00 UTC |
| B | Aug-21 00:00 -> Aug-28 00:00 UTC |
| C | Aug-28 00:00 -> Sep-04 00:00 UTC |
| D | Sep-04 00:00 -> Sep-10 00:00 UTC |
| E | Sep-10 00:00 -> Sep-14 03:10 UTC |

Every shard had `fetch_ok == symbols`.

---

## 6. Full-history raw outcome

Corrected causal replay produced:

```text
BASELINE TOTAL = 3,465
TP1 first      =   997
SL first       = 2,300
UNRESOLVED     =   167
AMBIGUOUS      =     1
DECISIVE TP1 RATE = 30.24%
```

By entry type:

```text
INITIAL
n       = 1,338
tp1     =   354
sl      =   887
unres   =    97
decisive TP1 rate = 28.53%

CONTINUATION
n       = 2,127
tp1     =   643
sl      = 1,413
unres   =    70
amb     =     1
decisive TP1 rate = 31.27%
```

Continuation remains stronger than Initial on the larger historical window.

---

## 7. Baseline realized P&L across all 3,465 entries

Equal-notional normalized results:

| Exit | Net pct-points | PF | Expectancy / trade | 10bps/side fee sensitivity |
|---|---:|---:|---:|---:|
| TP1 100% | +646.368 | 1.183 | +0.1865% | **-46.632** |
| 60/20/20 | +967.453 | 1.274 | +0.2792% | +274.453 |
| 50/20/30 | +1,034.251 | 1.293 | +0.2985% | +341.251 |
| **30/30/40** | **+1,194.793** | **1.331** | **+0.3448%** | **+501.793** |

Interpretation:

```text
full TP1 remains gross-positive
BUT its edge is too thin to survive 10bps/side sensitivity

runner-enabled policies improve expectancy
30/30/40 remains the best of the four frozen benchmark allocations
```

Simple `$300 equal-notional` scaling is shown only as edge illustration, not account equity simulation:

```text
30/30/40 gross        ≈ +$3,584.38
30/30/40 fee-sensitive≈ +$1,505.38
```

It is not a claim that a $600 account could actually execute all 3,465 attempts; concurrency/capital lock are not modeled here.

---

## 8. Initial vs Continuation under 30/30/40

### INITIAL

```text
n              = 1,338
net            = +328.996 pct-points
PF             = 1.241
expectancy     = +0.2459% / trade
fee-sensitive  = +61.396 pct-points
```

### CONTINUATION

```text
n              = 2,127
net            = +865.797 pct-points
PF             = 1.386
expectancy     = +0.4071% / trade
fee-sensitive  = +440.397 pct-points
```

Continuation contributes most of the durable edge.

For comparison, `TP1_100` on Initial becomes fee-negative:

```text
INITIAL TP1_100 fee-sensitive = -85.126 pct-points
```

while Continuation remains only slightly positive:

```text
CONT TP1_100 fee-sensitive = +38.494 pct-points
```

The larger replay therefore reinforces that runner capture is economically material, not merely cosmetic.

---

## 9. Re-entry result on larger history

Qualified frozen re-entry:

```text
n       = 98
tp1     = 34
sl      = 53
unres   = 11
decisive TP1 rate = 39.08%
```

With full TP1 exit:

```text
net            = +37.470 pct-points
PF             = 1.353
expectancy     = +0.3823% / re-entry
fee-sensitive  = +17.870 pct-points
```

So re-entry remains positive directionally, but its edge is **far smaller** than the earlier 24-trade sample.

Earlier small-sample result (`24` qualified re-entry, very high PF) must therefore be treated as optimistic/small-sample evidence rather than production expectation.

### HL15 subset does not reproduce the earlier exceptional result

Full-history HL15 subset:

```text
n       = 38
positive= 13
negative= 25
net     = +6.806 pct-points
PF      = 1.171
fee-sensitive net = -0.794 pct-points
```

Therefore:

```text
HL15 location alone
!= validated production priority rule
```

The previous tiny 6/0 or near-perfect HL15 observations must not be hard-coded.

---

## 10. Profile-specific hybrid benchmark

Current evidence-based benchmark without invalid future selector:

```text
INITIAL/CONTINUATION = 30/30/40
QUALIFIED RE-ENTRY   = FULL TP1
```

Combined result:

```text
attempts        = 3,563
positive        = 1,042
negative        = 2,517
flat            = 4

gross profit    = +4,947.373 pct-points
gross loss      = -3,715.110 pct-points
NET             = +1,232.262 pct-points
PF              = 1.332
expectancy      = +0.3458% / attempt
fee-sensitive   = +519.662 pct-points
```

Simple `$300 equal-notional` illustration:

```text
gross            ≈ +$3,696.79
10bps/side sens.  ≈ +$1,558.99
```

Again, this is not capital-constrained account growth.

---

## 11. Regime stability is the main warning

Results are not uniform across time.

| Cohort | Baseline N | TP1 decisive | 30/30/40 net | 30/30/40 fee sens. | Hybrid fee sens. |
|---|---:|---:|---:|---:|---:|
| Aug-13..20 | 830 | 36.03% | +1,051.347 | **+885.347** | **+892.658** |
| Aug-21..27 | 885 | 32.91% | +162.212 | **-14.788** | **-30.705** |
| Aug-28..Sep-03 | 687 | 25.73% | **-39.699** | **-177.099** | **-176.170** |
| Sep-04..09 | 557 | 28.17% | +118.143 | +6.743 | +13.130 |
| Sep-10..14 | 506 | 24.19% | **-97.210** | **-198.410** | **-179.251** |

Critical interpretation:

```text
overall result is positive
BUT most profit originates in Aug-13..20
```

After fee sensitivity, three of five shards are negative and one is only slightly positive.

Therefore this replay does **not** justify claiming a stable universal production edge.

It does justify that the documented entry architecture contains useful edge in some regimes, especially continuation, while still requiring setup-quality / regime-quality filtering before PAPER PROD replacement.

---

## 12. Stop-first continuation evidence remains material

Across the corrected history:

```text
peak >= +10% within 24h = 708 baseline attempts
peak >= +20%            = 191
peak >= +50%            = 16

SL-first but later peak >= +4%  = 682
SL-first but later peak >= +10% = 242
SL-first but later peak >= +20% = 60
```

This strongly reinforces the generation/lineage conclusion:

```text
one stop
!= automatic thesis death
```

But re-entry cannot simply be universal, because the full-history qualified re-entry edge is positive but modest.

---

## 13. What is supported after full-history replay

Supported directionally:

```text
15M structure ownership + 5M execution remains preferable to waiting on 1H by default.
CONTINUATION is stronger than INITIAL.
Runner-enabled exits outperform full TP1 on the larger history.
30/30/40 is the strongest of the four frozen benchmark allocations.
Qualified re-entry can add positive expectancy, but much less than the small Sep sample implied.
Stop-first does not automatically invalidate the lineage.
```

Not supported as hard rules:

```text
FULL_TP1 as universal exit
HL15-only re-entry priority
current Rise Profile as direct 1H major-mover router
one universal regime-independent entry admission rule
claiming the aggregate +0.3458% attempt expectancy as stable production expectancy
```

---

## 14. Implication for PAPER PROD implementation

The target entry architecture remains valid as an implementation candidate, but this full-history test adds a mandatory requirement before cutover:

```text
STRUCTURE VALID
→ SETUP / REGIME QUALITY
→ ENTRY QUALITY
→ READY
```

The successor must not promote every structurally valid Initial/Continuation setup equally.

The next implementation/audit work must identify existing owners for:

```text
regime / setup-quality evidence
entry quality
market quality
freshness / anti-chase
strategy/mode context
```

and integrate the smallest possible causal quality gate rather than adding a parallel signal engine.

For exit:

```text
30/30/40 = strongest historical benchmark
NOT automatically final universal production policy
```

Major-mover 1H breathing remains a separate valid mechanics hypothesis whose causal selector is still unresolved.

---

## 15. Reproducibility

Final aggregate artifact:

```text
/mnt/spot/ext/replay/realized_pnl_full_history_causal_v1/combined_causal_sharded_v1.json
SHA256=c03f975df304dbc18894fd84ec99d52f5a6d395e31cfd7d0599810d42983341c
```

Representative causal shard source hash:

```text
/mnt/spot/ext/tmp/causal_cohort_A_aug13_aug20.py
SHA256=a1027ab8da61465eb53cfec9be4f41567ef1e73d4bb51dd8f7005f8dc84a0f78
```

Aggregate script:

```text
/mnt/spot/ext/tmp/aggregate_full_history_causal_v1.py
SHA256=f9c4fe1676e33ce230e5b74584d391d63f8ec11fcd07a58d4d36dc3a0bc36b9c
```

Research artifacts are external evidence and do not mutate the frozen runtime.

---

## 16. Safety declaration

```text
DOC_IMPACT=DOC_ONLY
STRATEGY_CHANGE=NO
READY_POLICY_CHANGE=NO
ENTRY_BEHAVIOR_CHANGE=NO
EXIT_BEHAVIOR_CHANGE=NO
PAPER_EXECUTION_CHANGE=NO
BE_CHANGE=NO
TELEGRAM_CHANGE=NO
COHORT_RESET=NO
RUNTIME_CHANGE=NO
LIVE_ORDER_CHANGE=NO
```

This result is an implementation-design input, not a Live authorization.