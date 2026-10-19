# R2 — Koreksi Bukti Acceptance Sumber BS, Tanpa Mengarang BOS/CHoCH

**Tanggal:** 19 Oktober 2026 WIB.
**Change ID:** `BS_HHLL_R2_ORIGINAL_PRODUCER_ACCEPTANCE_ASOF_20261019`.
**Sektor:** ENTRY_RESEARCH, jalur additive research di `Shingiwoo/bottrade-spot`.
**Basis:** R1 draft PR #1261, head `4abc640c4ede5ce2723115a6a4fc2a20bf69357c`. S2–S9 dan R1 sebelumnya tetap draft/unmerged.
**Status:** **SOURCE_RECEIPT_ATTESTED / SELECTED_TOUCH_CANDLE_CORROBORATED / NOT_TV_EXPORT_PARITY / NOT_ENTRY_CERTIFIED / NO-GO_PRODUCTION**.

## Mengapa perbaikan R2 wajib

R1 secara benar menggabungkan candle 15m/5m nyata as-of READY, S3 HHLL, S6 geometri, dan lokasi BS ATR/SR. Tetapi R1 memanggil S7 dengan `event_receipts=[]`, padahal setiap plan READY kanonis asli **sudah membawa bukti source** pada `plan.qualification.active_resistance_gate`: `state`, `acceptance_mode`, `accepted_breakout_or_reclaim`, `accepted_support`, `nearest_resistance`, `market_data_as_of`. Itu membuat rangkaian penelitian melaporkan semua `setup_family_observed=None` dan memberi kesan 34/34 tanpa event, bukan kenyataan sumber.

R2 **mengembalikan/mengaudit pembacaan bukti asli** tanpa membuat event baru atau mengubah label. Status internal sumber tidak disamakan dengan status dari comparator Pine atau perintah trading. Berdasarkan SOP `SOP-ANALISIS-CRYPTO-v2.1.md`: market regime, Technical/SMC, RS/flow, entry quality, target dan invalidation tetap dalam urutan pemilik aslinya; R2 tidak dapat menggantikan pemeriksaan tersebut.

## Sumber, identitas, dan waktu yang diaudit

- Registry read-only: `/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_canonical_bs_plan_ready_v1/latest.json`. **34 original immutable FAST LONG READY** dari exact signal/generation/opportunity/plan hash yang telah dibekukan R1: 4 kasus S8 + 30 sampel S9. Seleksi sampel tidak dilakukan dengan label SL/TP1, tidak menggunakan data setelah READY.
- Input candle: Binance Spot public `GET /api/v3/klines` 15m dan 5m melalui `https://data-api.binance.vision`; ikuti dokumentasi `https://developers.binance.com/en/docs/products/spot/rest-api`. Hanya candle **closed `close_time<=READY`** yang diterima. Satu receipt memuat digest SHA-256 source array, tanpa menyalin data order/API key.
- Sumber acceptance wajib `market_data_as_of <= READY`, `policy` nonblank dan accepted-support/neareset-resistance `available_at <= market_data_as_of`; source zone ACTIVE, cocok TF/direction dan mempunyai `zone_id`; `origin_at<=available_at`; `last_touch_at` jika ada berada sesudah zone availability dan sebelum source observation/READY.
- Status `BREAKOUT_RETEST_ACCEPTED` mensyaratkan `acceptance_mode=ROLE_REVERSAL_RETEST_HOLD`, source support `role_reversal=true`, `role_reversed_from`, `method` `ROLE_REVERSAL` atau `PIVOT+ROLE_REVERSAL`, `maturity_pass=true`, `accepted_retest=true` serta adanya `last_touch_at`; touch kemudian dikonfrontasikan ke **candle source TF yang tepat**, dengan bukti `low <= top` dan `high >= bottom`.
- Status `SHALLOW_BREAKOUT_HOLD_ACCEPTED` **sengaja tidak menuntut retest yang matang**: `acceptance_mode=ROLE_REVERSAL_SHALLOW_HOLD`, source support role reversal lineage tetapi `accepted_retest=false`, dan pada 10 contoh real `maturity_pass=false` serta `last_touch_at` kosong. Menolaknya karena tidak ada completed retest akan mengulang kegagalan PR #560 (all-AND terlalu restriktif).
- `CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT` bukan breakout: `accepted_breakout_or_reclaim=false`, tanpa mengarang support, BOS/CHoCH atau event entry.

## Hasil 34 sumber nyata setelah perbaikan kontrak

| Status dari **original BS producer** | Receipt plan | Bukti candle terpisah | Makna yang boleh dinyatakan |
|---|---:|---|---|
| `BREAKOUT_RETEST_ACCEPTED` | **21** | **21** `last_touch_at` cocok closed candle dengan wick menyentuh zona as-of | **Source acceptance** ada dan sentuhan zona terkoroborasi; **BOS/retest acceptance intrabar belum terverifikasi independen** |
| `SHALLOW_BREAKOUT_HOLD_ACCEPTED` | **10** | 10 `NO_LAST_TOUCH_TIMESTAMP` | Shallow acceptance tercatat, **bukan retest matang**; belum ada candle touch yang dapat dibuktikan dari last-touch field |
| `CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT` | **3** | 3 tanpa accepted-support | Tidak mengklaim breakout |
| **Total** | **34** | Semua source receipt dapat diaudit | **Tidak ada keputusan READY baru** |

