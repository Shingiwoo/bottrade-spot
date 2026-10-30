> **2026-10-30 P5-B promotion note:** the documented `STANDARD_60_20_20` reference policy below has now been explicitly promoted for **new canonical plans** as 60% TP1 / 20% TP2 / 20% runner. This is a forward-only promotion; historical immutable FULL_TP1 plans are not rewritten. Runner exits only on existing structural invalidation; auto trailing and auto BE remain disabled.

# SPOT V4 Entry-to-Exit Research Consolidation V1

**Status:** `RESEARCH SPEC / IMPLEMENTATION PENDING STRUCTURE AUDIT`

**Documentation impact:** `DOC_IMPACT=DOC_ONLY`

**Repository baseline reviewed:** `main@38e2484300993a0b393815fcf83b0e082e8977b0`

**Date:** 2026-09-15

## 1. Purpose

Dokumen ini membekukan hasil riset Spot V4 dari tahap paling awal sampai rancangan manajemen exit agar konteks tidak lagi tersebar di chat, replay temporer, atau catatan operator.

Dokumen ini menjadi handoff resmi sebelum implementasi pengganti signal-entry saat ini.

Target operasional berikutnya adalah **PAPER PROD**, bukan Live. Implementasi kode **belum dilakukan** dalam perubahan dokumentasi ini. Sebelum kode diubah, struktur repository dan runtime aktif wajib diaudit terlebih dahulu agar perubahan masuk ke owner yang benar dan tidak menduplikasi modul yang sebenarnya sudah ada.

Prinsip ownership utama:

```text
BOTTRADE-SPOT (BS)
  menentukan apa yang layak diperdagangkan
  + memilih strategy family / mode
  + menentukan kapan setup layak entry
  + menghasilkan trading plan lengkap
  + menetapkan structural invalidation / SL
  + menetapkan target / TP geometry
  + menetapkan exit profile / exit intent

BOTTRADE-EXECUTE (BE)
  tidak menentukan opportunity
  tidak mengubah thesis
  tidak mengarang entry / SL / TP
  hanya mengeksekusi plan BS ke exchange
  + order routing
  + sizing sesuai policy yang diizinkan
  + partial close
  + stop movement
  + trailing / runner execution
  + lifecycle execution berdasarkan exit policy dari BS
```

Exit strategy secara konsep berasal dari BS karena merupakan bagian dari trading plan. Eksekusi exit nantinya menjadi tanggung jawab BE.

---

## 2. Current operational truth yang tidak boleh dilanggar

Baseline repository saat dokumen ini dibuat masih menyatakan:

```text
ACTIVE_STRATEGY       = 4.0.0-rc1-paper
ACTIVE_RUNTIME        = /home/coin_screener_v4_0_0_rc1_1
EXECUTION_MODE        = PAPER_ONLY
LIVE_TRADING          = false
BLOCK_LIVE_ORDER      = true
```

Runtime aktif adalah frozen snapshot. Workspace mutable/research bukan otomatis source runtime produksi.

Arsitektur aktif saat ini masih menggunakan:

```text
Discovery
→ admission
→ generation evaluator
→ WATCH / ARMED / BLOCKED
→ fresh-generation rearm
→ canonical V4 PAPER READY
→ paper freeze / settlement
```

Penelitian Strategy Matrix/P3/P4/P5/P6/P7 yang sudah ada di repository tetap diperlakukan sebagai jalur research sampai ada cutover eksplisit.

Dokumen ini **tidak** memberikan Live authority dan **tidak** mengubah canonical READY dengan sendirinya.

---

## 3. Masalah awal yang memicu riset

Signal lama menunjukkan beberapa pola kegagalan berulang:

1. Signal sering terlambat karena entry terlalu dominan menunggu struktur 1H, padahal perpindahan penting sudah terlihat lebih awal di 15M dan bisa dieksekusi lebih presisi dengan 5M.
2. Banyak setup yang secara struktur valid masuk terlalu lambat setelah harga sudah berjalan jauh.
3. `MIN_ROOM_PCT=4%` tercampur secara semantik antara target minimal TP1 dan jarak ke resistance. Ini menyebabkan resistance lama bisa menjadi blocker walaupun resistance tersebut sudah berhasil ditembus.
4. Stop terlalu lokal dapat menghentikan satu attempt, kemudian coin tetap melanjutkan kenaikan besar.
5. Setelah stop, sistem cenderung memperlakukan trade selesai, padahal yang gagal sering hanya entry attempt/generation, bukan keseluruhan thesis.
6. Satu pola entry universal tidak cocok untuk breakout, pullback, momentum, trend continuation, reversal, dan re-entry setelah liquidity sweep.
7. Manajemen exit universal juga tidak cocok untuk semua karakter kenaikan. Sebagian profile hanya konsisten memberikan TP1, sedangkan sebagian lain memiliki continuation kuat dan layak menyimpan runner.

Kesimpulan besar riset:

```text
STRATEGY != MODE != ENTRY ARCHETYPE != EXIT PROFILE
```

Semua layer tersebut harus dipisahkan agar sistem dapat menjelaskan keputusan secara causal dan tidak memasukkan terlalu banyak responsibility ke satu gate.

---

## 4. Strategy Matrix: pemisahan strategy family dan mode

