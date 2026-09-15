# SPOT V4 LSK Major-Mover / HTF Exit Research V1

**Status:** `RESEARCH EVIDENCE / PAPER-PROD IMPLEMENTATION CANDIDATE / NOT LIVE`

**Documentation impact:** `DOC_IMPACT=DOC_ONLY`

**Repository baseline reviewed:** `main@615011722a4c0960df2db428bb1f235d19379e40`

**Date:** 2026-09-15

**Parent research specification:** `docs/SPOT_V4_ENTRY_EXIT_RESEARCH_CONSOLIDATION_V1.md`

---

## 1. Purpose

Dokumen ini menambahkan hasil riset exit-management yang muncul setelah replay diperpanjang pada **LSKUSDT**, terutama setelah terlihat bahwa LSK bergerak dari frozen research entry sekitar `0.1135` sampai Binance Spot menyentuh **$2.0000**.

Temuan ini mengubah interpretasi terhadap kandidat runner-management sebelumnya.

Sebelumnya, pada frozen cohort yang sama, `5M HL -> bullish BOS -> structural trail` terlihat sebagai kompromi yang baik antara realized profit dan survival major mover pada horizon 24 jam. Extended replay LSK menunjukkan bahwa kesimpulan itu **tidak boleh digeneralisasi ke DELAYED / MAJOR MOVER**: 5M/15M trailing dapat keluar puluhan jam sebelum fase ekspansi terbesar dimulai.

Hipotesis baru yang diuji dalam dokumen ini adalah:

```text
TP1 / TP2
      ↓
Rise Profile menunjukkan
DELAYED / MAJOR MOVER
      ↓
runner tetap diberi HTF breathing room
      ↓
5M HL break TIDAK otomatis exit
      ↓
1H structural invalidation
atau 1H profile-specific trailing
      ↓
baru keluar
```

Hasil penelitian mendukung **1H sebagai candidate exit owner untuk delayed/major mover**, sedangkan 15M dan terutama 5M terlalu agresif untuk profile tersebut.

Dokumen ini **tidak** mengubah PAPER READY, runtime, Telegram, BE, atau Live. Implementasi masih harus didahului audit struktur repository/runtime agar ownership tidak salah.

---

## 2. Ownership BS vs BE

Kontrak ownership tidak berubah.

```text
BOTTRADE-SPOT (BS)
  menentukan opportunity / thesis
  menentukan strategy + mode + entry archetype
  menentukan entry + structural invalidation / SL
  menentukan TP geometry / target ladder
  menentukan Rise Profile
  menentukan EXIT PROFILE / EXIT INTENT

BOTTRADE-EXECUTE (BE)
  tidak memilih opportunity
  tidak mengarang thesis / entry / SL / TP
  menerima trading plan dari BS
  mengeksekusi partial close
  mengeksekusi BE / stop ratchet / trailing
  mengeksekusi lifecycle runner sesuai exit profile BS
```

Jadi hasil riset di dokumen ini nantinya harus diterjemahkan menjadi contract dari BS, misalnya secara konseptual:

```text
exit_profile = NORMAL_CONTINUATION_5M_TRAIL
```

atau:

```text
exit_profile = MAJOR_MOVER_1H_BREATHING
```

BE kemudian hanya mengeksekusi state machine exit tersebut.

Sebelum BE terintegrasi, contract yang sama dapat dipraktikkan pada **PAPER PROD** untuk mengumpulkan evidence forward. Live tetap hard-blocked.

---

## 3. Source of truth: frozen entry cohort, bukan signal terbaru

Riset exit ini sengaja **tidak** memakai strategy-entry atau signal generator runtime terbaru.

Frozen cohort yang menjadi source of truth:

| Cohort | Baseline entry | Qualified re-entry |
|---|---:|---:|
| 2026-09-04 s.d. 2026-09-06 | 203 | 9 |
| 2026-09-07 s.d. 2026-09-09 | 187 | 6 |
| 2026-09-10 s.d. 2026-09-13 | 512 | 9 |
| **Total** | **902** | **24** |

Frozen contract:

