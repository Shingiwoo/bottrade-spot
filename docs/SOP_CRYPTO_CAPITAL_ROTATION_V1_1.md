# SOP-CRYPTO-CAPITAL-ROTATION

**Version:** 1.1  
**Status:** CANONICAL / CAPITAL ROTATION LAYER  
**Tanggal dibuat:** 6 Oktober 2026
**Waktu:** 04:00 WIB  
**Revisi:** Formula Reference + 4M Rotation Memory + Dual Score (6 Oktober 2026)  
**Fungsi:** mendeteksi perpindahan liquidity antar-sector dan antar-coin untuk menemukan calon follower / next major mover sebelum menjadi top gainer.

---

# 1. TUJUAN

SOP ini digunakan untuk menjawab:

- Sector mana yang sedang menerima aliran dana?
- Coin mana yang sudah menjadi leader?
- Coin mana yang mulai menjadi follower?
- Coin mana yang masih tertinggal tetapi berpotensi menerima aliran berikutnya?
- Coin mana yang hanya laggard lemah dan tidak layak diprioritaskan?
- Apakah capital rotation sudah mulai atau masih sekadar potensi?
- Apakah coin masih PRE-HYPER, sudah HYPER_ARMED, atau sudah terlambat/CHASE?

SOP ini **tidak menggantikan**:

`SOP-ANALISIS-CRYPTO-v2.1.md`

SOP Capital Rotation menjadi **discovery + prioritization layer**.

Final entry tetap mengikuti SOP Analisis Crypto V2.1.

---

# 2. PRINSIP UTAMA

Jangan membaca:

```text
coin belum naik
→ pasti akan naik
```

Yang benar:

```text
sector sudah menerima liquidity
→ beberapa leader sudah bergerak
→ coin lain masih tertinggal
→ RS mulai membaik
→ volume/OI mulai build
→ rank mulai naik
→ structure mulai reclaim/BOS
→ rotation candidate
```

Kemudian:

```text
rotation candidate
≠ BUY
```

Final entry tetap harus melewati:

```text
market regime
→ technical structure
→ RS vs BTC
→ flow
→ room
→ trigger
→ anti-chase
→ entry decision
```

---

# 3. DASAR HISTORIS

Gunakan default **4 blok rolling 30 hari (±120 hari)**. Jika history coin belum cukup, minimum 3 blok boleh dipakai dengan `CONFIDENCE` lebih rendah. Coin listing baru tidak boleh dipaksa seolah-olah memiliki 4M history.

Contoh:

```text
P-3
30D tertua

P-2
30D berikutnya

P-1
30D sebelumnya

P0
30D terbaru
```

Tujuannya bukan hanya mencari coin yang sudah naik.

Yang dicari adalah perubahan karakter:

```text
A → B
```

Contoh pola:

```text
ONE
-38%
→ +210%

MOVR
-33%
→ +148%

SYN
-26%
→ +100%

GTC
-6%
→ +158%

ZAMA
+0,6%
→ +62%
```

Ini menunjukkan:

> Banyak major mover baru berasal dari coin yang sebelumnya belum menjadi leader.

Dalam sample 47 major mover >+50%:

```text
sudah >+50% bulan sebelumnya     ≈ 13%
+20% sampai +50%                 ≈ 36%
0% sampai +20%                   ≈ 34%
masih negatif                    ≈ 17%
```

Kesimpulan:

```text
87% major mover
sebelumnya belum menjadi >+50% mover
```

Maka scanner tidak boleh hanya mencari current gainer.


## 3.1 FORMULA PERFORMANCE 4M

Gunakan close awal dan close akhir setiap blok 30D.

```text
R30[k] = ((Close_end[k] / Close_start[k]) - 1) × 100
```

Dengan:

```text
k = 0   → 30D terbaru
k = 1   → 30D sebelumnya
k = 2   → 60–90 hari sebelumnya
k = 3   → 90–120 hari sebelumnya
```

Perubahan antar-periode:

```text
ΔR1 = R30[0] - R30[1]
ΔR2 = R30[1] - R30[2]
ΔR3 = R30[2] - R30[3]
```

Gunakan acceleration berbobot:

```text
TRAJECTORY_RAW = 0.50×ΔR1 + 0.30×ΔR2 + 0.20×ΔR3
```

Jangan memakai angka raw sebagai score universal. Normalisasi terhadap universe/sector pada snapshot yang sama:

```text
TRAJECTORY_SCORE = percentile_rank(TRAJECTORY_RAW) × 100
```

Interpretasi sederhana:

```text
R30 makin negatif
→ deterioration

negatif → mendekati 0
→ repair / base

0 → +10/+20
→ building

+10/+20 → +30/+50
→ follower acceleration

>+50 dan vertical
→ leader / consumed / chase review
```

Contoh pola yang dicari:

```text
DOT
-10,5 → -4,8 → +11,8 → +31,7

APT
-4,8 → -6,6 → +0,7 → +36,8
```

Keduanya sama-sama membaik, tetapi DOT lebih `progressive`, sedangkan APT menunjukkan ignition yang lebih mendadak.

## 3.2 CONFIDENCE HISTORY

```text
HISTORY_COVERAGE = min(period_available / 4, 1.0)
```

Default:

```text
4/4 periode = 1,00
3/4 periode = 0,75
2/4 periode = 0,50
<2 periode  = insufficient history
```

History coverage **tidak menurunkan harga/flow aktual**, tetapi menurunkan confidence pada inference rotation.

---

# 4. CAPITAL ROTATION MODEL

Model utama:

```text
STAGE 0
SECTOR DORMANT

        ↓

STAGE 1
FIRST LEADER EMERGES

        ↓

STAGE 2
SECTOR BREADTH EXPANDS

        ↓

STAGE 3
LAGGARD / FOLLOWER RESERVOIR

        ↓

STAGE 4
FOLLOWER ACTIVATION

        ↓

STAGE 5
IGNITION

        ↓

STAGE 6
MAJOR MOVER

        ↓

STAGE 7
VERTICAL / EXHAUSTION

        ↓

STAGE 8
SECOND LEG / NEW ROTATION
```

Target utama SOP:

> menangkap coin pada **STAGE 3 → STAGE 4**, bukan baru setelah STAGE 6.

