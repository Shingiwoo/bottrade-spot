# Draf Tiket Unfreeze — Backup Native Ledger (Kelas D) v3

**Tanggal:** 2026-12-09
**Status:** `DRAFT / NOT APPROVED / NO RUNTIME CHANGE`
**Kelas perubahan:** D (kapabilitas baru: unit/timer backup + tujuan penyimpanan baru)
**Pemohon:** Buffy (agen), atas temuan audit read-only
**Menggantikan:** draf v2 (2026-12-09) — lihat §8 dan §9
**Bukti baru:** `test-runs/option-c-20261209.json` (C2), pembacaan kode owner lock (C1)

---

## 1. Temuan audit (read-only, 9 Des 2026)

| Diperiksa | Hasil |
|---|---|
| Unit/timer systemd bernama backup/restic/borg/rclone/snapshot | Tidak ada (hanya `dpkg-db-backup.timer` milik OS) |
| Cron (`/etc/cron.d`, `cron.daily`, `cron.weekly`) | Tidak ada job backup ledger |
| Biner backup | Hanya `rsync`; `restic`, `borg`, `rclone`, `zfs` tidak terpasang |
| Mount tambahan (`/proc/mounts`) | Tidak ada volume/off-host khusus backup |
| **Filesystem** | Ledger, `/var/tmp`, `/mnt/spot/backup`, `/mnt/spot/research/ops_audit_receipts`, dan `/opt` semuanya di **`/dev/sda1` (ext4)** — satu device |
| Salinan artefak ledger | Tidak ada. Yang ada hanya anchor + receipt audit (kecil, bukan salinan data) |
| `/mnt/spot/backup` | Backup kode/unit/receipt, **bukan** data ledger, dan **satu disk** dengan ledger |

**Kesimpulan:** ledger native (82 segmen / **655.035.663 B** / 21.397 record sealed + aktif per 9 Des)
hanya ada di satu direktori pada satu disk (`/dev/sda1`). Tidak ada salinan terjadwal, tidak ada
salinan off-host, dan tidak ada uji restore.

**Dampak:** kehilangan disk/korupsi filesystem = kehilangan seluruh riwayat receipt native.
Scrub + anchor mendeteksi kerusakan, tetapi tidak dapat memulihkan data.

**Koreksi angka:** laju rotasi terukur **median 6,38 jam (3 hari) / 6,93 jam (7 hari)** — bukan
"±11–13 jam". Ukuran terukur **655 MB** — bukan "701 MB". Proyeksi 410/512: 2027-03-06…03-17 /
2027-04-02…04-16 (median gap) atau 2027-03-28 / 2027-05-01 (skrip status).

## 2. Lingkup usulan

### 2.1 Off-host WAJIB (E1)

Karena `/mnt/spot/backup` **satu device** dengan ledger, salinan lokal saja **tidak** melindungi
dari kegagalan disk/filesystem. Maka:

- Salinan lokal (`rsync --link-dest`) hanya **tahap 1** dan harus dinyatakan eksplisit sebagai
  **tidak melindungi dari kegagalan disk**.
- **Off-host adalah syarat wajib** untuk tiket ini: salinan ke host/tujuan terpisah (rsync/ssh,
  rclone, atau storage eksternal). Kredensial/tujuan disediakan operator; agen tidak membaca,
  meminta, atau menyimpan kredensial.

### 2.2 Isi yang disalin (E2)

**Disalin:**
- `native_pattern_lane_watch_receipts.part-*.jsonl` (segmen sealed)
- `native_pattern_lane_watch_receipts.jsonl` (aktif; lihat RPO §2.3)
- `native_ledger_meta/segment_manifest.json` **sebagai bukti** (bukan untuk dipasang kembali)
- anchor aktif `native-ledger-manifest-anchor.json` **sebagai bukti**

**TIDAK disalin:**
- `native_ledger_meta/receipt_index.sqlite3` — **cache turunan**; menyalin SQLite yang hidup
  berisiko menghasilkan salinan tidak konsisten, dan indeks akan dibuat ulang saat restore.
  Dihapus dari lingkup.
- `.env`, token, chat ID, state trading, events/latest/rank (non-native).

### 2.3 RPO segmen aktif (E3) — tiga opsi, rekomendasi Opsi C

Segmen sealed disalin lebih dulu. Untuk segmen **aktif**:

| Opsi | Cara | Kehilangan maksimum | Dampak | Status uji |
|---|---|---|---|---|
| **A. Di bawah flock writer** | ambil `.stage_provenance.lock` (`flock LOCK_EX`) | 0 record baru selama lock | menahan siklus writer; lock owner **blocking tanpa timeout** (C1) | baca kode, tidak diuji runtime |
| **B. Tanpa lock, aktif apa adanya** | salin aktif tanpa pemotongan/verifikasi | hingga 1 segmen ≈ **6–7 jam** bila tail robek membuat salinan ditolak | sederhana | tidak diuji terpisah |
| **C. Tanpa lock, prefix konsisten** | catat `S`, baca tepat `S` byte, potong di newline terakhir, parse + `receipt_id`, retry | ≈ record yang ditambahkan **selama jendela salin aktif** (sub-detik, bukan jam) | tidak mengganggu writer; butuh retry | **240/240 valid** (C2) |

**Rekomendasi: Opsi C** untuk segmen aktif, dengan segmen sealed disalin lebih dulu.
Ia tidak menahan writer, tidak butuh akses tulis ke lock owner, dan terbukti selalu
menghasilkan prefix yang valid dan lengkap terhadap titik mulai salinan.

### 2.3a Hasil C1 — perilaku lock owner (statik)

Kode pemilik: `scripts/spot_v4_unified_opportunity_v1.py` (baris 368–379) dan
`scripts/ops/spot_v4_l3_native_functional_rollback_writer_v1.py` (baris 245–256).

- Akuisisi memakai `fcntl.flock(fd, fcntl.LOCK_EX)` — **blocking**, **tidak** `LOCK_NB`.
- **Tidak ada timeout** dan **tidak ada diagnostik busy**: proses menunggu diam di dalam `flock`.
- File lock dibuka `os.open(..., O_RDWR|O_CREAT|O_NOFOLLOW, 0o600)`; bila path tidak aman
  (`OSError`) dicetak `STAGE_LOCK_PATH_UNTRUSTED` dan keluar 2.
- Lock dilepas otomatis oleh kernel saat proses pemegang mati (tidak ada lock basi).

**Kesimpulan Opsi A:** aman untuk **konsistensi** (eksklusif, tidak ada baca torn), tetapi
karena blocking tanpa timeout, proses backup yang macet dapat menahan writer **tanpa batas**.
Opsi A hanya layak dengan (a) timeout eksternal yang membatasi hold ke beberapa detik,
(b) percobaan `LOCK_EX|LOCK_NB` + retry + diagnostik `OWNER_BUSY`, dan (c) unit berjalan
sebagai `spotv4bs`. Tanpa itu, **jangan** pakai Opsi A.

Catatan: `spot_v4_l0_s8_native_watch_locked_snapshot_v1.py` sudah memakai pola
`LOCK_SH|LOCK_NB` + `OWNER_BUSY`; pola itu bisa diadopsi bila kelak Opsi A dipilih.

### 2.3b Hasil C2 — sandbox Opsi C (240 iterasi)

Harness: `option_c_prefix_copy_20261209.py`; jaket sandbox `/var/tmp/ledger_next_<ts>/optionc`
(dihapus setelah uji). Writer thread terus append receipt **30 KB**; rotasi tiap 40 receipt.

| Metrik | Hasil |
|---|---|
| Iterasi salinan | **240** |
| Salinan valid | **240/240** |
| Retry | **0** (tidak ada salinan gagal) |
| `receipt` selesai sebelum salinan mulai tetapi hilang | **0** |
| Pelanggaran subset (baris di salinan tapi bukan di ledger) | **0** |
| Iterasi torn tail (buatan + terdeteksi) | **8** |
| Race truncate+append di tengah salinan | **8** (4 pra-salain + 4 mid-copy) |
| Durasi | **1,09 s** untuk 240 iterasi |
| Sandbox dibersihkan | **ya** (`/var/tmp` kembali, tidak ada loop/mount) |

Kesimpulan: dengan membaca tepat `S` byte dan memotong di newline terakhir, setiap salinan
adalah prefix utuh; torn tail dan truncate+append tidak menghasilkan baris rusak atau record
hilang. Biaya RPO nyata adalah record yang ditambahkan setelah `S` direkam (jendela salin aktif),
bukan hingga satu segmen. Retry disediakan tetapi tidak terpicu pada uji ini.