Riset Strategy Matrix membentuk taxonomy berikut sebagai arah utama.

```text
FAST
├─ BREAKOUT
├─ PULLBACK
├─ MOMENTUM
└─ REVERSAL / EXHAUSTION

MEDIUM
├─ BREAKOUT
├─ PULLBACK
├─ MOMENTUM
├─ TREND FOLLOWING
└─ REVERSAL / EXHAUSTION

SWING
├─ BREAKOUT
├─ PULLBACK
├─ MOMENTUM
├─ TREND FOLLOWING
└─ REVERSAL / RECLAIM
```

Pelajaran penting:

- `FAST`, `MEDIUM`, dan `SWING` adalah **mode/horizon**, bukan strategy family.
- Satu strategy family dapat muncul di beberapa mode dengan parameter dan lifecycle berbeda.
- `BREAKOUT`, `PULLBACK`, `MOMENTUM`, `TREND_FOLLOWING`, `REVERSAL/RECLAIM` menjelaskan **jenis opportunity**.
- Entry archetype menjelaskan **cara masuk pada kondisi market saat itu**.
- Exit profile menjelaskan **cara mengelola trade setelah entry**.

Strategy Matrix yang sekarang berada pada research path tidak otomatis menjadi canonical READY owner. Implementasi pengganti entry nanti harus mempertahankan fail-closed ownership dan provenance yang sudah dibangun.

---

## 5. Timeframe ownership yang disepakati

Hasil observasi terhadap signal aktual, forensic fixture, dan replay menunjukkan model berikut paling konsisten dengan tujuan entry lebih awal tanpa mengubah 5M menjadi structure owner:

```text
1H  = macro / secondary context
15M = structural owner / entry permission
5M  = execution refinement / trigger precision
```

Aturan inti:

```text
1H tidak boleh menjadi hard blocker default.
15M menentukan apakah thesis bullish benar-benar terbentuk.
5M tidak boleh mengalahkan authority 15M.
```

Hard-bear 1H dapat menjadi rejection khusus ketika bukti bearish benar-benar kuat, tetapi penggunaan 1H sebagai blocker umum membuat signal terlalu lambat.

Replay V2 menunjukkan penambahan hard-bear 1H hanya memberi perbaikan kecil dari baseline structural replay dan tidak menyelesaikan masalah utama. Karena itu 1H tetap context/non-blocking secara default.

---

## 6. Causal structure contract

Struktur harga tetap menggunakan urutan fundamental:

```text
HH / HL / LH / LL
```

CHoCH dan BOS adalah **event turunan dari struktur**, bukan pengganti struktur.

### 6.1 CHoCH

CHoCH digunakan untuk mendeteksi transition.

```text
prior LH/LL
→ fresh LL berhenti
→ base atau HL mulai terbentuk
→ bullish structural CHoCH
→ close menembus causal LH
```

CHoCH sendiri tidak cukup untuk ENTRY.

Perbedaan wajib:

```text
INTERNAL_CHOCH   = timing/refinement
STRUCTURAL_CHOCH = perubahan meaningful owner structure
```

Jika setelah bullish CHoCH terbentuk fresh LL baru, attempt harus di-reset.

### 6.2 BOS

BOS digunakan sebagai confirmation continuation setelah owner structure sudah bullish.

```text
impulse membuat HH
→ correction / HL
→ break HH sebelumnya
→ continuation BOS
```

BOS yang hanya memecahkan swing internal sangat kecil tidak boleh otomatis dianggap setara dengan structural BOS.

### 6.3 Causal provenance

Semua evaluasi entry wajib point-in-time dan hanya memakai candle yang sudah close pada waktu keputusan.

Dilarang:

```text
future candle leakage
pivot yang baru valid setelah candle masa depan tetapi diperlakukan sudah diketahui
outcome-based feature selection di production decision
```

Existing `smc.py` memiliki causal pivot / CHoCH / BOS primitives dan sebaiknya digunakan atau diperluas, bukan diduplikasi tanpa alasan.

---

## 7. Initial entry model

Initial entry dirancang untuk menangkap perubahan struktur lebih awal daripada signal lama yang sering menunggu 1H terlalu lama.

Kontrak konseptual:

```text
15M downtrend
→ fresh LL berhenti
→ base / HL terbentuk
→ price menantang prior meaningful causal LH
→ 15M candle CLOSE > causal LH
→ initial entry permission
```

Satu close 15M di atas meaningful causal LH setelah LL progression berhenti/base-HL terbentuk sudah cukup sebagai structural permission. Sistem tidak perlu menumpuk banyak confirmation redundan hanya untuk membuat entry semakin terlambat.

Jika candle breakout tidak terlalu stretched, entry dapat menggunakan harga current/near-close sesuai planner.

Jika breakout sudah stretched, 5M dipakai untuk retest/refinement agar tidak mengejar harga.

---

## 8. Continuation entry model

Continuation entry menggunakan struktur yang sudah bullish dan menunggu correction sehat sebelum masuk lagi.

Model utama:

```text
15M bullish owner
→ impulse membuat HH
→ pullback
→ HL terbentuk
→ 5M refinement
→ break prior HH / meaningful LH
→ continuation entry
```