---

# 5. STATUS CAPITAL ROTATION

## 5.1 LEADER_FUNDED

Coin sudah menerima liquidity besar.

Contoh:

```text
30D +50%
+100%
+200%
```

Fungsi:

- menjadi bukti sector sedang hidup;
- menjadi anchor sector;
- bukan otomatis entry.

---

## 5.2 FOLLOWER_ACTIVATING

Coin belum se-extreme leader tetapi flow mulai masuk.

Evidence:

```text
sector leader sudah kuat
+
coin masih tertinggal
+
RS membaik
+
rank naik
+
volume meningkat
+
OI mulai naik / taker buyer aktif
+
structure mulai reclaim
```

Ini merupakan salah satu status paling penting.

---

## 5.3 ROTATION_WATCH

Sector panas tetapi coin belum mempunyai immediate flow.

Contoh:

```text
sector AI panas
coin TAO tertinggal
RS belum kuat
OI belum build
taker belum buyer dominant

→ ROTATION_WATCH
```

Tidak boleh dianggap BUY.

---

## 5.4 PRE_HYPER_WATCH

Coin mulai menunjukkan precursor major mover.

Minimal beberapa evidence:

```text
base / reaccumulation valid
RS membaik
OI reservoir mulai build
sector aktif
room masih cukup
trigger makin dekat
```

Immediate flow belum wajib dominan.

---

## 5.5 HYPER_ARMED

Reservoir sudah jelas dan trigger semakin dekat.

Contoh:

```text
OI build
+
RS kuat
+
HTF room
+
BOS/reclaim proximity
+
volume mulai meningkat
```

Belum otomatis entry.

---

## 5.6 IGNITION_READY

Wajib ada immediate flow.

Contoh:

```text
reservoir kuat
+
taker buyer
+
RVOL
+
price velocity
+
rank acceleration
+
breakout/reclaim accepted
```

Baru kemudian masuk Fast Qualification / Entry Decision.

---

## 5.7 SECOND_LEG_WATCH

Coin sudah pernah menjadi leader tetapi sedang cooling.

Contoh:

```text
bulan A +55%
bulan B +40%

bukan laggard
→ leader lama
→ tunggu reacceleration
```

---

## 5.8 LAGGARD_WEAK

Coin tertinggal karena memang tidak mendapat liquidity.

Contoh:

```text
sector naik
coin turun
RS melemah
volume turun
OI turun
rank memburuk

→ LAGGARD_WEAK
```

Tidak boleh dianggap murah atau calon pump hanya karena tertinggal.

---

# 6. SECTOR ROTATION MAP

Untuk setiap sector buat tabel:

```text
SECTOR
LEADER
FOLLOWER
ROTATION WATCH
WEAK LAGGARD
```

Contoh:

```text
L1 / L2

LEADER_FUNDED
ONE
LSK
MOVR
NEAR
MINA

FOLLOWER_ACTIVATING
APT
OP

ROTATION_WATCH
DOT
AVAX
ZK

WEAK
coin dengan RS + flow buruk
```

---

# 7. METRIK WAJIB

## 7.1 PERFORMANCE HISTORY

Minimal:

```text
return previous 30D
return current 30D
return 7D
return 24H
return 4H
return 1H
```

Tujuan:

melihat perubahan:

```text
DORMANT
→ BUILDING
→ EXPANSION
```

---

# 8. RELATIVE STRENGTH VS BTC

Wajib:

```text
RS 1H
RS 4H
RS 24H
RS 7D
RS 30D
```

Interpretasi:

```text
coin +2%
BTC -1%

→ RS kuat
```

atau:

```text
coin -1%
BTC -5%

→ downside resilience
```

RS slope lebih penting daripada hanya snapshot RS.

Cari:

```text
RS negatif
→ netral
→ positif
→ acceleration
```


## 8.1 FORMULA RS DAN RS ACCELERATION

Untuk setiap horizon `h`:

```text
RS_h = Return_coin_h - Return_BTC_h
```

Contoh:

```text
coin +2%
BTC -1%
RS = +3 percentage points
```

Untuk 4M history:

```text
RS30[k] = R30_coin[k] - R30_BTC[k]

ΔRS1 = RS30[0] - RS30[1]
ΔRS2 = RS30[1] - RS30[2]
ΔRS3 = RS30[2] - RS30[3]

RS30_ACCEL_RAW = 0.50×ΔRS1 + 0.30×ΔRS2 + 0.20×ΔRS3
RS30_ACCEL_SCORE = percentile_rank(RS30_ACCEL_RAW) × 100
```

Untuk live:

```text
RS15M_SLOPE = RS15M_now - RS15M_15m_ago
RS1H_SLOPE  = RS1H_now  - RS1H_1h_ago
RS4H_SLOPE  = RS4H_now  - RS4H_4h_ago
```

`RS_ACCELERATION_SCORE` menggabungkan history dan live:

```text
RS_ACCELERATION_SCORE =
0.40 × percentile(RS30_ACCEL_RAW)
+ 0.25 × percentile(RS4H_SLOPE)
+ 0.25 × percentile(RS1H_SLOPE)
+ 0.10 × percentile(RS15M_SLOPE)
```

Jika 15M belum tersedia, redistribusikan bobot 10% ke 1H/4H.

---

# 9. SECTOR BREADTH

Jangan hanya menghitung leader.

Hitung:

```text
berapa coin sector:
>+10%
>+20%
>+30%
>+50%
>+100%
```

Interpretasi:

```text
1 coin pump sendiri
→ isolated mover

banyak anggota mulai +20–50%
→ sector rotation / breadth expansion
```

Sector breadth yang meningkat lebih bernilai daripada satu coin yang vertical.


## 9.1 FORMULA SECTOR BREADTH

Untuk sector dengan `N` coin eligible:

```text
B10  = count(R30 >= +10%) / N × 100
B20  = count(R30 >= +20%) / N × 100
B30  = count(R30 >= +30%) / N × 100
B50  = count(R30 >= +50%) / N × 100
B100 = count(R30 >= +100%) / N × 100
```

Breadth score:

```text
BREADTH_RAW =
0.30×B10
+ 0.25×B20
+ 0.20×B30
+ 0.15×B50
+ 0.10×B100
```