```text
NEW SIGNAL GENERATION  = NO
ENTRY STRATEGY CHANGE  = NO
ENTRY TIMESTAMP CHANGE = NO
ENTRY PRICE CHANGE     = NO
STRUCTURAL SL CHANGE   = NO
INIT / CONT TYPE       = FROZEN
RE-ENTRY RULE          = FROZEN
```

Exit research hanya boleh mengubah **cara posisi dikelola sesudah entry**.

Revalidation sebelumnya mengembalikan angka benchmark lama secara exact:

```text
60/20/20 + BE after TP2 = +284.785
50/20/30 + BE after TP2 = +292.159
30/30/40 + BE after TP2 = +325.236
```

Karena itu dataset ini tetap menjadi kontrol untuk seluruh riset runner berikutnya.

---

## 4. Frozen entry semantics yang dipertahankan

### 4.1 Initial

```text
15M bullish CHoCH
→ break causal LH
→ latest 15M low = HL
→ 1H tidak hard-bearish
→ risk 0–4%
→ entry pada trigger close
→ SL = structural 15M HL
```

### 4.2 Continuation

```text
5M HH
→ pullback membentuk HL
→ retracement .382–.618
→ 5M close break HH
→ 15M owner tetap bullish
→ latest 15M high = HH
→ 1H tidak hard-bearish
→ risk <=4%
→ entry
→ SL = structural .618 / pullback boundary
```

### 4.3 Qualified re-entry

```text
parent generation hit SL
→ structural sweep
→ reclaim
→ 15M acceptance
→ meaningful 15M BOS
→ retest
→ causal 5M execution
→ fresh generation
```

Frozen qualifier re-entry:

```text
1% <= structural risk <= 4%
retest → execution <= 120 menit
```

SL satu generation tetap tidak boleh otomatis membunuh lineage.

---

## 5. Evidence post-TP1 yang memicu runner research

Dari 902 baseline frozen entries terdapat **248 TP1-first**.

| Perjalanan sesudah TP1 | Jumlah | % dari 248 |
|---|---:|---:|
| akhirnya mencapai TP2 +8% | 159 | 64.11% |
| akhirnya mencapai +12% | 100 | 40.32% |
| akhirnya mencapai +20% | 38 | 15.32% |
| akhirnya mencapai +50% | 5 | 2.02% |

Tetapi continuation menuju target lebih tinggi hampir selalu disertai retrace.

Dari 248 TP1 winners:

```text
94.35% kembali menyentuh TP1
76.61% turun >=0.5% di bawah TP1
67.34% turun >=1% di bawah TP1
54.44% turun >=2% di bawah TP1
30.65% kembali sampai entry
```

Bahkan dari 159 trade yang benar-benar lanjut ke TP2:

```text
91.19% retest TP1 dahulu
64.15% turun >=0.5% di bawah TP1
50.94% turun >=1% di bawah TP1
33.96% turun >=2% di bawah TP1
12.58% kembali sampai entry dahulu
```

Konsekuensi:

```text
TP1 hit
≠
runner boleh langsung dikunci di TP1
```

TP1 lock langsung akan memotong mayoritas continuation sebelum TP2.

Setelah TP2, BE jauh lebih aman: dari 99 TP2 winners yang kemudian mencapai +12%, hanya sekitar 4% yang kembali sampai entry sebelum +12%.

Baseline reference tetap:

```text
TP1 +4% → partial realize
TP2 +8% → partial realize
sesudah TP2 → runner boleh mulai diproteksi lebih agresif
```

---

## 6. Previous runner test: 5M HL+BOS bagus untuk normal continuation, belum tentu untuk major mover

Pada frozen cohort yang sama, previous 24h runner research memberikan hasil berikut untuk `60/20/20`:

| Runner protection setelah TP2 | Normalized net | TP3 survival | +20 survival | +50 survival |
|---|---:|---:|---:|---:|
| BE only | +284.785 | 97% | 97.37% | 100% |
| 5M HL direct | +331.312 | 64% | 52.63% | 20% |
| **5M HL -> BOS** | **+321.608** | **85%** | **89.47%** | **100%** |
| 15M HL direct | +303.872 | 78% | 76.32% | 60% |
| 15M HL -> BOS | +289.452 | 93% | 97.37% | 100% |
| hybrid 5M/15M HL->BOS | +321.058 | 84% | 89.47% | 100% |

