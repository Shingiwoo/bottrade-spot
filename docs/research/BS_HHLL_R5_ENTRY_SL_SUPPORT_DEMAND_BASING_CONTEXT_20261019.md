# R5 — Entry–SL dan Struktur Support / Demand / Basing (bukan otomatis ranging)

**Tanggal:** 19 Oktober 2026 WIB.
**Change ID:** `BS_R5_ENTRY_SL_STRUCTURAL_ZONE_CONTEXT_20261019`.
**Scope lock:** Penjelasan user tentang area Entry–SL pada gambar GMX, AMP, EDU. Tetap mempertahankan **tiga ranging** (horizontal, ascending, descending) R4 sebagai informasi *opsional*, **tidak menjadi syarat wajib untuk entry**. Evaluasi Support Zone, Demand Zone, Basing Area dan hubungan SL ke support dengan sumber kanonis BS asli; **tidak mengubah READY atau SL/TP**.
**Base:** Draft PR #1268 R4 exact head `f3c16768f653cc763674e24370f099a711bee2e5`.
**Status:** `R5_FROZEN_ENTRY_SL_SUPPORT_RELATION_AUDITED / DEMAND_BASE_NOT_CERTIFIED / NO_TRADE_AUTHORITY`.

## 1. Definisi dengan bukti yang berbeda

1. **Entry–SL Risk Band:** hanya rentang numerik antara entry reference dan stop eksekusi *yang sudah frozen*. Bukan area demand, basing, atau ranging secara otomatis.
2. **Support Zone:** diambil hanya dari `plan.qualification.active_resistance_gate.accepted_support` owner BS asli, jika ada, ACTIVE, generation/plan tepat, `available_at <= market_data_as_of <= READY` dan di-attest oleh receipt R2. Zona BS bisa berbeda dari seluruh rentang Entry–SL. Status `NO_ACCEPTED_SUPPORT_IN_THIS_BS_GATE` **tidak berarti pasar tidak memiliki support lain**.
3. **Demand Zone:** membutuhkan bukti area asal tekanan beli dan displacement/flow dari sumber closed-bar yang independen; **tidak** dapat disertifikasi hanya karena support zona tersedia, SL di bawahnya, atau harga kemudian naik. Status R5 `NOT_CERTIFIED_NO_ORIGIN_DISPLACEMENT_FLOW_RECEIPT` pada semua kasus—bukan pernyataan tidak ada demand.
4. **Basing Area:** membutuhkan jejak beberapa candle pembentukan dasar sebelum departure dan konfirmasi konteks harga yang tersedia di T0. Angka `duration_bars`, `base_price` atau satu touch milik support receipt bukan bukti selesai pembentukan base. Status R5 `NOT_CERTIFIED_NO_CLOSED_BASE_AND_DEPARTURE_REPLAY`—bukan penolakan bahwa base mungkin ada.
5. **Ranging:** tiga tipe R4 hanya optional `range_evidence` dengan exact signal/generation/plan hash/T0. `NO_VALID_RANGE` atau `NOT_PROVIDED` tidak menjadi SKIP/WAIT/BUY dan tidak menghentikan pemeriksaan struktur lainnya.

SOP-ANALISIS-CRYPTO-v2.1.md menetapkan Technical/SMC, support/resistance, demand/supply, pivot dan validasi breakout; namun **tidak memberi ambang numerik khusus untuk mensertifikasi demand/basing**, sehingga R5 tidak mengarang threshold. Addendum V2.2 Entry Timing hanya RECHECK/shadow dan tidak diberi otoritas.

## 2. Kontrak sumber dan output audit

`research/bs_entry_sl_support_demand_base_r5.py` menjalankan `audit_entry_sl_structure_context(original_record, source_attestation, range_evidence=None)` **tanpa panggilan Binance atau akses hasil trading**.

- `original_record`: original immutable FAST `CANONICAL_READY`, same plan `signal_id`, `generation_id`, `opportunity_id`, `plan_hash`, `ready_at` dan `invalidation.selected.scope=EXECUTION`, `stop_widening=FORBIDDEN`, anchor confirmed sebelum T0.
- `source_attestation`: exact source-bound R2 record, termasuk original owner `policy`, source `market_data_as_of`, support `zone_id`, `timeframe`, `bottom/top`, `available_at`, `last_touch_at`, dan status independent *touch candle* jika tersedia. Semua source IDs dan timestamps dicocokkan; sumber dari generation lain ditolak.
- `range_evidence`: pilihan receipt R4 untuk original exact plan; tidak diminta ketika tidak ada. `VALID` hanya info range lokal, bukan bukti support demand atau basing. `NO_VALID_RANGE` netral.
- `entry_position_vs_support`, `sl_position_vs_support`: `ABOVE_ZONE`, `INSIDE_ZONE`, `BELOW_ZONE`; klasifikasi eksplisit risk band `RISK_BAND_SPANS_SOURCE_SUPPORT_ZONE`, `ENTRY_AND_SL_BOTH_BELOW_SOURCE_SUPPORT`, `RISK_BAND_PARTIALLY_OVERLAPS_SOURCE_SUPPORT`, `RISK_BAND_OUTSIDE_SOURCE_SUPPORT`, `NO_SOURCE_SUPPORT_COMPARISON`.
- `sl_distance_below_support_bottom_pct_of_entry` hanya *jarak numerik dari dasar zona BS* sebagai persentase entry. **Bukan** pembuktian SL sudah aman dari retest, cocok volatility/ATR, atau buffer support yang ekonomis. Original stop dan target **tidak dihitung ulang**.
- `execution_stop_equals_generation_anchor` membedakan pemakaian raw pivot dengan buffered selected stop; tidak menganggap `stop_widening=FORBIDDEN` sama dengan punya buffer awal.