### 2.3c Hasil A3 — jalur retry deterministik (wajib sebelum deploy)

Harness: `a3_option_c_retry.py` (sandbox `/var/tmp/ledger_next2_<ts>/a3_run`, dihapus).
Kerusakan disuntikkan **deterministik** dengan membalik satu byte di tengah salinan pada
fungsi baca (bukan race acak), sehingga `receipt_id` gagal diverifikasi.

| Kasus | Iterasi | Terdeteksi | Retry | Hasil |
|---|---|---|---|---|
| RECOVER: rusak pada percobaan pertama saja | 60 | 60 | 60 | **60/60** salinan akhir valid + subset ledger |
| EXHAUST: rusak pada setiap percobaan | 60 | 300 (5×60) | 240 | **60/60 gagal keras**, 0 salinan buruk tersisa |

- Salinan hanya ditulis ke berkas **setelah** verifikasi; percobaan gagal menghapus berkas.
- EXHAUST berhenti di batas retry (5) dan **tidak** menulis salinan apa pun — tidak ada
  salinan buruk yang ditinggal diam-diam.
- **Syarat produksi: A3 wajib lulus ulang pada host/implementasi final sebelum tiket
  dieksekusi.** Hasil di atas adalah bukti sandbox, bukan uji produksi.

### 2.4 Verifikasi pasca-salin (E4)

1. Bandingkan `sha256` tiap segmen salinan dengan **manifest backup**.
2. Bandingkan juga dengan **manifest/anchor produksi terakhir** yang diketahui (bukan hanya
   manifest yang ikut tersalin — itu bisa ikut rusak). Catat batas anchor v1: hanya komitmen
   keseluruhan manifest.
3. **Uji negatif wajib:** ubah 1 byte pada satu berkas salinan → verifikasi harus **gagal**
   (exit non-zero) dan menandai segmen tersebut. Kembalikan/perbaiki salinan setelah uji.
4. **Uji restore** memakai `NATIVE_LEDGER_RESTORE_RUNBOOK.md` **v2** pada salinan, minimal sekali
   setelah implementasi; hasil wajib scrub `PASS`.
5. Segmen aktif: tolak salinan yang tidak berakhir newline (atau tandai `ACTIVE_TORN_TAIL` dan
   jangan gunakan sebagai sumber restore tanpa repair).

### 2.5 Retensi dan jadwal (usulan)

- Retensi: 7 harian + 4 mingguan (dapat disesuaikan operator), off-host.
- Jadwal usul: **03:45** (setelah scrub 03:17 ± 10 menit), agar anchor/status sudah terbaru.
- Ruang: salinan lokal `--link-dest` hemat ruang; off-host mengikuti kebijakan operator.

## 3. Yang TIDAK termasuk

- Tidak ada perubahan pada writer, scrub, anchor, unit scrub, rilis, atau isi ledger produksi.
- Tidak ada penambahan sumber data/trading, READY/PAPER/Telegram/BE/LIVE.
- Tidak ada pembacaan `.env`, token, chat ID, atau kredensial; tidak ada permintaan kredensial.
- Tidak menyalin `receipt_index.sqlite3` (lihat E2).

## 3a. Tujuan off-host (usulan implementasi)

- **rsync via SSH** ke host kedua dengan **kunci khusus terbatas**: `from="<host-backup>"`,
  `command="rsync --server ..."`, `no-pty`, `no-port-forwarding`, `no-agent-forwarding`,
  direktori tujuan terbatas. Agen **tidak meminta, membaca, atau menyimpan** kredensial;
  operator yang memasang kunci dan path.
- Salinan lokal `--link-dest` tetap tahap 1 dan **tidak** melindungi dari kegagalan disk.
- Run harus gagal terlihat (exit non-zero) bila off-host tidak terjangkau; jangan diam-diam
  hanya lokal.

## 4. Bukti delta yang harus disiapkan sebelum deploy

- SHA unit + skrip backup yang diuji = SHA yang dideploy.
- Log run pertama (exit 0) + ringkasan `sha256` salinan + jumlah segmen/record.
- Uji negatif: 1 byte diubah → verifikasi gagal (keluaran persis).
- Uji restore pada salinan → scrub `PASS` setelah re-seal (runbook v2).
- Bukti off-host: salinan benar-benar berada di device/host berbeda (`findmnt`/`df` tujuan).
- Receipt: `/mnt/spot/research/ops_audit_receipts/YYYY-MM-DD_M##_D.md`.