Karena sector kecil mudah bias, gunakan coverage factor:

```text
SECTOR_COVERAGE = min(N / 8, 1.0)
BREADTH_SCORE = BREADTH_RAW × SECTOR_COVERAGE
```

Breadth acceleration:

```text
BREADTH_ACCEL = BREADTH_SCORE_now - BREADTH_SCORE_prev30D
```

Satu coin +200% dengan breadth rendah = isolated mover.
Banyak coin naik dari threshold +10 → +20 → +30 = sector rotation yang lebih sehat.

---

# 10. RESERVOIR FLOW

Reservoir flow menunjukkan bahan bakar yang sedang terbentuk.

Data:

```text
OI 1H
OI 4H
OI 8H
OI 24H
OI since base
funding
long/short
top trader positioning
```

Contoh:

```text
harga flat
+
OI +5%
+
funding masih normal

→ possible accumulation reservoir
```

Reservoir:

```text
KUAT
+
immediate flow belum aktif

→ PRE_HYPER_WATCH / HYPER_ARMED
```


## 10.1 FORMULA OI RESERVOIR

```text
OI_Δh = ((OI_now / OI_h_ago) - 1) × 100
```

Reservoir raw:

```text
OI_RESERVOIR_RAW =
0.20×OI_1H
+ 0.30×OI_4H
+ 0.50×OI_24H
```

Jika `OI_since_base` tersedia:

```text
OI_RESERVOIR_RAW =
0.15×OI_1H
+ 0.20×OI_4H
+ 0.30×OI_24H
+ 0.35×OI_since_base
```

Kemudian:

```text
OI_RESERVOIR_SCORE = percentile_rank(OI_RESERVOIR_RAW) × 100
```

Funding tidak ditambahkan sebagai bonus linear. Funding dipakai sebagai crowding context:

```text
extreme positive funding + price extended
→ crowding/chase penalty

mild negative funding + reclaim + OI build
→ possible squeeze fuel
```

---

# 11. IMMEDIATE FLOW

Data:

```text
taker buy/sell
spot buying
RVOL
price velocity
rank velocity
reclaim/BOS acceptance
```

Interpretasi:

```text
reservoir
+
immediate flow
+
accepted trigger

→ IGNITION
```

Tanpa immediate flow:

```text
WATCH
bukan ENTRY
```


## 11.1 FORMULA IMMEDIATE FLOW

Taker edge:

```text
TAKER_EDGE = (TakerBuy - TakerSell) / (TakerBuy + TakerSell)
```

Range `TAKER_EDGE` = -1 sampai +1.

Konversi ke score netral 50:

```text
TAKER_SCORE = 50 × (1 + TAKER_EDGE)
```

Sehingga:

```text
buy = sell       → 50
buyer dominant   → >50
seller dominant  → <50
```

Relative volume:

```text
RVOL_TF = Volume_current_TF / median(Volume_TF, previous 20 bars)
```

Volume acceleration:

```text
VOLUME_ACCEL_RAW = 0.60×RVOL_5M + 0.40×RVOL_15M
VOLUME_ACCEL_SCORE = percentile_rank(VOLUME_ACCEL_RAW) × 100
```

Price velocity dan spot-buy pressure tetap disimpan terpisah agar volume besar akibat seller tidak salah dibaca sebagai ignition bullish.

---

# 12. RANK VELOCITY

Rank snapshot saja tidak cukup.

Simpan trajectory:

```text
#180
→ #90
→ #40
→ #18
→ #7
```

Ini lebih penting dibanding hanya:

```text
current rank = #7
```

Karena tujuan kita menangkap:

```text
#150 → #50
```

sebelum coin menjadi:

```text
#1–#5 top gainer
```


## 12.1 FORMULA RANK VELOCITY

Karena rank kecil = lebih baik, improvement harus bertanda positif:

```text
GAIN_15M = Rank_15m_ago - Rank_now
GAIN_30M = Rank_30m_ago - Rank_now
GAIN_60M = Rank_60m_ago - Rank_now
```

```text
RANK_VELOCITY_RAW =
0.50×GAIN_15M
+ 0.30×GAIN_30M
+ 0.20×GAIN_60M
```

```text
RANK_VELOCITY_SCORE = percentile_rank(RANK_VELOCITY_RAW) × 100
```

Rank yang sudah #3 tetapi tidak membaik lagi tidak boleh selalu mengalahkan coin yang bergerak `#150 → #50 → #20`.

---

# 13. LAGGARD GAP

Hitung gap dengan leader sector.

Contoh:

```text
sector L1

leader:
ONE +210%
LSK +164%

candidate:
APT +37%
OP +34%
DOT +31%
```

Tetapi gap besar **bukan trigger**.

Laggard hanya naik prioritas jika:

```text
sector kuat
+
gap besar
+
RS slope membaik
+
flow mulai masuk
```


## 13.1 FORMULA CAPITAL GAP

Jangan memakai satu leader paling ekstrem sebagai anchor karena bisa bias.

Gunakan `LEADER_REFERENCE` robust:

```text
K = min(3, max(1, ceil(20% × N_sector)))
LEADER_REFERENCE = median(return_30D dari top-K coin sector)
```

Kemudian:

```text
CAPITAL_GAP_PCT = max(0, LEADER_REFERENCE - coin_return_30D)
```

Gap besar hanya mendapat nilai jika coin menunjukkan perbaikan:

```text
GAP_ELIGIBLE =
CAPITAL_GAP_PCT
× RS_IMPROVING_FLAG
× FLOW_PRESENT_FLAG
```

Untuk ranking kontinu, gunakan percentile:

```text
LAGGARD_GAP_SCORE = percentile_rank(GAP_ELIGIBLE) × 100
```

`RS_IMPROVING_FLAG` dan `FLOW_PRESENT_FLAG` tidak harus boolean pada implementasi; boleh 0–1 agar transisi lebih halus.

---

# 14. ROOM

Coin tidak boleh diprioritaskan hanya karena rotation evidence bagus jika resistance terlalu dekat.

Hitung:

```text
room to 24H high
room to 7D high
room to 30D high
major HTF supply
```

Contoh:

```text
harga 1,97
resistance 2,04

room ≈3,5%

→ kurang menarik```

Sedangkan:

```text
harga 9,0
major supply 10,9

room >20%

→ lebih menarik
```

Tetap verifikasi structure.


## 14.1 FORMULA ROOM DAN MOVE CONSUMED

```text
ROOM_PCT = ((MajorSupply / Price_now) - 1) × 100
```

Room tidak menjadi hard blocker hanya karena <4%; ia adalah feasibility/context.

Reference score awal:

```text
ROOM_SCORE = clamp(ROOM_PCT / 20, 0, 1) × 100
```

Artinya sekitar 20% room atau lebih mendapat score penuh; threshold ini wajib dikalibrasi per lane/strategy.

Untuk mengukur apakah sector move sudah banyak dikonsumsi:

```text
SECTOR_MOVE_CONSUMED =
clamp(coin_return_30D / max(LEADER_REFERENCE, 1), 0, 1.5) / 1.5 × 100
```

Tambahkan posisi harga di range 30D:

```text
RANGE_POSITION_30D =
(Price_now - Low_30D) / max(High_30D - Low_30D, epsilon) × 100
```

Interpretasi:

```text
consumed rendah + RS naik + flow mulai masuk
→ menarik sebagai follower

consumed tinggi + range_position tinggi + vertical
→ chase/leader, bukan laggard opportunity
```

---

# 15. SECTOR LEADER → FOLLOWER RELATIONSHIP

Buat relationship graph.

Contoh:

```text
L1 / L2

ARB / MINA
→ ONE / LSK / MOVR
→ APT / OP / DOT
```

AI/Data:

```text
PHA
→ NIGHT / NIL
→ SENT / RLC / ZAMA
→ TAO / RENDER / WLD watch
```

DeFi:

```text
ENA
→ RAY / QI
→ RUNE / KMNO / ORCA
→ AAVE / UNI watch
```

Relationship tidak berarti urutan pasti.

Ini digunakan sebagai priorization map.

---

# 16. DUAL SCORE — ROTATION POTENTIAL + IGNITION NOW

Jangan memakai satu score untuk menjawab dua pertanyaan yang berbeda.

Gunakan dua score terpisah:

```text
ROTATION_POTENTIAL
= apakah coin layak menjadi penerima dana berikutnya?

IGNITION_NOW
= apakah dana benar-benar mulai masuk sekarang?
```

Keduanya **ranking/discovery only**, bukan BUY authority.

## 16.1 ROTATION_POTENTIAL (0–100)

Komponen default:

```text
SECTOR_STRENGTH             0–25
4M_TRAJECTORY               0–20
RS_ACCELERATION             0–15
LAGGARD_GAP                 0–10
OI_RESERVOIR                0–10
ROOM                        0–10
BASE / STRUCTURE QUALITY    0–10

TOTAL                       0–100
```

Formula:

```text
ROTATION_POTENTIAL =
0.25×SectorStrengthScore
+ 0.20×TrajectoryScore
+ 0.15×RSAccelerationScore
+ 0.10×LaggardGapScore
+ 0.10×OIReservoirScore
+ 0.10×RoomScore
+ 0.10×BaseStructureScore
```

Semua sub-score berada pada skala 0–100.

### Sector Strength Score

Reference implementation:

```text
SECTOR_STRENGTH_SCORE =
0.40×BreadthScore
+ 0.25×percentile(SectorMedianRS30)
+ 0.20×percentile(BreadthAcceleration)
+ 0.15×LeaderDensityScore
```

```text
LeaderDensity = count(sector coin return_30D >= +50%) / N_sector × 100
```

Jika sector terlalu kecil, kalikan dengan `SECTOR_COVERAGE`.

## 16.2 IGNITION_NOW (0–100)

Komponen default:

```text
LIVE_RS / RS_SLOPE           0–15
RANK_VELOCITY                0–20
VOLUME / RVOL                0–15
OI_IMPULSE                   0–10
TAKER + SPOT BUY             0–15
STRUCTURE / TRIGGER          0–15
PRICE VELOCITY/PERSISTENCE   0–10

TOTAL                        0–100
```

Formula:

```text
IGNITION_NOW =
0.15×LiveRSScore
+ 0.20×RankVelocityScore
+ 0.15×VolumeAccelerationScore
+ 0.10×OIImpulseScore
+ 0.15×ImmediateBuyFlowScore
+ 0.15×StructureTriggerScore
+ 0.10×PricePersistenceScore
```

`OIImpulseScore` lebih menekankan 15M/1H change; `OIReservoirScore` lebih menekankan 4H/24H/since-base.

## 16.3 FINAL PRIORITY SCORE

Untuk ordering candidate di BS boleh gunakan:

```text
FINAL_PRIORITY =
clamp(
    0.60×ROTATION_POTENTIAL
  + 0.40×IGNITION_NOW
  - PENALTY_TOTAL,
  0,
  100
)
```

Tetapi **state tidak boleh ditentukan hanya dari FINAL_PRIORITY**. Gunakan matrix dua dimensi di bawah.

## 16.4 STATE MATRIX

Reference awal:

```text
ROTATION_POTENTIAL <45
→ LOW / LAGGARD_WEAK candidate

ROTATION_POTENTIAL 45–60
+ IGNITION_NOW <40
→ ROTATION_WATCH

ROTATION_POTENTIAL >=60
+ IGNITION_NOW 40–60
→ FOLLOWER_ACTIVATING / PRE_HYPER_WATCH

ROTATION_POTENTIAL >=65
+ IGNITION_NOW 60–75
→ HYPER_ARMED

ROTATION_POTENTIAL >=60
+ IGNITION_NOW >=75
+ trigger accepted
→ IGNITION_READY candidate
```

Leader lama/coin dengan `SECTOR_MOVE_CONSUMED` tinggi harus diarahkan ke `SECOND_LEG_WATCH / REACCELERATION`, bukan dipaksa masuk follower lane.

Threshold di atas adalah **reference v1.1**, wajib forward validation sebelum menjadi production hard-rule.

# 17. PENALTY

Penalty digunakan untuk menurunkan priority ketika evidence memburuk.

Reference awal:

```text
RS deterioration             -5 sampai -15
OI collapse                  -5 sampai -15
seller taker dominant        -5 sampai -10
volume decay                 -5 sampai -10
rank deterioration           -5 sampai -10
failed breakout              -10
inside major supply          -8 sampai -15
vertical / chase             -15 sampai -25
BTC / market risk-off        -5 sampai -15
```