Retracement guide yang sudah dipakai dalam riset:

```text
0.382–0.500 = preferred pullback
0.500–0.618 = acceptable deeper pullback
0.618       = structural boundary / warning area
```

Fibonacci tidak boleh berdiri sendiri. Ia hanya geometri pullback di dalam struktur yang sudah valid.

Dua tingkat execution yang perlu dibedakan:

```text
15M owner bullish
→ HH → pullback .382-.618 → 5M HL

5M internal CHoCH
→ EARLY EXECUTION / ARMED candidate

5M close break meaningful prior HH/LH
→ CONFIRMED CONTINUATION ENTRY
```

Ini memungkinkan sistem mencatat entry lebih awal tanpa menyamakan trigger internal dengan signal canonical yang sudah confirmed.

---

## 9. BANK case: bukti bahwa canonical entry dapat terlambat

Kasus BANK menjadi fixture penting karena canonical READY aktual berada cukup jauh setelah perubahan structure pertama.

Canonical signal aktual:

```text
BANK/USDT LONG SPOT
Entry 0.0307
SL 0.02966071
TP1 0.032778579
Risk 3.39%
R:R 1:2
15M CANONICAL_CONTINUATION_TRIGGER
trigger close 2026-09-14 17:29:59 WIB
```

Causal replay menemukan beberapa kesempatan sebelumnya:

```text
A. Initial structural entry
   15M break causal LH sekitar 0.0278

B. Early refined continuation
   5M HL + internal shift sekitar 0.0287

C. Conservative BOS continuation
   sekitar 0.0293

Actual canonical
   sekitar 0.0307
```

Actual entry sudah berada dekat bagian atas impulse sehingga ruang efisien sebelum target menyempit. Kasus ini memperkuat kebutuhan memisahkan 15M structural permission dari 5M execution timing.

---

## 10. Broad replay V1: structure saja belum cukup

Replay lintas universe menghasilkan sekitar:

```text
280 symbols
684 one-owner candidates
109 TP1 first
534 SL first
41 unresolved
~16.95% decisive success
```

Continuation lebih baik daripada initial, tetapi masih rendah.

Banyak signal stop-first kemudian tetap naik besar dalam 24 jam. Contoh yang muncul dalam replay termasuk STEEM, REZ, TFUEL, ARK, HIVE, MET, FIL dan lainnya.

Kesimpulan:

```text
valid structure != sufficient entry quality
```

Stop lokal dan over-generation adalah masalah, tetapi bukan satu-satunya masalah.

---

## 11. Broad replay V2: stronger causal owner + 1H context

V2 memperketat owner semantics:

- bullish CHoCH harus memecahkan causal LH yang terbentuk setelah latest LL;
- harus ada confirmed HL;
- tidak boleh muncul later LL;
- continuation memakai 15M bullish owner + 5M HH→HL + pullback + break HH;
- risk >4% diperlakukan sebagai `WAIT_RETEST`, bukan dipaksa masuk;
- TP1 dinilai +4% dari actual entry;
- hard-bear 1H diuji sebagai context filter.

Hasil ringkas:

```text
V2 structural only decisive success   ~17.49%
V2 + hard-bear 1H                    ~18.45%
15M-close invalidation variant       ~21.13%
```

Perbaikan ada, tetapi masih tidak cukup untuk production replacement hanya dengan memperketat struktur.

Diagnosis bergeser menjadi:

```text
STRUCTURE VALID
→ SETUP QUALITY
→ ENTRY QUALITY
→ READY
```

---

## 12. TP1 semantics: 4% bukan resistance room

Salah satu koreksi konseptual terpenting:

```text
TP1 minimum +4% dari actual entry
!=
resistance room minimum 4%
```

Target minimal dan resistance room adalah dua konsep berbeda.

Arah target candidate:

```text
TP1_DISTANCE >= max(4%, 2 * structural_risk_pct)
```

Minimum reward:risk tetap dinilai terpisah.

Resistance yang sudah ditembus tidak boleh tetap menjadi blocker seolah masih resistance aktif.

Resistance aktif masih boleh memengaruhi setup quality, trigger quality, target ladder, atau keputusan menunggu retest.

Field/variable yang secara aktual menghitung jarak entry→TP1 sebaiknya secara semantik dinamai `tp1_distance_pct`, bukan `room_pct`.

---

## 13. Structural stop / invalidation

SL harus berasal dari thesis invalidation, bukan angka global yang dipaksakan.

### Initial breakout

```text
SL di bawah latest confirmed HL / base / structural low
+ optional small structural/ATR buffer
```

### Continuation

```text
SL di bawah pullback low / HL
atau structural boundary sekitar retracement .618
```

Jika structural stop menghasilkan risk terlalu lebar:

```text
reduce size
atau wait retest
atau skip
```

Dilarang mempersempit stop secara artifisial hanya agar R:R terlihat bagus.

Dilarang pula memperlebar stop global setelah entry hanya untuk menghindari loss.

---

## 14. Generation-scoped lifecycle

Riset menegaskan bahwa satu lineage dapat memiliki beberapa attempts/generations.

```text
LINEAGE
  ├─ G1 entry → stop
  ├─ G2 requalification → entry baru
  └─ G3 continuation → entry baru
```

