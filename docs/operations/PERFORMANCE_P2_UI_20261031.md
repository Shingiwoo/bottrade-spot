# Performance P2 — Grafik evidence FAST / MEDIUM / SWING (31 Oktober 2026)

**FINAL_STATUS: `PASS_PERFORMANCE_P2_DEPLOYED_VERIFIED`.** P2/Sesi 2 dari master plan Performance P1–P4 selesai untuk scope UI evidence comparison saja. Implementasi GitHub [PR #1820](https://github.com/Shingiwoo/bottrade-spot/pull/1820), exact source merge SHA `b0ec913f94c6a0522d40c33601b9ccbac7dfb62e`.

## Dasar arsitektur dan definisi angka

- Source kontrak: `docs/ARCHITECTURE.md`, `docs/canonical/DATA_CONTRACTS.md`, `spot_v4_web/app.py` route GET `/api/v2/performance/evidence?period=...` (autentikasi privat), `spot_v4_web/static/performance.js`.
- Grafik baru berada di **dalam panel Lane Performance Evidence existing**, sebelum tabel delapan kolom `#lanePerformanceRows`. Tidak mengganti tabel atau komponen A2, BTC/USDT.D regime, evidence registry, riwayat dan detail.
- Cohort adalah `signal_dev.lane_metrics` **POST_ACTIVATION_CANONICAL_SIGNAL_DEV**, bukan A2 canonical READY research outcomes dan bukan M22 order realized PnL. Tepat tiga lane tersedia: `FAST` (Scalping), `MEDIUM` (Day Trading), `SWING` (Swing Trading). Urutan grafik tidak diubah oleh data kosong atau urutan API.
- Definisi producer: `decisive=tp1_plus+invalid_before_tp1`; `pre_tp1_failure` dicatat **terpisah** dari decisive. Nilai tampilan meter langsung membaca producer `decisive_tp1_rate_pct`, numerator `tp1_plus`, denominator `decisive`. Tidak menghitung ulang rate di client dan tidak menghitung profit/loss. Label grafik secara eksplisit: **bukan win rate real atau keuntungan terealisasi**.
- Seluruh evidence grafik mengikuti **Periode saja**; filter Status/Lane pada ringkasan dan riwayat **tidak** memfilter source grafik. Scope dijelaskan dalam teks panel. File original JS tetap menggunakan `Promise.allSettled` pada sumber evidence dan auto-refresh 30 detik (paus ketika tab hidden) tanpa timer baru.
- Untuk `decisive>0`, numerator valid serta rate `0..100%`, meter menampilkan rate dan numerator/denominator. Nol teramati (contoh fixture `0 dari 3`) ditampilkan sebagai **0%**, bukan hilang. Jika `decisive=0`, rate null/invalid, atau lane tidak ada, meter tidak dibuat dan teks kosong/invalid yang eksplisit ditampilkan; tidak mengarang `0%`. Jika status sumber bukan `FRESH`, ada pemberitahuan snapshot non-live; data sumber tidak dipromosikan menjadi fresh.
- Elemen visual menggunakan `<meter>` HTML native dan teks pendamping, tanpa library/chart CDN, sebagai fallback UI **existing hosted private Web** yang tidak mempunyai runtime Data chart. Akses keyboard/screen reader dibantu `aria-label` pada meter; P4 visual screenshot/aksesibilitas belum diuji dan tidak boleh diklaim PASS.

## File, pengujian dan deploy terverifikasi

- Tiga runtime file yang berubah relatif ke P1:
  - `spot_v4_web/static/performance.html`: blob `f2f6dd044a980b43a9bbaacce44c547fe7130ff1`, panel grafik + label sumber + cache version.
  - `spot_v4_web/static/performance.js`: blob `cd76cf7b2498c6d2058938c3d02667b90af45194`, fungsi presentasi `renderLaneComparison` read-only dari server evidence.
  - `spot_v4_web/static/app.css`: blob `57b1e59ed62e3086770f178cab5db6082f6a9633`, hanya selectors `.performance-page` dan breakpoint mobile.
- Tidak mengubah `spot_v4_web/static/app.js` root, `spot_v4_web/web_access.py`, `spot_v4_web/app.py`, Canonical BS/M21 READY, PAPER/M22, M37 producer, Telegram, BE, LIVE, Binance API, strategi, source snapshot maupun kalkulasi metrik.
- Exact source branch QA di VPS: **23/23 targeted PASS** meliputi kontrak schema producer, semua evidence sections, P1 filter/KPI, TP1–TP10, auto-refresh/detail selection, DOM fixture tiga lane dengan benar-benar nol, denominator nol, missing, stale dan invalid evidence. `node --check performance.js` PASS. Tidak mengklaim keseluruhan suite archival.
- Cutover dijalankan setelah **dua GET `/health` berurutan `FRESH`**. Siklus producer sempat menyebabkan `UPDATING` pada preflight sebelumnya dan cutover menunggu hingga dua FRESH (pemeriksaan ke-26 dan ke-27). Tidak ada bypass/restart producer. Setelah restart hanya `fresh-rotation-web.service`, `/health=FRESH`.
- URL `/performance` tanpa sesi tetap login `Akses Privat`; `/static/performance.js` dan `/api/v2/performance` tetap HTTP401. Verifikasi HTML/JS privat dilakukan dari file release root terhadap blob Git, **bukan** HTTP tanpa autentikasi. Aset publik `/static/app.css?v=performance-p2-lanes-20261031-r1` identik secara byte dengan release. Dashboard utama tetap menyajikan label Indonesia dan kartu guidance sebelumnya.
- `GET /api/v3/live-root`: `primary4_active=true`, M37 `omitted_without_reason_count=0`, `selected_count=3` pada waktu pemeriksaan (observasi, bukan target/performance). Service Web aktif; BE dan LIVE tetap tidak diberi otoritas.
- **Release produksi aktif:** `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-performance-p2-b0ec913f-20261031`.
- **Rollback tersedia:** `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-performance-p1-bf87c70a-20261031`.
- Receipt read-back via SentinelX: `/home/coin_screener_v4_0_0_rc1_1/presentation/deployments/web-performance-p2-b0ec913f-20261031-receipt.json`, `status=PASS_PERFORMANCE_P2_DEPLOYED_VERIFIED`, `focused_tests=23_PASS`, `public_CSS_HTTP_PARITY=PASS`, `private_JS_HTML_TRUSTED_DISK_GIT=PASS`, `protected_JS_API_HTTP_401=PASS`, `M37_omission_guard=0`, `trading_mutation=NO`.

## Status dan pekerjaan selanjutnya

| Plan | Status |
| --- | --- |
| P1 — Bahasa Indonesia/filter/KPI | PASS dan deploy di sesi sebelumnya |
| **P2 — Perbandingan bukti kinerja FAST/MEDIUM/SWING** | **PASS dan deployed** |
| P3 — Riwayat sinyal + mobile | BELUM |
| P4 — Audit visual/aksesibilitas desktop/mobile | BELUM |

**Batas verifikasi:** Dashboard Performance memerlukan sesi login yang tidak tersedia dalam audit ini. Tidak ada screenshot aktual atau pemeriksaan sentuh/viewport desktop-mobile setelah login; kemampuan tampilan dinilai dari source, DOM fixture, CSS breakpoint dan source parity. P3/P4 tetap terpisah sesuai aturan satu perbaikan per sesi (maksimal 20–30 menit).