```text
PENALTY_TOTAL = min(40, sum(active_penalties))
```

Gunakan severity berdasarkan percentile / struktur, bukan angka acak.

Contoh:

```text
ROTATION_POTENTIAL = 78
IGNITION_NOW       = 62

base priority = 0,60×78 + 0,40×62
              = 71,6

OI collapse       -10
failed breakout   -10

FINAL_PRIORITY = 51,6
```

Hasil:

```text
WATCH / WAIT_RECLAIM
bukan HYPER_ARMED
```

Penalty tidak boleh menghapus observability. Coin tetap dicatat agar false-negative/failed-ignition bisa dievaluasi.

# 17.1 DATA CONFIDENCE

Setiap output score wajib mempunyai `CONFIDENCE`.

```text
HISTORY_CONF = min(history_periods_available / 4, 1.0)
SECTOR_CONF  = min(N_sector / 8, 1.0)
LIVE_CONF    = freshness_factor
```

Reference freshness:

```text
age <= 2 menit    → 1,00
age <= 5 menit    → 0,85
age <= 15 menit   → 0,60
age > 15 menit    → <=0,40
```

```text
CONFIDENCE_SCORE =
100 × (0.40×HISTORY_CONF + 0.30×SECTOR_CONF + 0.30×LIVE_CONF)
```

```text
>=80  HIGH
60–79 MEDIUM
<60   LOW
```

Low confidence tidak otomatis invalid, tetapi score harus diberi label dan tidak boleh dipresentasikan sebagai presisi tinggi.

# 18. CAPITAL ROTATION FLOW

Canonical flow:

```text
30D MAJOR MOVER MAP
        ↓
SECTOR CLASSIFICATION
        ↓
SECTOR BREADTH
        ↓
LEADER IDENTIFICATION
        ↓
LAGGARD GAP
        ↓
RS SLOPE
        ↓
VOLUME / RANK VELOCITY
        ↓
OI RESERVOIR
        ↓
IMMEDIATE FLOW
        ↓
STRUCTURE / TRIGGER
        ↓
ROOM
        ↓
ROTATION STATE
        ↓
SOP ANALISIS CRYPTO V2.1
        ↓
ENTRY / WAIT / CHASE / INVALID
```

---

# 19. CONTOH APT

Historical:

```text
30D A:
+0,7%

30D B:
+37%
```

Sector L1/L2 sudah menghasilkan:

```text
ONE +210%
LSK +164%
MOVR +148%
NEAR +129%
```

APT belum +50%.

Flow:

```text
OI 24H +
OI 4H +
RS 30D kuat vs BTC
rank 1H naik
```

Tetapi:

```text
taker buyer belum dominan
```

Status:

```text
PRE_HYPER_WATCH
```

Bukan BUY.

Flow sederhana:

```text
0,828 breakout
→ 15M acceptance
→ taker berubah buyer dominant
→ OI tetap build
→ HYPER_ARMED / IGNITION review
```

---

# 20. CONTOH OP

Historical:

```text
+15,7%
→ +34,3%
```

Immediate:

```text
rank membaik
taker sekitar buyer-neutral/positif
```

Reservoir:

```text
OI 24H belum build
```

Status:

```text
FOLLOWER_ACTIVATING
```

Trigger:

```text
0,1367 breakout
→ 15M close di atas
→ retest bertahan
→ OI kembali naik
→ IGNITION candidate
```

---

# 21. CONTOH ZK

Sector:

```text
L2 panas
```

Tetapi:

```text
OI 24H turun
taker buyer lemah
24H negatif
rank belum sustain
```

Status:

```text
ROTATION_WATCH
atau
LAGGARD_WEAK
```

Bukan:

```text
murah
→ BUY
```

---

# 22. OUTPUT STANDARD

Setiap analisis rotation wajib menghasilkan:

```text
COIN:
SECTOR:

4M TRAJECTORY:
R30[-3]:
R30[-2]:
R30[-1]:
R30[0]:
TRAJECTORY_SCORE:

PREVIOUS 30D:
CURRENT 30D:

SECTOR STATE:
LEADER / EXPANDING / ROTATING / COOLING

COIN ROLE:
LEADER_FUNDED
FOLLOWER_ACTIVATING
ROTATION_WATCH
PRE_HYPER_WATCH
HYPER_ARMED
IGNITION_READY
SECOND_LEG_WATCH
LAGGARD_WEAK

RS:
1H:
4H:
24H:
7D:
30D:

SECTOR BREADTH:
SECTOR_STRENGTH_SCORE:
LEADER_REFERENCE:
CAPITAL_GAP_PCT:
SECTOR_MOVE_CONSUMED:

RANK VELOCITY:

RESERVOIR FLOW:
OI 1H:
OI 4H:
OI 24H:
Funding:

IMMEDIATE FLOW:
Taker:
Volume:
RVOL:
Price velocity:

ROOM:
ROOM_SCORE:

ROTATION_POTENTIAL:
IGNITION_NOW:
PENALTY_TOTAL:
FINAL_PRIORITY:
CONFIDENCE:

TRIGGER:

DECISION:
WATCH / EARLY / ARMED / IGNITION / SKIP
```

---

# 23. FORMAT PENYAMPAIAN KE USER

Gunakan format sederhana.

Contoh:

```text
APT masih tertinggal dari leader L1
→ OI mulai build
→ RS membaik
→ rank 1H naik
→ buyer belum dominan
→ PRE-HYPER WATCH
```

Jika valid:

```text
0,828 breakout
→ 15M close di atas
→ retest bertahan
→ flow masuk
→ entry candidate
```

Jika tidak:

```text
0,828 hanya wick
→ close kembali di bawah
→ fake breakout
→ belum entry
```

---

# 24. TARGET

Setiap target wajib menyebut persentase dari entry.

Contoh:

```text
Entry 0,1370

TP1 0,1430 → +4,4%
TP2 0,1500 → +9,5%
TP3 0,1570 → +14,6%
TP4 0,1640 → +19,7%
```

Target tidak boleh dibuat hanya untuk mencapai angka 10–20%.

