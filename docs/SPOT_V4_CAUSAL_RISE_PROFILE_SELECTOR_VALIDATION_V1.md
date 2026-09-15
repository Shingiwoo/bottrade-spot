# SPOT V4 Causal Rise Profile Selector Validation V1

**Status:** `RESEARCH EVIDENCE / ROUTING NOT YET PROMOTABLE / PAPER IMPLEMENTATION BLOCKED ON SELECTOR`

**Documentation impact:** `DOC_IMPACT=DOC_ONLY`

**Repository baseline reviewed:** `main@f534ddda2dc8430476cab8858facc5736e6b4324`

**Date:** 2026-09-15

**Parent research documents:**

- `docs/SPOT_V4_ENTRY_EXIT_RESEARCH_CONSOLIDATION_V1.md`
- `docs/SPOT_V4_LSK_MAJOR_MOVER_HTF_EXIT_RESEARCH_V1.md`

---

## 1. Purpose

Dokumen ini mencatat pengujian yang diwajibkan setelah extended LSK replay menunjukkan bahwa runner untuk delayed/major mover membutuhkan HTF breathing room.

Hipotesis yang diuji:

```text
TP1 / TP2
      ↓
Rise Profile menunjukkan
DELAYED / MAJOR MOVER
      ↓
runner tetap diberi HTF breathing room
      ↓
5M break bukan automatic hard exit
      ↓
1H structural invalidation / 1H structural trailing
      ↓
exit
```

Exit mechanics 1H sendiri sebelumnya sudah menunjukkan hasil directionally positif pada outcome-evaluation major-mover cohort, khususnya LSK.

Pengujian di dokumen ini menjawab blocker yang belum diuji:

> Apakah Rise Profile yang ada sekarang dapat **secara causal, pada waktu keputusan**, memilih coin mana yang layak menerima `MAJOR_MOVER_1H_STRUCTURAL_RUNNER_V1` tanpa melihat outcome masa depan?

Jawaban V1: **belum**.

Existing Rise Profile berguna sebagai taxonomy/observability, tetapi pada frozen TP2 cohort ia belum mempunyai precision/recall yang cukup untuk menjadi hard router antara normal 5M runner dan major-mover 1H runner.

---

## 2. Ownership tetap: BS menentukan exit intent, BE hanya mengeksekusi

Tidak ada perubahan ownership.

```text
BOTTRADE-SPOT (BS)
  → menentukan opportunity
  → strategy / mode / entry archetype
  → entry + structural SL + TP geometry
  → Rise Profile / runner horizon intent
  → complete EXIT PROFILE

BOTTRADE-EXECUTE (BE)
  → menerima plan BS
  → mengeksekusi partial close
  → mengeksekusi BE / stop ratchet / trailing
  → tidak mengubah thesis atau memilih profile sendiri
```

Karena selector V1 belum valid, BE **tidak boleh** menerima contract seperti:

```text
if primary_profile in {DELAYED_IGNITION, MAJOR_MOVER_CANDIDATE}:
    use 1H runner
```

sebagai policy final.

---

## 3. Frozen test contract

Pengujian tetap memakai dataset exit lama dan tidak melakukan signal generation baru.

Source TP2 cases:

```text
/mnt/spot/ext/replay/post_tp1_frozen_v1/
  structural_runner_after_tp2_v1.json
```

Frozen source lineage:

```text
902 baseline entries
+ 24 qualified re-entry
```

Hanya trade yang sudah mencapai TP2 yang relevan untuk runner-routing test ini:

```text
TP2 cases = 167
baseline  = 159
re-entry  = 8
symbols   = 111
```

Mutation contract:

```text
NEW SIGNAL GENERATION = NO
ENTRY STRATEGY CHANGE = NO
ENTRY TIMESTAMP CHANGE = NO
ENTRY PRICE CHANGE = NO
STRUCTURAL SL CHANGE = NO
READY MUTATION = NO
PAPER PROD MUTATION = NO
TELEGRAM MUTATION = NO
BE MUTATION = NO
LIVE ORDER MUTATION = NO
```

---

## 4. Causal feature reconstruction

Rise Profile tidak diberi outcome field.

Untuk setiap frozen TP2 case, market facts direkonstruksi pada dua timestamp:

```text
A. ENTRY timestamp
B. TP2 first-hit closed 5M timestamp
```

Semua fakta memakai Binance Spot closed candles yang tersedia sampai timestamp keputusan tersebut.

Feature semantics mengikuti `SPOT_V4_PERSISTENT_OPPORTUNITY_ENTRY_FORWARD_SHADOW_V1_2`:

```text
5M / 15M closed candles
EMA13
strict EMA hold
latest 5M low > previous 5M low
price distance to EMA13
price vs max high last 12 closed 5M bars
price vs max high last 48 closed 5M bars
15M return = 3 x closed 5M
1H return  = 12 x closed 5M
4H return  = 48 x closed 5M
relative strength = coin return - BTC return on same horizon
```

`fill_move_pct` direkonstruksi sebagai `0.0`, sesuai market-facts observer semantics V1.2. Frozen entry rows tidak memiliki original Early Entry checkpoint object, sehingga original detection-fill move tidak dapat direkonstruksi secara exact.

USDT.D field tidak tersedia pada frozen rows. Field tersebut bukan hard eligibility rule pada current Rise Profile classifier yang diuji.

Current profile classifier yang digunakan:

```text
SPOT_V4_RISE_PROFILE_SHADOW_V3
```

Classifier tetap memakai only point-in-time facts; future outcome hanya dipakai setelah classification untuk evaluation.

---

## 5. Reproducibility hashes

Research result:

```text
4eec0b24fa503a930c51787a295e28ce7aed643d89855cd195be206c5dcab2f9
/mnt/spot/ext/replay/post_tp1_frozen_v1/causal_rise_profile_selector_v1.json
```

Classifier/source hashes:

```text
59638db6bb45147c4739072d588c45b4f104547defea26d6d8c49cd18724b4f6
rise_profile_shadow.py

9a7ab7358e7f3fd65b0fd88fd4b8a605bfaa3dd3e80a8ff6b2f048cbc095b9d6
rise_profile_shadow_v2.py

0f531a4feaec893ee36a3d61c264422aeafb9d593ac27fbb9b589aabe68e7527
rise_profile_shadow_v3.py

97aca32c378ae3f08fb18434fc63998e7fdf766d099f2a0b7fe9915be80b5a77
spot_v4_persistent_opportunity_entry_forward_shadow_v12.py
```

Binance fetch errors:

```text
0
```

Feature-reconstruction errors:

```text
0
```

All 167 TP2 cases were classified.

---

## 6. 120h outcome evaluation

Outcome horizon diperpanjang menjadi 120 jam dari frozen entry agar delayed expansion tidak terpotong oleh horizon 24h/72h.

Dari 167 TP2 cases:

```text
reached +50% within 120h = 16
reached +100%            = 6
reached +200%            = 4

+50 first hit >24h after entry = 11
+50 first hit >24h after TP2   = 6
```

Base rate +50 pada TP2-selected cohort:

```text
16 / 167 = 9.58%
```

Base rate ini penting: selector harus menghasilkan enrichment yang jelas di atas 9.58%, bukan sekadar memilih banyak kasus.

---

## 7. Rise Profile distribution pada ENTRY

Primary profile saat frozen entry:

| Profile | N | +50 | +50 rate | delayed +50 from entry | delayed rate |
|---|---:|---:|---:|---:|---:|
| CONTINUATION_TREND | 10 | 0 | 0.00% | 0 | 0.00% |
| FAST_EXPLOSIVE | 11 | 1 | 9.09% | 1 | 9.09% |
| MAJOR_MOVER_CANDIDATE | 18 | 2 | 11.11% | 1 | 5.56% |
| NO_EDGE_UNCLASSIFIED | 30 | 1 | 3.33% | 0 | 0.00% |
| PULLBACK_EXPANSION | 66 | 10 | **15.15%** | 7 | **10.61%** |
| SWING_EXPANSION | 32 | 2 | 6.25% | 2 | 6.25% |

Important observation:

```text
MAJOR_MOVER_CANDIDATE at entry
```

hanya sedikit lebih tinggi dari base rate untuk +50 (`11.11%` vs `9.58%`) dan recall-nya rendah.

Ironisnya, `PULLBACK_EXPANSION` memiliki hit-rate +50 tertinggi di antara profile dengan sample yang cukup besar pada cohort ini.