Stop pada G1 tidak otomatis berarti thesis selesai.

Setiap generation baru harus menghitung ulang:

```text
entry
structural SL
TP / target geometry
risk
freshness
SMC
support / resistance
market quality
anti-chase
```

Plan lama tidak boleh dibuka kembali.

Identity tetap:

```text
lineage_id
→ generation_id
→ plan_snapshot_id
```

---

## 15. Stop classification

Tiga kelas stop/invalidation perlu dipisahkan.

### EXECUTION_STOP

5M/local stop tersentuh tetapi 15M owner masih bullish.

```text
ENTRY_ATTEMPT_FAILED
THESIS_VALID=true
REARM_ALLOWED=true
```

Kandidat kuat untuk sweep-reclaim atau retest re-entry.

### GENERATION_INVALID

Generation 15M saat ini benar-benar invalid, tetapi higher thesis/lineage belum tentu mati permanen.

```text
END CURRENT GENERATION
WAIT FRESH 15M GENERATION
```

### THESIS_INVALID

15M/1H structure gagal secara material, reclaim gagal, fresh bearish structure terbentuk, atau market-quality membuat opportunity tidak layak.

```text
END LINEAGE
NO REENTRY until new independent thesis
```

---

## 16. Re-entry architecture

Setelah stop, sistem tidak boleh otomatis entry ulang. Ia harus menjalankan `REQUALIFICATION_ROUTER`.

```text
SL ATTEMPT
→ thesis masih valid?
    ├─ NO  → thesis invalid / end lineage
    └─ YES
        → REQUALIFICATION ROUTER
        → pilih entry archetype yang cocok
        → fresh generation
        → new plan
```

Strategy family tetap menjelaskan opportunity, sedangkan entry archetype menjelaskan cara masuk kembali.

Entry archetypes yang muncul dari riset:

```text
SWEEP_RECLAIM
BREAKOUT_RETEST
STRUCTURE_SHIFT_RETEST
TREND_PULLBACK_CONFIRM
OB_FVG_CONFIRM (optional refinement, bukan structure owner)
```

`HTF_BIAS_LTF_TRIGGER` diperlakukan sebagai meta-framework timeframe, bukan entry archetype terpisah.

---

## 17. Re-entry Replay V1

Empat archetype awal diuji secara causal setelah baseline stop.

Hasil ringkas:

| Archetype | N | TP1 | SL | Unresolved | Decisive success |
|---|---:|---:|---:|---:|---:|
| Sweep-Reclaim | 97 | 42 | 18 | 37 | 70.00% |
| Breakout-Retest | 147 | 36 | 83 | 28 | 30.25% |
| Structure-Shift-Retest | 32 | 7 | 19 | 6 | 26.92% |
| Trend-Pullback-Confirm | 75 | 17 | 52 | 6 | 24.64% |

Catatan penting:

`70%` Sweep-Reclaim adalah 42 TP dari 60 decisive outcomes, bukan 70% seluruh candidate. Terhadap seluruh 97 candidate, confirmed TP1 sekitar 43.3%.

Temuan ini cukup kuat untuk melanjutkan riset, tetapi belum boleh diperlakukan sebagai forward proof.

---

## 18. Sweep-Reclaim V2: generic stop sweep terlalu longgar

Standalone Sweep-Reclaim V2 memperluas detector ke seluruh baseline stop.

Hasilnya turun drastis:

```text
191 candidates
45 TP
121 SL
25 unresolved
~27.11% decisive success
```

Kesimpulan:

```text
sweep terhadap previous stop
!=
meaningful liquidity sweep
```

High reclaim volume atau displacement sederhana juga tidak cukup memisahkan winner dan loser.

---

## 19. Structural Sweep-Reclaim V3

V3 mewajibkan sweep terhadap pre-existing 15M structural liquidity, bukan sekadar previous stop.

Level yang diuji termasuk:

```text
15M HL
EQUAL LOW
STRUCTURAL LOW
BREAKOUT ORIGIN
DEMAND BASE
```

Tetapi hasil chosen one-per-stop justru sekitar:

```text
111 candidates
14 TP
87 SL
10 unresolved
~13.86% decisive success
```

Kesimpulan penting:

```text
meaningful structural level saja belum cukup
```

Entry terlalu cepat setelah reclaim/MSS masih menghasilkan banyak false re-entry.

---

## 20. Acceptance → Displacement → BOS → Retest replay

Riset berikutnya menambah urutan confirmation yang lebih ketat setelah structural sweep.

Sequence:

```text
baseline SL
→ sweep pre-existing 15M structural liquidity <=3%
→ 5M reclaim <=3 bars
→ 15M acceptance <=30m
→ no 1H hard-bear / no fresh 15M LL
→ 15M BOS above last confirmed high known at sweep
→ retest <=6h
→ causal 5M LH
→ 5M break LH <=3h
→ fresh re-entry plan
```

Retest diterima jika salah satu terpenuhi:

```text
fib .382-.618
OR
BOS-level touch
```

Karena rule memakai `OR`, tidak semua accepted candidate berada di fib .382-.618.

Fixed historical replay hasil terbaru:

```text
runtime symbols                 = 284
baseline entries                = 512
baseline TP1                    = 112
baseline SL                     = 343
baseline unresolved             = 57
baseline decisive success       = 24.62%

full sequence candidates        = 21
TP1                             = 8
SL                              = 12
unresolved                      = 1
decisive success                = 40.00%
TP/all                          = 38.10%
coverage of baseline stops      = 6.12%
```

Subset dengan displacement:

```text
N            = 12
TP1          = 5
SL           = 6
unresolved   = 1
decisive     = 45.45%
```

Tanpa displacement:

```text
N            = 9
TP1          = 3
SL           = 6
decisive     = 33.33%
```

Temporal split:

```text
early decisive ≈ 33.33%
late decisive  ≈ 42.86%
```

Interpretasi:

- jauh lebih baik daripada Structural Sweep V3;
- sample masih kecil;
- coverage masih rendah;
- belum cukup untuk menyatakan production edge;
- sangat layak menjadi candidate entry architecture untuk PAPER PROD setelah structure audit dan independent/forward validation.

Contoh winner penting dalam replay: STEEM, XTZ, DYM, BERA, AT, PYTH, BANANAS31.

Contoh false re-entry penting yang tetap kemudian naik: CTSI, FF, CATI, DOGS dan beberapa lainnya. Ini menunjukkan stop placement dan kualitas retest masih perlu dianalisis bersama entry quality.

---

## 21. Target entry architecture setelah seluruh riset

Arah implementasi pengganti signal-entry saat ini adalah memisahkan responsibility menjadi layer berikut:

```text
DISCOVERY
→ STRATEGY FAMILY
→ MODE / HORIZON
→ CAUSAL STRUCTURE OWNER
→ SETUP QUALITY
→ ENTRY ARCHETYPE
→ ENTRY PLANNER
→ MARKET QUALITY
→ READY
```

Secara semantik:

```text
STRATEGY FAMILY
"opportunity apa ini?"

ENTRY ARCHETYPE
"cara masuk terbaik untuk kondisi sekarang apa?"

ENTRY PLANNER
"berapa entry, structural SL, TP, risk dan plan snapshot?"
```

Ini harus menggantikan pola lama di mana terlalu banyak responsibility dicampur ke satu continuation/READY gate.

---

## 22. Market quality tetap gate wajib

Struktur harga yang bagus tidak otomatis tradable.

Market-quality validation minimal harus tetap menilai data yang tersedia secara point-in-time, antara lain:

```text
symbol status = TRADING
Spot enabled
quote = USDT
required order types available
24h quote volume / liquidity
recent closed 15M/5M trading activity
spread
best bid/ask quantity
book depth / executable liquidity when available
freshness
slippage suitability for intended notional when implementable
```

Historical replay tidak boleh mengarang historical spread/depth yang tidak tersedia.

Existing market guard sudah memvalidasi beberapa aspek dasar dan harus direuse/extend sebelum membuat guard baru.

Official Binance source semantics yang relevan tetap harus dijaga:

- kline = executed OHLCV/trade-derived candle data;
- 24h ticker = rolling market statistics;
- bookTicker/depth = executable order-book state;
- symbol/filter constraints berasal dari `exchangeInfo`/relevant filter endpoints;
- status `HALT` berarti symbol tidak tersedia untuk trading walaupun market data dapat tetap terbentuk.

External source review pada 2026-09-15 kembali mengecek Binance Developer documentation; glossary tercatat last-modified 2026-08-28 dan filter documentation memiliki update 2026-09-07. Implementasi harus mengecek dokumentasi resmi kembali pada saat branch kode dibuat.

---

## 23. Anti-chase / freshness

Repeated entry pada setup yang sama tanpa fresh evidence menjadi sumber banyak false signal.

Karena itu setiap generation perlu menjawab:

```text
apakah structure masih fresh?
apakah breakout baru saja terjadi atau sudah extended?
apakah retest adalah first/meaningful retest atau sudah stale?
apakah trigger baru benar-benar menambah evidence?
```

`generation_id` baru tidak boleh dibuat hanya karena waktu berlalu. Harus ada fresh structural/evidence transition.

---

## 24. Rise Profile: jembatan entry menuju exit

Setelah entry plan terbentuk, sistem perlu mengklasifikasikan karakter expected/observed rise agar manajemen exit tidak universal.

Profile yang telah digunakan dalam riset mencakup:

```text
FAST_EXPLOSIVE
PULLBACK_EXPANSION
CONTINUATION_TREND
SWING_EXPANSION
MAJOR_MOVER_CANDIDATE
REVERSAL_IGNITION
DELAYED_IGNITION
```

Nama profile menjelaskan karakter perjalanan harga, bukan entry strategy itu sendiri.

Contoh:

```text
MEDIUM_MOMENTUM
→ entry archetype BREAKOUT_RETEST
→ rise profile CONTINUATION_TREND
→ exit policy runner-enabled
```

atau:

```text
FAST_REVERSAL
→ entry archetype SWEEP_RECLAIM
→ rise profile FAST_EXPLOSIVE
→ exit policy aggressive partial realization
```

Mapping akhir harus berasal dari evidence, bukan label semata.

---

## 25. Prinsip utama Profile-Specific Exit

Hasil evaluasi exit sebelumnya menunjukkan satu aturan universal merusak expectancy.