Harus berdasarkan:

```text
structure
supply
liquidity
historical resistance
remaining room
```

---


# 24.1 FORMULA GOVERNANCE

Semua bobot/threshold di SOP ini adalah **reference default**, bukan angka sakral.

Perubahan bobot harus melalui:

```text
historical replay
→ negative controls
→ forward shadow
→ precision/recall review
→ lead-time review
→ baru promotion
```

Tidak boleh mengubah bobot hanya karena satu coin berhasil/gagal.

Minimum evaluasi per perubahan formula:

```text
precision PRE_HYPER
recall major mover
false rotation rate
median lead time before +5%
median lead time before +10%
MFE / MAE
chase rate
suppressed winner rate
```

Jika formula baru menaikkan recall tetapi memperbesar chase/false-positive secara material, jangan dipromosikan.

# 25. HARD RULE

```text
LEADER ≠ BUY

LAGGARD ≠ BUY

SECTOR HOT ≠ BUY

CATALYST ≠ BUY

OI NAIK ≠ BUY

ROTATION_POTENTIAL TINGGI ≠ BUY

IGNITION_NOW TINGGI ≠ BUY

FINAL_PRIORITY TINGGI ≠ BUY
```

Yang benar:

```text
discovery
→ rotation qualification
→ SOP V2.1
→ entry authority
```

---

# 26. INTEGRASI DENGAN BOTTRADE

Target arsitektur:

```text
BINANCE ACTIVE UNIVERSE
        ↓
30D × 4 / ±120D ROTATION MEMORY
        ↓
SECTOR ROTATION MAP
        ↓
LEADER / FOLLOWER GRAPH
        ↓
LAGGARD DETECTOR
        ↓
ROTATION_POTENTIAL
        +
IGNITION_NOW
        ↓
FINAL_PRIORITY + ROTATION STATE
        ↓
PRE-HYPER DETECTOR
        ↓
FAST STRENGTH / MICRO SONAR
        ↓
FAST QUALIFICATION
        ↓
ENTRY DECISION
```

SOP ini tidak boleh mengganti:

```text
Canonical READY
Sonar Entry Decision
Fast Qualification
risk management
```

---

# 27. FORWARD VALIDATION

Setiap candidate harus dicatat.

Minimum outcome:

```text
rotation_detected_at
price_at_detection
rotation_potential_at_detection
ignition_now_at_detection
final_priority_at_detection
confidence_at_detection
rotation_state_at_detection

first +3%
first +5%
first +8%
first +10%
first +20%
first +50%

time_to_3
time_to_5
time_to_10
time_to_20
time_to_50

max_MFE
max_MAE

became_top20
became_top10
became_top5

false_rotation
failed_ignition
chase
state_transition_accuracy
sector_rotation_true_positive
sector_rotation_false_positive
```

Tujuan utama:

```text
apakah rotation detector
menangkap major mover
sebelum coin sudah naik besar?
```

---

# 28. GOLDEN FIXTURE

Gunakan minimal:

### REVERSAL → MAJOR MOVER
```text
ONE
MOVR
SYN
GLMR
GTC
```

### BUILDING → MAJOR MOVER
```text
LSK
RAY
NEAR
NIL
KMNO
```

### CURRENT ROTATION WATCH
```text
APT
OP
UNI
TAO
AVAX
RENDER
DOT
ZK
```

Wajib gunakan negative control.

Jangan membuat detector belajar:

```text
coin turun
→ pasti pump
```

atau:

```text
OI naik
→ pasti pump
```

---


# 28.1 CONTOH DUAL SCORE SEDERHANA

```text
DOT
ROTATION_POTENTIAL = 86
IGNITION_NOW       = 42

→ potensi rotasi tinggi
→ immediate flow belum cukup
→ ROTATION_WATCH / FOLLOWER_ACTIVATING
→ belum entry
```

```text
APT
ROTATION_POTENTIAL = 78
IGNITION_NOW       = 73

→ rotation sudah mulai
→ dekat HYPER_ARMED
→ tunggu accepted trigger / Fast Qualification
```

```text
AVAX
ROTATION_POTENTIAL = 58
IGNITION_NOW       = 55
SECTOR_MOVE_CONSUMED = tinggi

→ bukan fresh follower
→ SECOND_LEG_WATCH / REACCELERATION lane
```

Angka di atas hanya contoh format, bukan current live score.

# 29. INTI SOP

Tujuan sistem bukan:

```text
menemukan coin yang sudah pump
```

Tujuan:

```text
menemukan sector yang sedang menerima liquidity
→ memahami leader
→ mencari follower yang belum consumed
→ melihat reservoir flow
→ menunggu immediate flow
→ menangkap ignition
→ entry sebelum major expansion
```

Canonical principle:

> **FOLLOW THE MONEY, BUT ENTER THE STRUCTURE.**

Versi sederhana:

```text
sector panas
→ leader sudah naik
→ follower masih tertinggal
→ flow mulai masuk
→ structure pecah
→ retest/acceptance
→ entry
```

Jika belum:

```text
sector panas
→ coin masih tertinggal
→ flow belum masuk
→ WATCH saja
```

---

**END — SOP-CRYPTO-CAPITAL-ROTATION-v1.1**

---

# 30. HISTORICAL BACKFILL — 2023 WARM-UP + 2024→PRESENT REPLAY

## 30.1 Canonical date boundaries

Capital Rotation wajib mendukung historical backfill dengan batas:

~~~text
BACKFILL_SOURCE_START = 2023-09-01T00:00:00Z
PRIMARY_EVALUATION_START = 2024-01-01T00:00:00Z
BACKFILL_END = latest fully closed source interval
~~~

Interpretasi:

~~~text
Sep–Des 2023 = WARM-UP / HISTORY SEED
1 Jan 2024 → present = PRIMARY HISTORICAL EVALUATION / REPLAY
~~~

Empat bulan terakhir 2023 digunakan agar snapshot awal Januari 2024 mempunyai trailing context sekitar 120 hari. Periode warm-up tidak dinilai sebagai primary evaluation dengan confidence yang sama kecuali source history yang lebih tua memang tersedia.

Untuk snapshot waktu T, seluruh feature wajib memakai source timestamp <= T.

## 30.2 Dua layer historical evidence