Ini menunjukkan bahwa profile name belum boleh disamakan dengan realized future magnitude.

---

## 8. Rise Profile distribution pada TP2

Primary profile pada TP2 first-hit closed-candle timestamp:

| Profile | N | +50 | +50 rate | delayed +50 from entry | delayed rate |
|---|---:|---:|---:|---:|---:|
| CONTINUATION_TREND | 2 | 1 | 50.00% | 1 | 50.00% |
| FAST_EXPLOSIVE | 24 | 4 | **16.67%** | 4 | **16.67%** |
| MAJOR_MOVER_CANDIDATE | 81 | 5 | **6.17%** | 3 | **3.70%** |
| NO_EDGE_UNCLASSIFIED | 6 | 0 | 0.00% | 0 | 0.00% |
| PULLBACK_EXPANSION | 4 | 0 | 0.00% | 0 | 0.00% |
| SWING_EXPANSION | 50 | 6 | **12.00%** | 3 | 6.00% |

Critical finding:

```text
MAJOR_MOVER_CANDIDATE @ TP2
selected 81 / 167 cases
but only 5 reached +50
precision = 6.17%
```

Itu **lebih rendah daripada base rate 9.58%**.

Reason secara struktur cukup masuk akal: semua 167 kasus sudah preselected karena berhasil mencapai TP2 +8%. Pada state seperti ini, banyak coin mempunyai EMA persistence / 4H relative strength yang cukup tinggi untuk masuk profile `MAJOR_MOVER_CANDIDATE`, tetapi mayoritas tidak berkembang menjadi +50 mover.

Jadi current `MAJOR_MOVER_CANDIDATE` adalah taxonomy strength/persistence, bukan reliable post-TP2 magnitude predictor.

---

## 9. Strict selector test

Selector pertama mengikuti hypothesis secara literal:

```text
HTF_BREATHING if primary_profile in {
  DELAYED_IGNITION,
  MAJOR_MOVER_CANDIDATE
}
```

### ENTRY-time result

```text
selected       = 18
actual +50     = 16
true positive  = 2
false positive = 16
false negative = 14
precision      = 11.11%
recall         = 12.50%
```

Untuk delayed +50 (>24h from entry):

```text
selected       = 18
actual delayed = 11
true positive  = 1
precision      = 5.56%
recall         = 9.09%
```

### TP2-time result

```text
selected       = 81
actual +50     = 16
true positive  = 5
false positive = 76
false negative = 11
precision      = 6.17%
recall         = 31.25%
```

Untuk delayed +50:

```text
true positive = 3 / 11
precision     = 3.70%
recall        = 27.27%
```

Verdict:

```text
STRICT_DELAYED_OR_MAJOR
= FAIL AS HARD HTF ROUTER
```

---

## 10. DELAYED_IGNITION did not fire on this TP2 cohort

Reconstructed primary profile count:

```text
DELAYED_IGNITION @ ENTRY = 0
DELAYED_IGNITION @ TP2   = 0
```

Ini tidak berarti profile tersebut tidak berguna secara umum.

Namun untuk frozen TP2 cohort ini, V2/V3 classifier preservation hierarchy membuat rows yang sudah memenuhi profile V1 lain tetap mempertahankan profile tersebut. Dengan kata lain, `DELAYED_IGNITION` bukan longitudinal state yang mengatakan:

```text
"coin ini akan bergerak besar beberapa puluh jam lagi"
```

Ia adalah research classification tertentu untuk V1 `NO_EDGE_UNCLASSIFIED` rows yang memenuhi early-discovery conditions.

Karena itu `DELAYED_IGNITION` tidak dapat dipakai secara literal sebagai universal delayed-runner router.

---

## 11. Broad selector test

Selector lebih longgar:

```text
DELAYED_IGNITION
OR MAJOR_MOVER_CANDIDATE
OR SWING_EXPANSION
```

### ENTRY

```text
selected  = 50 / 167
+50 TP    = 4
precision = 8.00%
recall    = 25.00%
```

### TP2

```text
selected  = 131 / 167
+50 TP    = 11
precision = 8.40%
recall    = 68.75%
```

TP2 recall meningkat, tetapi selector memilih hampir 79% seluruh cohort dan precision tetap di bawah base rate.