Prinsip yang disepakati:

```text
setiap rise profile memiliki EXIT POLICY sendiri
```

Jika sebuah profile secara historis sering:

```text
mencapai TP1
→ kemudian retrace / stop
→ tidak menghasilkan continuation berarti dalam 24h
```

maka profile tersebut **tidak layak menyisakan runner secara default**. Exit policy dapat menjadi full-close 100% di TP1.

Sebaliknya, jika profile menunjukkan continuation konsisten sesudah TP1, sebagian posisi dapat dipertahankan untuk TP berikutnya/runner.

Dengan demikian:

```text
TP ladder universal != exit management universal
```

TP geometry boleh memiliki ladder yang sama/serupa, tetapi allocation dan lifecycle tiap profile berbeda.

---

## 26. Baseline 60/20/20 tidak boleh dianggap universal

Baseline manajemen yang pernah digunakan:

```text
TP1  = 60%
TP2  = 20%
RUNNER= 20%
```

Tetapi setelah riset profile-specific exit, angka ini harus diperlakukan sebagai **baseline/reference policy**, bukan aturan wajib untuk semua trade.

Contoh policy families yang harus didukung secara konsep:

```text
FULL_TP1
  100% close at TP1

PARTIAL_NO_RUNNER
  partial TP1 + final TP2
  runner = 0

STANDARD_60_20_20
  TP1 60 / TP2 20 / runner 20

RUNNER_BIASED
  profile yang memang terbukti memiliki continuation kuat
  allocation exact belum boleh dibekukan tanpa evidence
```

Dokumen ini tidak mengarang persentase baru untuk `RUNNER_BIASED`. Nilai final harus ditentukan dari replay/forward evidence dan kemudian dibekukan dalam policy artifact versioned.

---

## 27. Exit policy harus memakai profile, bukan outcome hindsight

Pemilihan exit profile harus dilakukan menggunakan informasi yang tersedia sebelum atau saat trade berjalan secara causal.

Dilarang:

```text
melihat hasil final terlebih dahulu
→ lalu memilih exit policy yang paling menguntungkan untuk replay
```

Policy harus dibekukan terlebih dahulu, kemudian diuji pada independent/forward cohort.

Hal yang dapat menjadi input causal profile antara lain:

```text
strategy family
mode
entry archetype
15M/1H structure state
impulse quality
pullback quality
displacement
market quality
relative strength
rise velocity / persistence setelah entry
```

Tetapi input final harus sederhana, interpretable, dan tidak overfit.

---

## 28. BS → BE exit contract target

BS harus menghasilkan plan yang cukup lengkap agar BE tidak perlu menafsirkan chart.

Target contract secara konseptual:

```text
plan_snapshot_id
lineage_id
generation_id
symbol
side
strategy_family
mode
entry_archetype
entry_price / entry_zone
structural_invalidation
stop_price
targets[]
tp1_distance_pct
reward_risk
rise_profile
exit_policy_id
exit_allocations[]
runner_allowed
trailing_allowed
trailing_policy_id
stop_management_policy_id
plan_created_at
causal_provenance
```

Responsibility boundary:

```text
BS decides WHAT and WHY.
BE executes HOW.
```

BE boleh menangani exchange constraints seperti tick size, step size, min notional, partial-fill reconciliation, order replacement, dan retry mechanics, tetapi tidak boleh mengubah thesis strategy tanpa instruction dari BS contract.

---

## 29. Paper-prod implementation objective

Setelah structure audit selesai, perubahan kode yang ditargetkan adalah **mengganti signal-entry behavior saat ini pada PAPER PROD**, bukan menambah parallel signal yang membingungkan operator.

Namun cutover harus tetap controlled:

```text
current canonical owner
→ reviewed successor implementation
→ replay/regression
→ exact-SHA frozen paper deployment
→ forward paper cohort
→ acceptance
```

Tidak boleh melakukan blind in-place patch ke frozen runtime.

Tidak boleh `git pull` langsung ke runtime production.

Harus menggunakan fresh branch/worktree dari latest `main` saat implementasi dimulai.

---

## 30. Mandatory structure audit sebelum kode berubah

Sebelum implementasi, wajib cek exact repository/runtime structure untuk menentukan lokasi owner yang benar, minimal:

```text
canonical generation evaluator
rearm owner
timing/paired-shadow modules
smc.py primitives
entry planner
admission / market guard
paper freeze / settlement
Strategy Matrix / P3 / P4 adapters
P5 Rise Profile artifacts
P6 qualification artifacts
P7 exit research artifacts
BS research feed / BE contract boundary
Telegram presentation adapters
```

Tujuan audit bukan mencari tempat kosong untuk menambah file baru, tetapi menghindari duplikasi dan memilih module extension paling kecil yang sesuai ownership.

---

## 31. Implementation design constraints

Implementasi successor harus mempertahankan:

```text
CLOSED-CANDLE CAUSALITY
NO FUTURE LEAKAGE
GENERATION-SCOPED STATE
FRESH PLAN SNAPSHOT ON REENTRY
STRUCTURAL SL
TP1 >= +4% FROM ACTUAL ENTRY
MIN R:R EVALUATED SEPARATELY
1H NON-BLOCKING BY DEFAULT
15M STRUCTURE OWNER
5M EXECUTION REFINEMENT
MARKET QUALITY GATE
ANTI-CHASE / FRESHNESS
PAPER_ONLY FIRST
LIVE HARD BLOCK
EXACT SHA + HASH PARITY + DEPLOY RECEIPT
```