Layer A — LONG-HORIZON ROTATION HISTORY:

~~~text
4×30D return trajectory
BTC-relative strength
sector breadth
sector median return / RS
leader density
leader/follower relationship
capital gap
30D range position
move consumed
historical room proxies
sector state
ROTATION_POTENTIAL components yang tersedia secara causal
~~~

Layer B — LIVE / MICRO IGNITION HISTORY:

~~~text
rank velocity
1M / 5M RVOL
taker buy/sell
spot buy pressure
OI 15M / 1H / 4H / 8H / 24H
funding
positioning
accepted trigger / reclaim
IGNITION_NOW components
~~~

Layer B hanya boleh direkonstruksi jika historical source causal benar-benar tersedia.

Jika data tidak tersedia:

~~~text
value = null
availability = NOT_AVAILABLE
confidence = adjusted downward
~~~

Dilarang memakai future knowledge atau current telemetry untuk mengisi historical timestamp.

## 30.3 Historical snapshot cadence

Canonical long-range replay:

~~~text
DAILY ROTATION SNAPSHOT
= satu deterministic snapshot per UTC day

EVENT SNAPSHOT
= dibuat saat state transition
ROTATION_WATCH
→ FOLLOWER_ACTIVATING
→ PRE_HYPER_WATCH
→ HYPER_ARMED
→ IGNITION_READY
→ LEADER_FUNDED / SECOND_LEG
~~~

Intraday replay boleh ditambahkan pada periode yang mempunyai data 1H/15M/5M lengkap, tetapi daily snapshot adalah baseline historical jangka panjang.

## 30.4 Historical universe / survivorship bias

Backfill tidak boleh diam-diam menggunakan hanya symbol yang aktif hari ini.

Per snapshot simpan jika tersedia:

~~~text
symbol
listing_start
listing_end / delisted_at
eligible_at_snapshot
quote_asset
sector_id
sector_taxonomy_version
source_provenance
~~~

Rule:

~~~text
belum listing pada T → exclude
listing dan eligible pada T → include
delisted setelah T → tetap boleh masuk historical snapshot jika source tersedia
historical symbol tidak tersedia → catat coverage gap
~~~

Tujuannya mengurangi survivorship bias.

## 30.5 Sector taxonomy provenance

Simpan:

~~~text
sector_taxonomy_version
sector_id_at_replay
classification_source
classification_confidence
taxonomy_mode
~~~

Jika hanya taxonomy masa kini yang tersedia untuk replay lama:

~~~text
taxonomy_mode = RETROSPECTIVE_STATIC
~~~

Jika taxonomy point-in-time tersedia:

~~~text
taxonomy_mode = POINT_IN_TIME
~~~

Jangan menyajikan retrospective classification seolah-olah diketahui pada saat itu.

## 30.6 Backfill storage

Reference logical path:

~~~text
research/spot_v4_capital_rotation_v1/history/
  2023/09
  2023/10
  2023/11
  2023/12
  2024/
  2025/
  2026/
~~~

Reference record classes:

~~~text
daily/YYYY-MM-DD
events/YYYY-MM-DD
coverage/coverage_summary
sector/sector_map_YYYY-MM-DD
~~~

Backend storage boleh JSONL, Parquet, SQLite, atau format compact lain selama logical schema dan deterministic replay contract tetap stabil.

## 30.7 Historical outcome checkpoints

Setelah candidate detection dibekukan, ukur:

~~~text
+1D / +3D / +7D / +14D / +30D
MFE / MAE
first +3 / +5 / +8 / +10 / +20 / +50
became_top20 / top10 / top5
sector_breadth_after_detection
leader_density_after_detection
~~~

Outcome tidak boleh masuk ke score pada timestamp detection.

## 30.8 Calibration split

Reference split:

~~~text
2023-09 → 2023-12 = WARM-UP ONLY
2024-01 → 2024-12 = DEVELOPMENT / FORMULA RESEARCH
2025-01 → 2025-12 = OUT-OF-SAMPLE HISTORICAL VALIDATION
2026-01 → implementation cut-off = RECENT HOLDOUT / REGIME ROBUSTNESS
post-deploy = NATURAL FORWARD SHADOW
~~~

Jangan optimize dan evaluate pada seluruh history yang sama.

## 30.9 Historical success criteria

Backfill tidak dianggap berhasil hanya karena dapat menjelaskan winner yang sudah diketahui.

Wajib melaporkan:

~~~text
major_mover_recall
pre_+5 recall
pre_+10 recall
false_rotation_rate
median_lead_time_before_+5
median_lead_time_before_+10
suppressed_winner_rate
weak_laggard_rejection_rate
sector_rotation_precision
MFE / MAE by state
performance by year / market regime
~~~

Pertanyaan utama:

Apakah sistem menemukan sector/follower rotation secara early, causal, dan konsisten dari 2024 sampai sekarang — bukan hanya pada contoh yang dipakai membuat formula?

---

# 31. HISTORICAL BOOTSTRAP — PREFERRED OVER FULL RAW BACKFILL

Bagian ini **mengubah prioritas implementasi** pada Section 30.

Tujuan historical layer bukan membangun ulang seluruh raw market database sejak 2023. Tujuannya adalah memperoleh baseline rotation yang cukup untuk calibration/validation dengan waktu development dan storage minimal.

## 31.1 Preferred strategy

~~~text
EXISTING HISTORICAL SNAPSHOTS / PREPROCESSED DATA
        ↓
normalize
        ↓
historical bootstrap feature store
        ↓
Capital Rotation replay / calibration
        ↓
CUTOVER DATE
        ↓
BS mulai mengumpulkan canonical local telemetry sendiri
        ↓
history terus bertambah secara incremental
~~~

Default:

~~~text
historical raw permanent archive = NO
historical bootstrap normalized store = YES
temporary cache = YES
local canonical collection after cutover = YES
~~~

Section 30 tetap berlaku untuk no-lookahead, provenance, survivorship handling, taxonomy mode dan evaluation split. Yang berubah adalah **cara memperoleh history**.

## 31.2 Historical source priority

Gunakan source router dengan prioritas:

~~~text
1. PREPROCESSED / HISTORICAL SNAPSHOT SOURCE
   rank
   price
   market cap
   volume
   historical universe