Pada horizon 24h, `5M HL -> BOS` tampak sebagai kompromi yang baik.

Namun horizon 24h tidak cukup untuk coin yang baru mengalami fase eksplosif **lebih dari satu hari setelah TP2**. LSK menjadi counterexample penting.

Kesimpulan yang diperbaiki:

```text
5M_HL_BOS_STRUCTURAL_TRAIL
= candidate untuk NORMAL CONTINUATION

5M_HL_BOS_STRUCTURAL_TRAIL
!= universal runner policy
```

---

## 7. LSK: dua generation pada frozen strategy lama

### 7.1 Generation 1

```text
symbol  = LSKUSDT
kind    = CONT
entry   = 0.1104
entry_t = 2026-09-09 10:59:59.999 UTC
SL      ≈ 0.1066538
risk    ≈ 3.51%
```

Generation ini mencapai TP1/TP2 dan beberapa extension awal, kemudian retrace sampai BE/original invalidation sebelum pump besar beberapa hari berikutnya.

Pelajaran utama bukan bahwa G1 seharusnya dipertahankan tanpa batas, tetapi:

```text
G1 selesai
≠
LSK thesis/opportunity selesai selamanya
```

Fresh generation tetap harus diizinkan jika structure kembali qualified.

### 7.2 Generation 2

```text
symbol  = LSKUSDT
kind    = CONT
entry   = 0.1135
entry_t = 2026-09-10 19:04:59.999 UTC
SL      = 0.1119258
risk    ≈ 1.406%
TP1     first hit 2026-09-10 21:29:59.999 UTC
TP2     first hit 2026-09-11 02:09:59.999 UTC
```

Generation inilah yang menjadi fixture utama extended-exit research.

---

## 8. Binance Spot truth: LSK mencapai $2

Data diperiksa melalui Binance Spot historical klines (`GET /api/v3/klines`).

Frozen G2 entry:

```text
entry = 0.1135
```

Binance Spot pertama menyentuh:

```text
high = 2.0000 USDT
```

pada candle 5M:

```text
2026-09-13 03:35–03:39 UTC
2026-09-13 10:35–10:39 WIB

Open  = 1.8000
High  = 2.0000
Low   = 1.6514
Close = 1.6940
```

Return dari `0.1135` ke `$2.0000`:

```text
≈ +1,662.11%
```

Waktu dari frozen G2 entry sampai first touch `$2` sekitar:

```text
56 jam 30 menit
```

Ini jauh melewati horizon 24h yang dipakai pada runner test awal.

---

## 9. Opportunity cost jika runner 20% bisa bertahan sampai $2

Bagian ini hanya **counterfactual opportunity measurement**, bukan claim realized policy.

Untuk `60/20/20`:

```text
60% × +4%       = +2.40%
20% × +8%       = +1.60%
20% × +1,662.11%= +332.42%
--------------------------------
total           ≈ +336.42%
```

Jika notional entry `$300`, opportunity gross sekitar:

```text
+$1,009
```

Ini menjelaskan mengapa salah memilih exit profile pada satu true major mover dapat memiliki opportunity cost sangat besar.

Namun angka ini **bukan** alasan untuk membiarkan semua runner tanpa proteksi. Policy harus tetap causal dan profile-specific.

---

## 10. LSK membuktikan kelemahan 5M/15M trailing

Pada old 24h structural-runner replay, G2 LSK dengan `5M HL -> BOS` keluar runner sekitar:

```text
2026-09-11 09:29:59.999 UTC
runner return ≈ +17.752%
```

Padahal exact `$2` baru terjadi sekitar 42 jam kemudian.

Extended HTF test menguatkan masalah tersebut.

Untuk G2 LSK pada 120h evaluation:

| Variant | Runner outcome | 60/20/20 total | Survived +1600% milestone? |
|---|---:|---:|---:|
| BE only, marked at 120h horizon | +229.07% | +49.81% | yes |
| original SL only, marked at horizon | +232.16% | +50.43% | yes |
| **1H close structural trail** | **+401.41%** | **+84.28%** | **yes** |
| **1H wick/stop structural trail** | **+473.06%** | **+98.61%** | **yes** |
| 15M close structural trail | +7.75% | +5.55% | **no** |