## 5. Rollback satu langkah

`systemctl disable --now <unit>.timer` + hapus unit/drop-in; direktori salinan boleh dibiarkan
(tidak memengaruhi runtime). Tidak ada perubahan pada ledger/anchor produksi.

## 6. Keputusan yang diminta operator (E5)

- [ ] Setujui Kelas D (Unfreeze Ticket) untuk backup terjadwal.
- [ ] Konfirmasi **A3 lulus** pada implementasi final (retry deterministik + gagal keras).
- [ ] Setujui **RPO aktif Opsi C** (rekomendasi), atau pilih A/B dengan konsekuensinya.
- [ ] **Tujuan off-host** (wajib): host/path/storage + kunci SSH terbatas; kredensial diisi
      operator, bukan agen.
- [ ] Retensi (harian/mingguan) dan kebijakan penghapusan.
- [ ] Jendela waktu run (usul 03:45) dan batas durasi; apakah jendela boleh tumpang tindih
      dengan append writer (Opsi C: ya).
- [ ] Setuju bahwa salinan lokal saja **tidak** melindungi dari kegagalan disk.
- [ ] Setuju bahwa `receipt_index.sqlite3` tidak disalin (cache).

## 7. Risiko yang tersisa bila tiket disetujui

| Risiko | Mitigasi |
|---|---|
| Salinan aktif robek | verifikasi newline + tolak/repair; atau Opsi A |
| Anchor v1 tidak membuktikan prefix | verifikasi ganda manifest+anchor; v2 (desain terpisah) menutupnya |
| Off-host tidak tersedia saat run | run gagal terlihat (exit non-zero); jangan diam-diam hanya lokal |
| Restore dari backup lebih pendek dari anchor | runbook v2 §2a: berhenti + pengakuan operator + arsip anchor |

## 8. Diff ringkas v1 → v2 → v3

| Butir | v1 | v2 | v3 |
|---|---|---|---|
| Off-host | "opsional" | **WAJIB** (satu device dengan ledger) | idem + usulan rsync/SSH kunci terbatas |
| `receipt_index.sqlite3` | termasuk | **dihapus** dari lingkup (cache) | idem |
| RPO aktif | tidak dibahas | dua opsi (flock vs ≤1 segmen) | **tiga opsi** + hasil C1/C2, rekomendasi **C** |
| Verifikasi | vs manifest backup | + manifest/anchor produksi + uji negatif + restore v2 | idem |
| Keputusan operator | tujuan/retensi/jendela | + RPO aktif | + setujui C, kunci SSH, tumpang tindih writer |
| Angka | 701 MB, 11–13 jam | 655 MB, 6,4–6,9 jam (terukur) | idem |

## 9. Delta v2 → v3

- Menambah **Opsi C** (prefix konsisten tanpa lock) dan merekomendasikannya.
- Menambah **C1**: lock owner `LOCK_EX` blocking, tanpa timeout/diagnostik; batas keamanan Opsi A.
- Menambah **C2**: 240/240 salinan valid, 0 hilang, 0 retry, 8 race mid-copy, 1,09 s.
- Menambah §3a usulan off-host rsync/SSH dengan kunci terbatas.
- Status tetap **DRAFT**; tidak ada unit/timer/backup yang dibuat.

## 10. Delta v3 → v3.1 (2026-12-09, sesi lanjutan)

- Menambah §2.3c: uji retry **deterministik** (splice 1 byte di tengah salinan) —
  RECOVER 60/60 valid, EXHAUST 60/60 gagal keras tanpa salinan buruk.
- Menjadikan A3 **syarat produksi** (bukan sekadar bukti).
- Menambah **`/root/ops_scratch_20261125/` ke lingkup backup**: dokumen/runbook kritis,
  skrip harness, dan `test-runs/` yang menjadi bukti audit saat ini hanya ada di disk
  yang sama dengan ledger. Yang disalin: `doc/`, `*.py` harness, `test-runs/*.json`
  ringkas (bukan seluruh dump), dan `BOTTRADE_SPOT_LEDGER_LIMIT_FINDINGS_20261201.md`.
  Tidak ada rahasia di lingkup ini; scan rahasia dilakukan sebelum commit dokumen.