Dua dari 21 retest menggunakan metode gabungan `PIVOT+ROLE_REVERSAL`, bukan hanya literal `ROLE_REVERSAL`; perbaikan R2 mempertahankan kedua metode sesuai original source. **Sebelum koreksi**, parser salah menolak 12 source asli (10 shallow dan 2 composite method). Koreksi tidak mengubah sinyal atau parameter risk.

Untuk GMX: status sumber `CLEAR_NO_ACTIVE_RESISTANCE_CONFLICT` (kontrol positif TP1-first), sehingga **tidak boleh dipaksa** memiliki breakout/retest baru. Untuk GTC, AMP, EDU sumber menyatakan `BREAKOUT_RETEST_ACCEPTED` dan closed candle source mencatat sentuhan zona; ketiganya tetap contoh price-level SL-first pada audit S8, **tanpa inferensi bahwa sumber acceptance pasti salah**.

## Batas verifikasi yang masih terbuka — jangan sebut parity selesai

1. **S3 comparator Pine v6** mempunyai exact formula `a,b,c,d,e` tetapi asumsi internal `ASSUMED_LAST_IN_PLATEAU_NOT_TV_VERIFIED`. S2 memiliki **1 expected XFAIL** untuk BS canonical SMC yang melabel HL ketika dua swing high sebelumnya sama. Hingga tersedia **ekspor TradingView asli dengan OHLC/timestamp/pivot** tidak boleh mengklaim paritas penuh. Unit test formulas & source-only bukan sertifikat TV.
2. `last_touch_at` dan candle `low/high` sesuai zona hanya membuktikan **perpotongan zona pada bar tertutup**. **Tidak** membuktikan kronologi BO/BOS/CHoCH/flow/acceptance dari producer, atau tick intrabar; kondisi ini disimpan sebagai `closed_candle_corroborates_break_or_retest=false` dan `bos_choch_candle_producer_parity=NOT_VERIFIED_ORIGINAL_EVENT_INDEX_ABSENT`.
3. S4 tesis parent 1H, S5 HiLo20/TL20 parity, dampak S6 geometri pada setup, non-READY opportunity universe/recall/missed winners, paper/fill/fees dan economic counterfactual masih belum diuji end-to-end. Status R2 bukan alasan mengubah READY/SL/TP, dan tidak mereinterpretasikan 19 SL-first/10 TP1-first S9 sebagai transaksi nyata.
4. Dokumentasi dan model read-only melakukan **attribution to original owner**. R2 tidak menerbitkan event adaptasi S7 yang normatif, tidak menciptakan konfirmasi 5m tambahan, dan tidak menetapkan wajib 21 retest matang untuk semua gaya FAST.

## File dan pembuktian

- `research/bs_original_acceptance_attestation_r2.py`: auditor pure read-only exact ID; accepted state/mode/provenance; clock fail-closed; weak independent closed candle touch check, **bukan TV parity**.
- `research/run_original_acceptance_attestation_r2.py`: runner reproduksi public Binance 15m/5m as-of pada exact 34 immutable IDs; membaca registry & pinned R1 ID index saja; **hanya dijalankan dalam checkout riset terisolasi**, tidak menulis produksi.
- `research/fixtures/bs_original_acceptance_attestation_r2_20261019.json`: index SHA-256 receipt 34 baris, dua part `...part1...` dan `...part2...` 17 baris; tiap row mencatat generation, policy, receipt timestamp, TF, price zone, source support evidence, accepted/maturity mode dan candle-touch evidence, serta digest data sumber.
- `tests/test_bs_original_acceptance_attestation_r2_20261019.py`: test reject wrong source generation, future zone, future gate, timing noncausal, wrong method, source state-mismatch, wick nonintersect, tampered sha, missing last touch dan no false gate authority; 18 focused PASS.
- All S2–S9 + R1 + R2 regression, `git diff --check`, repo canonical governance, doc sync verified separately on exact Git PR SHA.

**R2 boundary:** code/research/tests/docs only, `READY_MUTATION=NO`, `PAPER_MUTATION=NO`, `TELEGRAM_MUTATION=NO`, `BE_MUTATION=NO`, `LIVE_ORDER_CHANGE=NO`, `DEPLOY=NO`, `TIMER_CHANGE=NO`. No original BS producer logic changed. Rollback: close R2 draft branch, no VPS production rollback.

**Next required:** independently obtain original TradingView pivot export (or explicit source-backed plateau tie fixture) and verify full S3 Pine `hl/zz/valuewhen`; reconstruct actual close-bar BOS/CHoCH/breakout ancestry of accepted supports, verify parent 1H receipt and generation clock; only then consider no-leakage challenger replay in previously locked independent cohort. S10 canonical remains NO-GO.