`1H close structural trail` dan `1H wick/stop structural trail` sama-sama bertahan melewati seluruh fase kenaikan sampai milestone +1600%, lalu mengunci runner setelah struktur HTF mulai rusak.

Sebaliknya 15M keluar sebelum +50%.

Untuk LSK, ini adalah perbedaan material antara:

```text
micro / medium timeframe profit protection
```

dan:

```text
major-mover lifecycle protection
```

---

## 11. HTF runner test V1 — metodologi

Test berikut dibuat khusus untuk memeriksa hipotesis HTF breathing room.

### 11.1 Input

```text
TP2 cases frozen = 167
baseline          = 159
qualified reentry = 8
unique symbols    = 111
Binance fetch err = 0
```

### 11.2 Causal pivot semantics

Pivot memakai causal confirmation semantics yang sama secara konsep dengan `smc.py`:

```text
left = 2
right = 2
pivot baru diketahui pada index + right
```

Artinya pivot tidak dianggap diketahui pada candle asal sebelum right-side confirmation selesai.

### 11.3 Structural ratchet

Setelah TP2:

```text
confirmed HTF pivot low
       ↓
wait bullish BOS
berdasarkan CLOSED candle
       ↓
candidate stop
= confirmed pivot low - 0.1 × ATR14(TF)
       ↓
stop hanya boleh naik
never ratchet down
```

Test membandingkan 15M versus 1H serta close-confirmed invalidation versus wick/stop touch.

### 11.4 Important selector limitation

Frozen 902 replay rows **tidak menyimpan seluruh point-in-time feature yang dibutuhkan untuk merekonstruksi exact Rise Profile V2/V3 secara aman**.

Karena itu label evaluasi berikut:

```text
major50_eval
huge100_eval
delayed_major50_eval
```

adalah **outcome-evaluation strata**, bukan production selector.

Dilarang mengimplementasikan aturan seperti:

```text
IF future_peak >= 50%
THEN MAJOR_MOVER
```

Itu leakage.

Production/PAPER selector nantinya harus memakai Rise Profile yang memang point-in-time, misalnya existing research profiles:

```text
DELAYED_IGNITION
MAJOR_MOVER_CANDIDATE
SWING_EXPANSION
```

atau classifier baru yang hanya memakai data yang tersedia pada decision time/TP1/TP2.

---

## 12. 72h HTF replay — seluruh 159 baseline TP2 cases

Normalized gross percentage-points; ini bukan account-equity simulation dan belum memasukkan fee/slippage.

| Variant | Runner sum | 60/20/20 total sum | +50 survival | +100 survival | +200 survival |
|---|---:|---:|---:|---:|---:|
| BE only | +1781.78 | +992.36 | 13/15 | 3/4 | 1/1 |
| 15M close HL+BOS | +1002.82 | +836.56 | 9/15 | 2/4 | 0/1 |
| 15M wick HL+BOS | +1070.34 | +850.07 | 9/15 | 2/4 | 0/1 |
| **1H close HL+BOS** | **+1766.34** | **+989.27** | **13/15** | **3/4** | **1/1** |
| **1H wick HL+BOS** | **+1739.83** | **+983.97** | **13/15** | **3/4** | **1/1** |

Temuan utama:

```text
15M protection meningkatkan exit frequency terlalu cepat
1H protection mempertahankan hampir seluruh major-mover survival BE-only
```

Ini mendukung 1H sebagai candidate exit owner khusus untuk profile yang memang membutuhkan HTF breathing.

---

## 13. 72h delayed-major evaluation

Outcome-evaluation delayed-major definition untuk test ini:

```text
mencapai +50% dalam 72h
DAN first +50% terjadi >=24h sejak entry
```

Jumlah hanya `n=10`; ini **bukan** cukup untuk final promotion.