No strategy change may silently alter Telegram labels into claiming canonical READY before owner cutover is explicit.

---

## 32. Research evidence status

Hasil replay saat ini menunjukkan arah yang lebih baik, tetapi **belum merupakan independent/forward proof**.

Ringkasan perkembangan:

```text
Broad V1 one-owner                 ~16.95% decisive
Broad V2 structural               ~17.49%
Broad V2 + hard-bear 1H           ~18.45%
V2 15M-close invalidation         ~21.13%
Structural Sweep V3 chosen        ~13.86%
Acceptance+BOS+Retest full seq    40.00% (n=21)
+ displacement subset             45.45% (n=12)
```

Perbaikan 40–45% cukup material untuk menjadi arah implementation candidate, tetapi sample kecil dan coverage hanya sekitar 6.12% baseline stops.

Karena itu status yang benar:

```text
RESEARCH DIRECTION ACCEPTED FOR IMPLEMENTATION DESIGN
!=
PROVEN STRATEGY EDGE
```

Production/paper cutover tetap membutuhkan regression, exact causal checks, dan forward acceptance.

---

## 33. Next research before/alongside implementation

Fokus berikutnya bukan menambah indikator arbitrer, melainkan membedah 8 winner vs 12 loser dari full-sequence replay pada dimensi yang interpretable:

```text
retest kind:
  FIB_ONLY
  BOS_LEVEL_ONLY
  BOTH

displacement true/false
post-BOS retest membentuk confirmed 15M HL?
post-BOS retest membentuk confirmed 5M HL?
5M break memecah meaningful LH atau hanya internal micro-LH?
time BOS → retest → trigger
stop distance relatif ATR
level type: HL15 / breakout origin / demand base / structural low
freshness / first retest vs repeated retest
```

Micro-stop cases seperti CTSI/CATI perlu dianalisis khusus karena risk sangat kecil dapat menyebabkan shakeout walaupun subsequent move tetap bullish. Solusi, jika terbukti, harus berbasis structural/ATR semantics, bukan arbitrary minimum-percent stop.

---

## 34. External analytical references

Riset menggunakan sumber eksternal hanya sebagai referensi struktur/confirmation, bukan sebagai source signal yang ditiru mentah.

Reference themes yang konsisten dengan hasil internal:

- MarketPulze: demand/sweep/MSS, BOS/CHoCH, breakout→retest→confirmation entry. Mirror/index digunakan hanya sebagai referensi visual/konseptual ketika primary X tidak dapat diambil langsung.
- Fidelity: false/failed breakout dan trap logic.
- Wyckoff/StockCharts: spring/test, SOS, LPS, backup/retest setelah breakout.
- IG: breakout/retest dan old resistance becoming support.
- Fidelity volume analysis: volume expansion sebagai confirmation tambahan, bukan structure owner.
- Binance Developer Docs: market data, symbol status, filters, order-book semantics dan exchange constraints.

External pattern vocabulary tidak boleh menggantikan causal HH/HL/LH/LL owner model internal.

---

## 35. Final target system

Target akhir BS setelah successor entry + profile-specific exit diimplementasikan:

```text
UNIVERSE / DISCOVERY
        ↓
STRATEGY FAMILY
        ↓
MODE
        ↓
1H CONTEXT
        ↓
15M STRUCTURAL OWNER
        ↓
SETUP QUALITY
        ↓
ENTRY ARCHETYPE
        ↓
5M EXECUTION REFINEMENT
        ↓
MARKET QUALITY
        ↓
ENTRY PLANNER
  entry + structural SL + TP geometry + risk
        ↓
CANONICAL PAPER READY
        ↓
RISE PROFILE
        ↓
PROFILE-SPECIFIC EXIT POLICY
        ↓
IMMUTABLE BS PLAN CONTRACT
        ↓
BE EXECUTION
```

Setelah stop:

```text
STOP
→ classify EXECUTION_STOP / GENERATION_INVALID / THESIS_INVALID
→ if thesis alive:
     requalification router
     → fresh entry archetype
     → fresh generation
     → fresh plan
→ if thesis invalid:
     end lineage
```

Ini adalah arsitektur yang harus dijadikan baseline saat mengganti signal-entry saat ini.

---

## 36. Immediate action order

Urutan kerja setelah dokumen ini:

```text
1. Audit exact current Git structure + VPS frozen runtime.
2. Cocokkan existing modules dengan target ownership di dokumen ini.
3. Tentukan minimal-change implementation map.
4. Recheck latest Binance official docs.
5. Buat fresh implementation branch dari latest main.
6. Implement successor entry semantics untuk PAPER ONLY.
7. Tambahkan regression/causal tests dan replay yang reproducible.
8. Integrasikan exit-profile contract di BS tanpa memberi BE strategy authority.
9. Update mandatory Git documentation pada branch yang sama.
10. Freeze exact SHA, deploy controlled ke PAPER PROD, simpan receipt/hash parity.
11. Jalankan forward cohort.
12. Baru setelah evidence cukup, lanjutkan BE execution-policy integration.
```