2. PREBUILT EXCHANGE OHLCV DATASET
   daily/hourly
   hanya jika feature tidak tersedia dari snapshot

3. BINANCE PUBLIC HISTORICAL
   fallback / verification / targeted deep replay

4. TARGETED MICRO / DERIVATIVES SOURCE
   hanya untuk candidate/golden fixture
~~~

Contoh source classes yang boleh digunakan setelah source audit:

~~~text
CoinMarketCap historical snapshots
CryptoDataDownload Binance prebuilt CSV
Binance public archive
Coin Metrics / source lain yang mempunyai historical metric sesuai kebutuhan
~~~

Pemilihan source wajib mempertimbangkan license/ToS, timestamp, completeness, reproducibility dan provenance.

## 31.3 Historical fidelity levels

### LEVEL 1 — BOOTSTRAP SNAPSHOT

Digunakan untuk long-range 2023/2024→cutover:

~~~text
date
symbol
rank
price
market_cap
volume_24h
return_1h jika tersedia
return_24h jika tersedia
return_7d jika tersedia
sector/taxonomy
source provenance
~~~

Fungsi:

~~~text
sector leadership history
market breadth approximation
rank trajectory
leader/follower chronology
major-mover map
broad rotation regimes
~~~

### LEVEL 2 — DAILY / HOURLY ENRICHMENT

Hanya ketika formula membutuhkan:

~~~text
30D exact return
BTC-relative return
range position
volume acceleration
room proxy
trajectory confirmation
~~~

Ambil prebuilt daily/hourly dataset secara on-demand dan simpan hanya derived feature.

### LEVEL 3 — TARGETED DEEP REPLAY

Hanya untuk:

~~~text
golden fixture
negative control
candidate penting
ambiguous historical event
validation sample
~~~

Boleh mengambil:

~~~text
1H / 15M / 5M
OI
funding
taker
micro flow
~~~

Tidak perlu full-universe deep replay.

## 31.4 Local continuation after cutover

Mulai deployment/cutover date:

~~~text
BS live telemetry
→ disimpan incremental
→ menjadi canonical local history baru
~~~

Dengan demikian kualitas history akan meningkat otomatis tanpa backfill mahal.

Historical source lama tetap diberi:

~~~text
history_mode = BOOTSTRAP_EXTERNAL
~~~

Data setelah cutover:

~~~text
history_mode = CANONICAL_LOCAL
~~~

Jangan mencampur kedua mode tanpa provenance.

## 31.5 Storage policy

Permanent storage diprioritaskan untuk:

~~~text
normalized bootstrap snapshots
derived features
sector maps
rotation state
outcomes
provenance
local post-cutover telemetry
~~~

Raw historical file yang hanya dipakai untuk enrichment:

~~~text
download / stream
→ validate
→ derive
→ checksum/provenance
→ delete raw cache
~~~

Reference budget awal:

~~~text
derived/bootstrap permanent target: < 1 GB
temporary historical cache target: <= 2–5 GB
raw permanent historical archive: disabled by default
~~~

Storage threshold adalah operational guardrail, bukan hard analytical rule.

## 31.6 Development priority

Urutan baru:

~~~text
1. source adapter + normalized bootstrap schema
2. import existing historical snapshots
3. build broad 2024→cutover rotation chronology
4. targeted daily/hourly enrichment only where needed
5. calibrate dual score
6. deploy shadow
7. start canonical local collection immediately
8. deepen historical replay asynchronously only through future explicit work
~~~

Implementasi awal **tidak boleh ditahan** hanya karena full 2023→present raw archive belum selesai.

## 31.7 Acceptance rule

Capital Rotation V1 boleh masuk shadow jika:

~~~text
historical bootstrap coverage cukup untuk broad calibration
+
golden fixtures dapat direplay secara targeted
+
no-lookahead/provenance PASS
+
local canonical collection aktif sejak cutover
~~~

Full historical raw reconstruction bukan Definition of Done V1.

---

# 32. CANONICAL SELF-DOWNLOAD WINDOW — SEP 2025 → PRESENT

Untuk V1, historical data yang kita download dan kontrol sendiri dipersempit agar development lebih cepat dan storage lebih kecil.

Canonical boundaries:

~~~text
SELF_DOWNLOAD_START = 2025-09-01T00:00:00Z
PRIMARY_LOCAL_REPLAY_START = 2026-01-01T00:00:00Z
SELF_DOWNLOAD_END = latest fully closed source interval
~~~

Interpretasi:

~~~text
Sep–Des 2025
= LOCAL WARM-UP / 4M HISTORY SEED

1 Jan 2026 → present
= PRIMARY LOCAL HISTORICAL REPLAY

< 1 Sep 2025
= EXTERNAL BOOTSTRAP / REFERENCE ONLY
~~~

Tujuan utama:

~~~text
Sep–Des 2025
→ memberi 4×30D context untuk snapshot awal 2026

2026→present
→ replay presisi dengan data yang kita download sendiri

2024 / awal-2025
→ tidak menjadi blocker V1
→ gunakan preprocessed historical source bila berguna
→ targeted replay hanya jika dibutuhkan
~~~

## 32.1 Self-downloaded canonical data

Default permanent historical raw/normalized source untuk window Sep-2025→present:

~~~text
Binance Spot 1H
Binance Spot 1D
symbol/listing metadata
BTC benchmark series
~~~

15M/5M tidak wajib untuk seluruh universe.

Gunakan:

~~~text
candidate / golden fixture / negative control
→ targeted 15M/5M fetch
→ deep replay
~~~

## 32.2 History modes

~~~text
< 2025-09-01
history_mode = BOOTSTRAP_EXTERNAL

2025-09-01 → cutover
history_mode = CANONICAL_SELF_DOWNLOADED

post-cutover
history_mode = CANONICAL_LOCAL_LIVE
~~~

Semua mode wajib membawa provenance.

## 32.3 V1 priority

Prioritas implementasi:

~~~text
1. download + normalize Sep-2025→present
2. build 4×30D memory
3. replay Jan-2026→present
4. targeted 15M/5M deep replay
5. deploy shadow
6. collect local live history continuously
7. older 2024/2025 bootstrap only when useful
~~~

Full 2024 raw reconstruction bukan requirement V1.