| Variant | Runner sum | 60/20/20 total sum | +50 survival | +100 survival | +200 survival |
|---|---:|---:|---:|---:|---:|
| BE only | +958.47 | +231.69 | 8/10 | 2/3 | 1/1 |
| 15M close HL+BOS | +153.69 | +70.74 | 4/10 | 1/3 | 0/1 |
| 15M wick HL+BOS | +164.13 | +72.83 | 4/10 | 1/3 | 0/1 |
| **1H close HL+BOS** | **+958.47** | **+231.69** | **8/10** | **2/3** | **1/1** |
| **1H wick HL+BOS** | **+962.57** | **+232.51** | **8/10** | **2/3** | **1/1** |

Pada subset delayed movers, 15M kehilangan sekitar separuh +50 movers yang seharusnya masih bertahan, sedangkan 1H mempertahankan survival yang sama dengan BE-only pada sample ini.

---

## 14. Extended 120h major-mover evaluation

Untuk memastikan 72h bukan horizon yang terlalu pendek, 15 baseline cases yang mencapai +50% pada first HTF replay diperpanjang menjadi 120 jam.

Universe evaluation ini terdiri dari 10 symbol unik:

```text
1000CAT
ARK
CVC
IOST
LSK
POWR
RAY
SOLV
SOPH
STEEM
```

Sekali lagi, pemilihan 15 cases berdasarkan realized outcome **hanya untuk mengevaluasi mekanisme runner**, bukan untuk membangun production selector.

Final artifact revision memakai corrected per-symbol merged windows (`V1.2`).

### 14.1 Results

| Variant | Runner sum | 60/20/20 total sum | +50 survival | +100 survival | +200 survival | +1600 survival |
|---|---:|---:|---:|---:|---:|---:|
| BE-only 120h | +768.15 | +213.63 | 13/15 | 4/6 | 2/4 | 1/2 |
| original SL only | +762.71 | +212.54 | 13/15 | 4/6 | 2/4 | 1/2 |
| 1H close + BE floor | +722.20 | +204.44 | 13/15 | 3/6 | 1/4 | 1/2 |
| 1H close + original-SL floor | +717.21 | +203.44 | 13/15 | 3/6 | 1/4 | 1/2 |
| **1H wick/stop + original-SL floor** | **+803.53** | **+220.71** | **13/15** | **3/6** | **1/4** | **1/2** |
| 15M close + original-SL floor | +297.83 | +119.57 | 9/15 | 2/6 | 0/4 | 0/2 |

Interpretasi:

- 15M tetap terlalu sensitif untuk true major-mover lifecycle.
- 1H jauh lebih sesuai untuk memberikan breathing room.
- `1H wick/stop + original-SL floor` memberikan normalized realized sum terbaik dari **structural-exit variants** yang diuji pada 15-case major-mover evaluation.
- BE-only dan original-SL-only banyak berakhir sebagai **horizon marks**, bukan causal realized exit. Karena itu mereka tidak boleh disebut production winner hanya dari nilai akhir horizon.
- 1H close vs 1H wick/stop belum final. Stop-touch lebih dekat ke mekanisme exchange order, tetapi slippage ketika volatility ekstrem harus diuji sebelum BE implementation.

---

## 15. LSK extended 120h — practical interpretation

Pada G2 LSK:

### 15.1 1H close-confirmed trail

```text
1H ratchet activations = 3
final structural stop  ≈ 0.65042
exit reason            = 1H structural close invalidation
runner realized        ≈ +401.41%
60/20/20 total         ≈ +84.28%
```

Exit event sekitar:

```text
2026-09-14 13:59:59 UTC
2026-09-14 20:59:59 WIB
```

### 15.2 1H wick/stop-touch trail

```text
1H ratchet activations = 3
structural stop        ≈ 0.65042
runner realized        ≈ +473.06%
60/20/20 total         ≈ +98.61%
```

Exit event sekitar:

```text
2026-09-14 12:59:59 UTC
2026-09-14 19:59:59 WIB
```

Kedua 1H variants berhasil bertahan melewati Binance Spot move sampai `$2` sebelum exit berikutnya.

### 15.3 15M close trail

```text
runner realized ≈ +7.75%
60/20/20 total  ≈ +5.55%
```

15M keluar sebelum +50% dan gagal menangkap karakter delayed expansion LSK.

---

## 16. Corrected conclusion: exit owner harus profile-specific