Dokumen ini sengaja berhenti pada **documentation freeze**. Tidak ada production strategy code, runtime, READY, Telegram, paper settlement, atau Live-order mutation dalam commit ini.

---

## 37. Safety declaration for this documentation change

```text
DOC_IMPACT=DOC_ONLY
STRATEGY_CHANGE=NO
READY_POLICY_CHANGE=NO
ENTRY_BEHAVIOR_CHANGE=NO
EXIT_BEHAVIOR_CHANGE=NO
PAPER_EXECUTION_CHANGE=NO
TELEGRAM_CHANGE=NO
COHORT_RESET=NO
RUNTIME_CHANGE=NO
LIVE_ORDER_CHANGE=NO
```

Implementation is intentionally deferred until the current structure has been audited against this specification.


---

## 38. Implementation checkpoint — Entry Plan Quality Audit V1 (2026-09-17)

The mandatory structure audit identified the minimal-change successor path: do not mutate the runtime-pinned Planner V1/V1.1. Instead, add a shadow measurement plane after current P4 that reuses native provenance and existing SMC primitives.

Natural pre-deploy evidence shows two pure-crypto `FAST_MOMENTUM` cases (`AUDIOUSDT`, `SYNUSDT`) where the baseline planner says `CURRENT_PRICE`, while causal closed-candle reconstruction shows BOS-level retest before the already-existing 5M BOS trigger. Both remain blocked by `INSIDE_ACTIVE_RESISTANCE`; no historical retest fill is created.

`ENTRY_PLAN_QUALITY_AUDIT_V1` therefore starts as observability only, with an immutable forward watermark. It must accumulate independent forward evidence before any successor entry archetype becomes policy. P14 Profile-Specific Exit remains downstream and non-canonical.


---

## Cross-sector failure decomposition and profile discovery direction — 2026-09-18

The next phase of entry/exit research must follow
`SPOT_V4_PROFILE_DISCOVERY_FAILURE_DECOMPOSITION_DIRECTION_V1.md`.

In particular, historical failures must not be converted directly into filters
or blockers. The required research decomposition is:

```text
GOOD
BAD / FAILURE
  ├─ ENTRY_GEOMETRY_DEFECT
  ├─ ALT_PROFILE
  ├─ MANAGEMENT_PROFILE
  ├─ PROFILE_BLOCKER
  └─ UNRESOLVED
```

This extends the existing rule
`STRATEGY != MODE != ENTRY ARCHETYPE != EXIT PROFILE` into:

```text
MODE
→ STRATEGY FAMILY
→ CHARACTER PROFILE
→ ENTRY PROFILE
→ RISK / INVALIDATION PROFILE
→ TARGET PROFILE
→ EXIT / MANAGEMENT PROFILE
```

Outcome/MFE/MAE may be used to discover candidate profiles historically, but
the classifier used in forward shadow or production must be causal and
point-in-time. Do not optimize toward win rate by simply discarding losing
cases. Preserve unresolved cases until sufficient evidence exists.

Current Entry Plan Quality V3 work must therefore be treated as input to
profile discovery, not permission to promote one universal continuation
filter.


## P2 Profile Characterization V2 checkpoint — 2026-09-18

`CONFIRMED_HL_BOS_CONTINUATION` now has a causal development refinement:

```text
confirmed HL/BOS continuation
+ not POST_PUMP_RETRACE
```

The `POST_PUMP_RETRACE` condition is profile-specific and research-only.
Development evidence is 6/6 successor TP1, 2/2 positive-control retention, and
4/4 repaired P1 entry-geometry defects.

Broader experiments were negative: generic fresh generation, generic HL→BOS,
5/5 ZigZag/slow-pivot context, generation volume/EMA features, macro regime,
and coin-vs-BTC relative strength were not sufficient standalone
discriminators. Do not promote them as universal entry gates.

P3 entry implementation remains HOLD pending reproducible generator provenance
and independent historical holdout. See
`SPOT_V4_P2_PROFILE_CHARACTERIZATION_V2.md`.


## Global full-plan inventory checkpoint — 2026-09-20

Profile discovery is no longer scoped to `CONTINUATION_V4` alone.

The current evidence graph must distinguish:

```text
CANONICAL_MSP_SIGNAL
├─ CONTINUATION_V4
└─ MACRO_SCALP_V1

STRATEGY_MATRIX_CELL
→ aggregate movement evidence

STRATEGY_MATRIX_P3P4_ROUTE
→ row-level causal owner + planner evidence

STRATEGY_MATRIX_FINAL_CONTRACT
→ PAPER READY immutable full-plan evidence
```

Cross-layer counts overlap by detection/identity and must not be summed as
independent opportunities.

Current audit baseline:

```text
MSP full-plan PASS              = 167/370
MSP plan-defect pool            = 203

P3/P4 planner evidence          = 37
P3/P4 planner full-plan PASS    = 37/37

Final Strategy Matrix contracts = 5
full-plan PASS                  = 5/5
```

See `SPOT_V4_GLOBAL_SIGNAL_INVENTORY_FULL_PLAN_AUDIT_V1.md`.