## 3. Replay real source 34 immutable READY (identitas terkunci)

Sumber: exact 34 original `CANONICAL_READY` FAST dari R2 (4 S8 + 30 S9). R2 telah memeriksa original support dan touch dengan candle Spot Binance tertutup sebelum READY. Endpoint publik `https://data-api.binance.vision/api/v3/klines`; [Binance Spot REST reference](https://developers.binance.com/en/docs/products/spot/rest-api). R5 **menggunakan receipt historis yang telah di-hash**, tidak mengambil candle baru, tidak membaca first-hit outcome.

Registry VPS `research/spot_v4_canonical_bs_plan_ready_v1/latest.json` berubah hash sejak R2 (ada data baru). Audit R5 **tidak membandingkan keseluruhan file secara buta**: secara eksplisit menyimpan kedua SHA registry dan memeriksa *per original plan* exact ID, Opportunity, Generation, plan hash, READY, source gate owner policy/clock/zone sebelum dipakai. Jika original frozen record berubah, audit fail-closed. Total exact 34 tidak dipilih ulang.

| Hubungan Entry–SL dengan support BS asli | Jumlah |
|---|---:|
| Risk band sepenuhnya melintasi support zone | **11** |
| Entry dan SL keduanya **di bawah** support BS | **12** |
| Band bertumpang-tindih sebagian | **7** |
| Band di luar support | **1** |
| Tidak ada accepted support pada gate sumber ini | **3** |
| **Total** | **34** |

**31/34** mempunyai original BS `accepted_support` yang terverifikasi source-as-of. Itu **tidak** berarti 31 demand zone atau base, dan **tidak** berarti semua 31 stop benar. Sumber optional R4 hanya tersedia pada 4 example: **2 VALID range**, **2 NO_VALID_RANGE**, dan **30 RANGE_NOT_PROVIDED**; ketiadaan data R4 pada 30 sinyal **tidak** dinyatakan sebagai no-range.

### Kasus identitas wajib

| Original signal | Entry | Frozen SL | Keberadaan support dan posisinya | Bukti Demand/Basing |
|---|---:|---:|---|---|
| GMX `BSP-47384c0a662558797f5c88c8` | 8.22 | 8.15004 | Tidak ada accepted-support pada gate ini, stop anchor struktural buffered sumber asli. R4 NO_VALID_RANGE. | **Tidak tersertifikasi**, jangan mengklaim tidak ada support lain |
| GTC `BSP-d300b5f8c744c2858d2b5b99` | 0.19712 | 0.19483469 | Keduanya **di bawah** zona original support `0.19946498–0.20097257`. R4 tidak tersedia. | **Tidak tersertifikasi** |
| AMP `BSP-a5d12c5d728e2790c3c5620d` | 0.000673 | 0.000655 | Entry di atas support `0.000670726–0.000671959`; SL di bawahnya; rentang risk band melintasi support. R4 menemukan ASCENDING_CHANNEL **lokal 1m**, bukan klaim demand. | **Tidak tersertifikasi** |
| EDU `BSP-a8463610be2db89b46e48f7b` | 0.0754 | 0.0743 | Entry di atas support `0.0750632–0.0752288`; SL di bawahnya; R4 NO_VALID_RANGE; **tetap lanjut evaluasi struktur lainnya**. | **Tidak tersertifikasi** |

Catatan: gambar TradingView user menampilkan konteks grafis yang lebih luas, belum identik dengan snapshot waktu READY. R5 memperlakukan angka READY dan sumber BS asli sebagai konteks historis, tidak memindahkan struktur yang muncul setelah T0 ke masa lalu.

## 4. Tes, bukti, kekurangan, larangan

- R5 focused suite `tests/test_bs_entry_sl_support_demand_base_r5_20261019.py` **17 PASS**: beda hubungan support, source zone absent versus support market absent, attestation mismatched generation/time/price, anchor future, stop frozen, optional range VALID/NO_VALID_RANGE/NOT_PROVIDED tidak menjadi veto, R5 original 34 exact IDs dan SHA-256 protected 17+17 records. Combined regressions/governance/doc sync akan diverifikasi pada Git SHA PR final.
- Reproduction runner `research/run_entry_sl_support_demand_base_r5.py` read-only original registry dan original R2/R4 committed receipts; `research/fixtures/bs_entry_sl_support_demand_base_r5_20261019.json` indexes two exact 17-row SHA-bound JSON chunks.
- **Belum**: independent candle-before-departure base detection, demand-origin displacement/flow evidence, zone quality scoring yang dikalibrasi, actual fill dan SL economic robustness, independent TV Pine tie parity, perubahan keputusan entry. Bila sesi berikut melanjutkan, tetap pada **pembuktian Basing/Demand dari closed market sumber asli**, tidak loncat ke S10.

**Governance:** `CANONICAL_BEHAVIOR_CHANGE=NO`, `READY/PAPER/TELEGRAM/BE/LIVE/SL/TP_MUTATION=NO`, tidak memasang owner/service/timer baru, tidak deploy; produksi `/home/coin_screener_v4_0_0_rc1_1` read-only. Close/revert R5 draft untuk rollback tanpa aksi runtime. **Ranging dan absence of ranging bukan blocker.**