Riset sekarang mendukung pemisahan minimal dua jalur runner.

### 16.1 Normal continuation

Candidate contract:

```text
TP1 +4%
→ partial realize
→ breathing room

TP2 +8%
→ partial realize
→ runner protection aktif

normal continuation:
→ BE / 5M HL+BOS structural trail
→ faster profit protection
```

Ini tetap perlu forward paper validation tetapi konsisten dengan previous frozen-cohort research.

### 16.2 Delayed / major-mover

Candidate contract:

```text
TP1 +4%
→ partial realize

TP2 +8%
→ partial realize

Rise Profile / causal evidence
= DELAYED_IGNITION
  or MAJOR_MOVER_CANDIDATE
  or equivalent approved major-mover state
        ↓
DO NOT use 5M break as hard runner exit
DO NOT use 15M trail as default hard exit
        ↓
runner enters HTF_BREATHING state
        ↓
1H confirmed HL
        ↓
subsequent bullish 1H BOS
        ↓
ratchet structural stop below 1H HL
        ↓
new 1H HL + BOS
→ ratchet again
        ↓
exit on approved 1H structural invalidation / stop
```

Working candidate name:

```text
MAJOR_MOVER_1H_STRUCTURAL_RUNNER_V1
```

Ini adalah **research contract**, belum canonical production policy.

---

## 17. 5M dan 15M tetap berguna, tetapi authority berubah

Untuk delayed/major profile:

```text
5M = observation / execution detail / warning
15M = thesis-health / warning / transition context
1H  = runner exit owner candidate
```

Jadi 5M/15M bearish event tetap dapat dicatat, tetapi tidak otomatis menutup runner selama 1H major-mover structure belum invalid.

Ini berbeda dengan normal continuation, di mana 5M dapat tetap menjadi practical trailing owner setelah TP2.

---

## 18. Rise Profile selector adalah blocker penelitian berikutnya

HTF trailing mechanics sudah menunjukkan arah yang kuat, tetapi **kita belum boleh memakai outcome untuk memutuskan siapa yang mendapat 1H breathing room**.

Existing Rise Profile research sudah memiliki point-in-time classes:

```text
FAST_EXPLOSIVE
PULLBACK_EXPANSION
CONTINUATION_TREND
SWING_EXPANSION
MAJOR_MOVER_CANDIDATE
REVERSAL_IGNITION
DELAYED_IGNITION
EARLY_BASE_IGNITION
```

Namun frozen 902 exit rows tidak menyimpan semua input yang dibutuhkan untuk exact classifier replay.

Tahap validasi selector berikutnya wajib:

```text
frozen entry
      ↓
reconstruct / join ONLY point-in-time facts
      ↓
Rise Profile at entry / TP1 / TP2
      ↓
NO outcome fields allowed
      ↓
assign candidate exit profile
      ↓
replay same runner mechanics
      ↓
compare realized P&L + major-mover survival
```

Tanpa langkah ini, HTF mechanics boleh dianggap **candidate**, tetapi automatic profile routing belum terbukti causal.

---

## 19. Paper PROD implementation target

Setelah structure audit menentukan owner/module yang benar, implementasi awal harus PAPER-only.

BS harus mengeluarkan exit intent yang eksplisit, misalnya secara konseptual:

```text
exit_policy:
  allocation: 60_20_20        # reference baseline, not yet universal final
  tp1_action: PARTIAL
  tp2_action: PARTIAL
  runner_profile: MAJOR_MOVER_1H_STRUCTURAL_RUNNER_V1
  runner_owner_tf: 1H
  lower_tf_hard_exit: false
  stop_ratchet: CONFIRMED_HL_THEN_BULLISH_BOS
  stop_buffer: 0.1_ATR_1H
  stop_can_loosen: false
```

Ini hanya contoh contract shape untuk structure audit; field final harus mengikuti schema existing project dan **tidak boleh dibuat sebagai duplicate parallel contract** jika repository sudah memiliki owner yang sesuai.

BE nantinya menerima contract tersebut dan menerjemahkannya menjadi exchange execution.

---

## 20. Promotion gates sebelum BE / Live

Sebelum policy ini boleh dianggap production-ready, minimal harus terpenuhi:

1. Exact causal Rise Profile assignment dapat direproduksi pada frozen/forward entries tanpa memakai future outcome.
2. DELAYED/MAJOR sample diperbesar; current evaluation `15 major50`, `10 delayed-major50` masih kecil.
3. Independent holdout dan forward PAPER cohort menunjukkan 1H breathing meningkatkan captured major move tanpa membuat giveback keseluruhan tidak terkendali.
4. 1H wick/stop vs 1H close invalidation diuji dengan realistic fee, slippage, tick size, quantity filters, dan volatile-gap behavior.
5. Market-quality gate tetap berlaku pada entry dan lifecycle execution; historical orderbook liquidity tidak boleh direkayasa.
6. BS emits complete exit policy; BE hanya mengeksekusi dan tidak membuat strategy decision baru.
7. PAPER PROD observability harus mencatat setiap state transition dan alasan stop ratchet.
8. Live tetap blocked sampai separate explicit approval/cutover.

---

## 21. Required paper observability

Untuk setiap runner yang masuk candidate major-mover state, minimal catat:

```text
lineage_id
generation_id
plan_snapshot_id
symbol
strategy
mode
entry_archetype
rise_profile_at_entry
rise_profile_at_tp1
rise_profile_at_tp2
profile_confidence
TP1 timestamp
TP2 timestamp
runner qty / weight
runner owner TF
latest confirmed 1H HL
1H BOS timestamp
old stop
new stop
ratchet reason
5M warning events
15M warning events
1H invalidation event
exit price
exit reason
highest milestone reached before exit
post-exit continuation research fields
```

Outcome fields boleh dipakai untuk evaluation setelah trade, tetapi tidak boleh bocor kembali ke historical decision seolah sudah diketahui sebelumnya.

---

## 22. Research artifacts on VPS

Frozen post-TP1 evidence:

```text
/mnt/spot/ext/replay/post_tp1_frozen_v1/
  sep04_06.json
  sep07_09.json
  sep10_13.json
  combined_frozen_post_tp1_runner_v1.json
  post_tp2_frozen_v1.json
  structural_runner_after_tp2_v1.json
  htf_major_mover_runner_v1.json
  htf_major_mover_runner_120h_v1.json
```

`htf_major_mover_runner_120h_v1.json` final research revision:

```text
V1.2_CORRECT_BE_ONLY_120H_MERGED_SYMBOL_WINDOWS
```

Validation note: an intermediate BE-only 120h calculation reused an incomplete per-symbol cache window for symbols with multiple generations. It was immediately recalculated using merged min-start/max-end windows per symbol. **Only V1.2 values in this document are canonical research values.** Structural 1H/15M variants in the primary 120h run already used merged windows.

---

## 23. Current verdict

Evidence sekarang mendukung kesimpulan berikut:

```text
ONE EXIT POLICY FOR ALL WINNERS = REJECTED AS DESIGN TARGET
```

Untuk normal continuation, faster 5M structural trailing masih layak menjadi candidate.

Untuk delayed/major mover:

```text
5M hard exit = TOO AGGRESSIVE
15M hard trail = TOO AGGRESSIVE IN CURRENT MAJOR-MOVER SAMPLE
1H structural breathing = STRONGEST CURRENT CANDIDATE
```

LSK adalah fixture paling jelas:

```text
entry G2 0.1135
→ TP1 / TP2
→ delayed expansion
→ Binance Spot $2.0000
→ +1,662.11% peak vs entry
```

1H structural runner bertahan melewati fase tersebut dan kemudian dapat mengunci ratusan persen pada runner; 15M trail keluar sebelum expansion besar.

Tetapi selector `DELAYED / MAJOR MOVER` harus tetap **causal**. Outcome-defined evaluation strata tidak boleh menjadi production classifier.

Target berikutnya sebelum implementasi code adalah:

```text
AUDIT STRUCTURE
→ locate existing BS exit-policy owner / Rise Profile owner
→ reconstruct/join causal Rise Profile on frozen entries
→ test profile router with same frozen cohort
→ implement PAPER-only contract in correct owner
→ forward evidence
→ BE integration later
```

**No Live authority is granted by this research.**
