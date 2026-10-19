# P0 — Isolasi warning histori Pine HHLL 5/5 (tanpa mengubah BS aktif)

**Tanggal:** 19 Oktober 2026, waktu operasional WIB.
**Change ID:** \`BS_P0_PINE_HISTORY_WARNING_ISOLATION_20261019\`
**Base:** PR draft #1309, commit \`42b77453c53da9d411dfb0a43a12537a5c3a4bef\`.
**Scope:** hanya peringatan Pine HHLL v6, bukan rangkaian Demand/Ranging/Entry–SL dan bukan produksi. Baseline tetap sumber pengguna dari \`hh-script(1).md\`, versi logging SHA-256 \`afb71931985e4f80c93da23449eb8d87a3e662521008d0ac6b8d20c7324cf63a\`.

## Masalah dari compiler Pine TradingView asli

Operator melaporkan warning berikut dari script yang **sukses disimpan**, tetapi masih menimbulkan warning, bukan bukti bahwa logic benar:

1. **Line 118:** tuple \`[fp1, fp2, fp3, fp4] = findprevious()\` di dalam \`if\` membuat empat *local shadowing variables* atas \`float fp1–fp4\` yang lebih dulu dideklarasikan di parent scope. Ini bukan otomatis salah label karena b–e mengonsumsi nilai lokal di blok yang sama. Mengubah tuple \`=\` menjadi \`:=\` bukan penyelesaian sintaks tuple v6.
2. **Line 52–57:** empat ekspresi \`zz/hl\` berisi delapan \`ta.valuewhen(..., 1)\` yang dipanggil secara **kondisional** oleh short-circuit/ternary. History internal function call dapat tidak kontinu; warning langsung relevan dengan label.
3. **Line 118:** \`findprevious()\` hanya dipanggil ketika \`hl\` tidak NA, walaupun fungsi menggunakan \`hl[x]\` dan \`zz[x]\`; seri lokal historinya dapat tidak kontinu. Peringatan konsistensi bukan sekadar kosmetik.

Dokumentasi TradingView Pine v6 yang dikonfirmasi:
- [CW10003 — function should be called on each calculation](https://www.tradingview.com/pine-script-docs/errors/CW10003/)
- [Variable declarations — shadowing and tuple declarations](https://www.tradingview.com/pine-script-docs/language/variable-declarations/)
- [Execution model — historical time series in scopes](https://www.tradingview.com/pine-script-docs/language/execution-model/)

## Tiga varian terkontrol, tidak otomatis dianggap benar

Semua berdasarkan *script Pine Logs asli* yang sama. TF as-of GMXUSDT Spot 15M cutoff original READY 2026-10-15 12:42:59 UTC tetap dipertahankan; log tetap memiliki \`BS_P0_HHLL\` dan \`BS_P0_SUMMARY\` dengan \`pivot_open_ms\`, \`confirm_close_ms\`, \`price=zz\`, \`a–e\`, \`lb/rb\`, serta penanda \`variant\` baru. Rumus asli \`_hh\`, \`_hl\`, \`_ll\`, \`_lh\` disalin byte-identik ke masing-masing file. Source original \`hh-script(1).md\` **tidak ditimpa**.

| Tahap | File di research/pine | Perlakuan source dan warning yang dituju |
|---|---|---|
| Baseline | \`bs_p0_hhll_tv5x5_pine_logs_basic_20261019.pine\` | Tetap utuh, ada bukti log GMX awal dari operator |
| A | \`bs_p0_hhll_shadow_only_logs_20261019.pine\` | Hilangkan shadow parent \`fp1–4\`; tetap panggil \`findprevious()\` secara kondisional; **tidak** ubah \`ta.valuewhen()\` |
| B | \`bs_p0_hhll_valuewhen_global_logs_20261019.pine\` | A + 8 panggilan \`ta.valuewhen\` dipindah ke lokasi global tanpa ternary, masing-masing dipanggil setiap bar, ditempatkan tepat sebelum tahap mutasi \`zz/hl\` bersangkutan |
| C | \`bs_p0_hhll_full_history_global_logs_20261019.pine\` | B + \`findprevious()\` dievaluasi global setiap bar; assignment \`a–e\` tetap hanya jika \`not na(hl)\` |

**Catatan kritis:** B dan C **bukan refactor yang dijamin equivalen** terhadap baseline. Memindahkan fungsi ber-histori ke global mungkin memperbaiki konsistensi sekaligus mengubah keputusan ZigZag. Empat rumus label sama **tidak membuktikan 15 output Pine akan tetap sama**. A diharapkan tidak mengubah label tetapi juga masih harus diperiksa saat dieksekusi di TradingView.

Pemanggilan \`ta.valuewhen()\` dipisahkan menjadi **empat pasang** \`p0vwHl1–4\` dan \`p0vwZz1–4\`; ini mempertahankan urutan sumber setelah tiap mutasi \`zz\`/ \`hl\`, bukan menggabungkannya menjadi satu hasil yang berpotensi dibaca sebelum mutasi yang semestinya. Tujuannya memastikan warning hilang dengan perubahan perilaku yang dapat diisolasi.

## Bukti, pengujian, dan batasan

Manifest \`research/fixtures/bs_p0_pine_history_warning_isolation_20261019.json\` memuat SHA-256 baseline dan setiap file varian. Tes \`tests/test_bs_p0_pine_history_warning_isolation_20261019.py\` memeriksa 15 kontrak asli, termasuk rekonstruksi varian A dari baseline dengan hanya perubahan shadow/tanda log, kedelapan panggilan \`ta.valuewhen\` berada global, \`findprevious()\` hanya global pada varian C, rumus HHLL asli identik, cutoff dan log utuh serta tidak ada \`strategy.entry/exit\`. Pada worktree: **23 PASS** termasuk delapan test original Pine Logs dari P0 #1309. Hasil regresi, governance, dan dokumentasi harus mengacu pada **commit Git final** PR ini.

**Belum dilakukan:** kompilasi script A/B/C di TradingView, penerimaan Pine Logs independen dari masing-masing varian, *event-by-event* perbandingan terhadap **baseline Pine asli 15 events** dan **komparator BS 27 events** pada GMX. Perbandingan sebelumnya menemukan **5 klasifikasi berbeda pada pivot yang sama dan 12 event BS tambahan**; ini hipotesis diagnostik yang belum dinyatakan terselesaikan. **Jangan menganggap hilangnya warning = paritas HHLL tercapai.** Paket eksperimen tidak mengubah owner BS Python, ZigZag canonical, atau aturan tiga ranging.

## Prosedur operator TradingView Basic — tanpa CSV berbayar

1. Untuk chart \`BINANCE:GMXUSDT\` Spot TF \`15m\`, gunakan **masing-masing script A → B → C sebagai personal indicator** tersendiri di Pine Editor. Input default \`lb=5\`, \`rb=5\`, \`max_lookback=300\`, start 13 Oktober UTC dan cutoff 15 Oktober 2026 12:42 UTC jangan diubah. Sebaiknya uji bergantian satu script saja agar Pine Logs tidak bercampur.
2. Periksa status kompilasi dan warning tiap tahap: A seharusnya menghapus shadow \`fp\` tetapi warning history lain masih mungkin muncul; B ditujukan menghapus warning \`ta.valuewhen\`; C ditujukan menghapus juga warning \`findprevious\`. Bila ada warning tersisa, kirim pesan persisnya, jangan mengubah rumus sendiri.
3. Buka Pine Logs, salin **seluruh \`BS_P0_HHLL\` + \`BS_P0_SUMMARY\`** tiap varian ke tiga file TXT terpisah. Jangan gunakan hasil BS untuk membuat log Pine pengganti.
4. Bandingkan source-to-source pada exact \`label\`, \`price\`, \`pivot_open_ms\`, \`confirm_close_ms\`, \`a–e\` untuk mengisolasi **A−baseline**, **B−A**, **C−B**, kemudian bandingkan B/C ke komparator BS. Jika jumlah logs terpotong limit, jangan klaim baseline setara.
5. Hanya setelah log nyata tersedia, interpretasikan label berubah sebagai consequence fix atau mismatch Pine/BS; **tidak boleh langsung patch canonical** atau memberi WAIT/SKIP baru.

**STOP / rollback:** Draft riset, tidak merge dan tidak deploy. No READY/WAIT, SL/TP/PAPER/Telegram/BE/LIVE, services/timers, scheduler, risk, sistem range/demand; tidak membuat blocker pada \`NO_VALID_RANGE\` ataupun \`NO_BASE\`. Close PR untuk rollback riset. S10 production tetap NO-GO.