Verdict:

```text
BROAD_PLUS_SWING
= TOO BROAD FOR PROFILE-SPECIFIC HTF ROUTING
```

Jika 131/167 trade diberi 1H breathing hanya karena broad profile, system pada praktiknya hampir kembali menjadi universal HTF runner.

---

## 12. LSK truth under causal classification

Dua frozen LSK generations sangat penting karena salah satu merupakan major-mover fixture paling ekstrem.

### LSK generation 1

```text
entry = 0.1104
entry profile = MAJOR_MOVER_CANDIDATE
TP2 profile   = FAST_EXPLOSIVE
first +50     ≈ 61.75h after entry
peak120       ≈ +1711.59%
```

Strict TP2 router akan **kehilangan** major-mover classification karena profile berubah menjadi `FAST_EXPLOSIVE` pada TP2.

### LSK generation 2

```text
entry = 0.1135
entry profile = SWING_EXPANSION
TP2 profile   = SWING_EXPANSION
first +50     ≈ 29.67h after entry
first +50     ≈ 22.58h after TP2
peak120       ≈ +1662.11%
```

Ini generation yang kemudian mencapai Binance Spot `$2.0000`.

Tetapi existing strict selector:

```text
DELAYED_IGNITION / MAJOR_MOVER_CANDIDATE
```

**tidak memilih LSK G2 baik di entry maupun TP2.**

Jadi hypothesis exit benar secara mechanics tetapi current profile router akan gagal pada fixture yang justru memicu hypothesis tersebut.

---

## 13. Transition analysis

Profile transition ENTRY -> TP2 juga diuji.

Beberapa transition dengan sample terbesar:

```text
PULLBACK_EXPANSION -> MAJOR_MOVER_CANDIDATE
n=32, +50=4, hit rate=12.5%

PULLBACK_EXPANSION -> SWING_EXPANSION
n=17, +50=3, hit rate=17.6%

PULLBACK_EXPANSION -> FAST_EXPLOSIVE
n=13, +50=2, hit rate=15.4%

NO_EDGE_UNCLASSIFIED -> MAJOR_MOVER_CANDIDATE
n=16, +50=0

SWING_EXPANSION -> MAJOR_MOVER_CANDIDATE
n=14, +50=0

MAJOR_MOVER_CANDIDATE -> MAJOR_MOVER_CANDIDATE
n=11, +50=1
```

Ada beberapa transition kecil dengan hit rate tinggi, tetapi sample terlalu kecil untuk dipromosikan dan akan menjadi same-cohort post-hoc overfit jika dipilih sekarang.

Tidak ada transition rule dengan coverage + precision yang cukup kuat untuk langsung menjadi production/PAPER router.

---

## 14. Static strength features also do not separate major movers cleanly

Median causal facts dibandingkan antara 16 future +50 movers dan 151 non-+50 cases.

Pada TP2:

```text
                   +50 movers      non +50
ema15 hold median       6              13
coin ret 4H median      6.11%           7.13%
RS 4H median            5.93 pp         7.01 pp
coin ret 1H median      3.99%           4.32%
RS 1H median            3.95 pp         4.27 pp
```

Future major movers tidak sekadar mempunyai stronger current momentum/RS.

Bahkan pada beberapa feature, non-major TP2 cases lebih ekstrem.

Kesimpulan:

```text
POST_TP2 MAJOR MOVER
!= highest current RS
!= longest EMA hold
!= strongest 1H/4H return snapshot
```

Major-mover routing membutuhkan **lifecycle / persistence / structure behavior**, bukan static snapshot strength saja.

---

## 15. Revised interpretation of the exit research

Yang sudah didukung:

```text
A. NORMAL CONTINUATION
   5M HL + subsequent bullish BOS structural trail
   masih merupakan useful normal-runner candidate.

B. TRUE DELAYED / MAJOR MOVER
   5M/15M trailing terlalu agresif.
   1H structural breathing / trailing jauh lebih sesuai.
```

Yang **belum** didukung:

```text
current Rise Profile primary label
→ directly chooses A versus B
```

Jadi jangan mencampur dua kesimpulan:

```text
EXIT MECHANICS = directionally supported
SELECTOR       = not yet supported
```

---

## 16. Runner state machine yang aman untuk penelitian berikutnya

Saat ini working architecture harus ditulis sebagai dua tahap terpisah.

```text
ENTRY
↓
TP1 +4%
→ partial realize
↓
TP2 +8%
→ partial realize
↓
runner protected at BE / existing safe floor
↓
POST_TP2 RUNNER HORIZON SELECTOR
(research pending)
↓
┌───────────────────────────────┐
│ NORMAL CONTINUATION           │
│ → 5M HL + BOS trail           │
└───────────────────────────────┘
              OR
┌───────────────────────────────┐
│ HTF EXPANSION / MAJOR RUNNER  │
│ → ignore 5M hard exit         │
│ → 1H structural breathing     │
│ → 1H HL+BOS ratchet           │
└───────────────────────────────┘
```

**The missing component is explicitly the selector.**

Current Rise Profile may be an input to that selector, but cannot be the only decision field.

---

## 17. Recommended next research: longitudinal post-TP2 selector

Next test should not invent another static label.

It should build a causal longitudinal state from information that becomes available from entry through TP2 and immediately after TP2.

Candidate evidence to evaluate, without hardcoding thresholds before replay:

```text
profile at entry
profile at TP1 / TP2
profile transition history
entry -> TP1 time
TP1 -> TP2 time
post-TP1 retrace depth
whether entry/BE is revisited
15M owner remains intact
1H structural state
new 15M / 1H HL
subsequent BOS
relative-strength persistence rather than one snapshot
volume / expansion persistence
market-quality persistence
```

Research contract:

```text
no future outcome in selector
closed candle only
point-in-time provenance
freeze rule on development cohort
validate on independent cohort
compare economic P&L, not only +50 classification
```

The selector should answer a narrower question:

> Setelah TP2, apakah runner ini masih normal continuation yang sebaiknya dikunci lewat 5M, atau mempunyai enough causal persistence untuk diberi 1H breathing room?

Suggested research name:

```text
POST_TP2_RUNNER_HORIZON_SELECTOR_V1
```

---

## 18. PAPER PROD implication

Do **not** implement the following as final logic:

```text
if rise_profile == MAJOR_MOVER_CANDIDATE:
    runner_owner = 1H
```

or:

```text
if rise_profile in {MAJOR_MOVER_CANDIDATE, SWING_EXPANSION}:
    runner_owner = 1H
```

The first has poor recall/precision; the second is too broad.

For PAPER PROD, entry-strategy replacement work can proceed after structural audit as previously planned, but **profile-specific HTF runner routing must remain gated** until `POST_TP2_RUNNER_HORIZON_SELECTOR_V1` is validated.

The exit contract should therefore be implemented in modular form so BS can later emit either:

```text
NORMAL_CONTINUATION_5M_TRAIL
```

or:

```text
MAJOR_MOVER_1H_STRUCTURAL_RUNNER
```

without changing BE mechanics.

BE will execute whichever complete exit intent BS supplies.

---

## 19. Final verdict

```text
HTF RUNNER MECHANICS
1H breathing for true delayed/major mover
= SUPPORTED DIRECTIONALLY

CURRENT RISE PROFILE AS ROUTER
DELAYED / MAJOR label -> 1H runner
= NOT SUPPORTED

LSK G2
SWING_EXPANSION at ENTRY
SWING_EXPANSION at TP2
= strict DELAYED/MAJOR router would miss the +1662% fixture

NEXT REQUIRED RESEARCH
POST_TP2_RUNNER_HORIZON_SELECTOR_V1
= REQUIRED BEFORE PROFILE-SPECIFIC PAPER ROUTING
```

This result is intentionally fail-closed. A good exit mechanism is not sufficient unless BS can select it causally and with acceptable false-positive/false-negative behavior.

---

## 20. Operational status

At completion of this validation:

```text
Git/runtime strategy mutation = NO
canonical READY mutation       = NO
PAPER PROD behavior change     = NO
Telegram behavior change       = NO
BE change                      = NO
service restart                = NO
Live order change              = NO
```

Research artifact:

```text
/mnt/spot/ext/replay/post_tp1_frozen_v1/
  causal_rise_profile_selector_v1.json
```

The next action remains research/structure-audit first, not blind promotion of the current Rise Profile labels into exit routing.
