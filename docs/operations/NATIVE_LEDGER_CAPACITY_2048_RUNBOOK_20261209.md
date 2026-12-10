# Runbook Kapasitas — Native WATCH Ledger ke 2048 Segmen

**Tanggal:** 2026-12-09
**Status:** `IMPLEMENTED ON BRANCH ledger-capacity-2048-20261210 / NO DEPLOY`
**Target:** `MAX_SEGMENTS = 2048` (alarm 80% = 1638, batas keras 2048)
**Dasar:** generator sintetis A4c bertanda tangan valid; sandbox `/var/tmp/ledger_next_20261209_capacity`
(dihapus setelah pengukuran). Disk tersedia di awal **195 GB**; pemakaian benchmark ±250 MB; bersih.

> Implementasi ada di branch `ledger-capacity-2048-20261210` (PR terpisah). Konstanta di
> produksi **belum berubah**; deploy menunggu persetujuan operator dan **setelah** wrapper v2
> serta Tahap 1 anchor (lihat §7 dan §9).

---

## 1. Mengapa 2048

Proyeksi skrip status baru (mtime gap, earliest-of-windows):

| Target | Tanggal headline | Basis |
|---|---|---|
| 410 (alarm 80% dari 512) | **2027-03-06** | median 3 hari 6,38 jam |
| 512 (batas keras) | **2027-04-02** | median 3 hari 6,38 jam |

Dengan laju **3,76 segmen/hari**, alarm 410 tiba sekitar **2027-03-06** dan batas 512 sekitar
**2027-04-02**. Tanggal alarm paling awal = **2027-03-06**; itulah tenggat perencanaan.
Menaikkan cap ke 2048 memberi ruang sampai sekitar **2028-02** pada laju yang sama
(2048−82 = 1966 segmen ÷ 3,76 ≈ 523 hari).

## 2. Benchmark sandbox (A4c, receipt 2 KB, 40 record/segmen)

> **Label skala (wajib dibaca):** tabel §2 adalah **uji skala JUMLAH berkas**, bukan uji byte
> produksi. Segmen sintetis kecil (299 × 2 KB + 2 × 33 B per segmen) menghasilkan ledger
> **80 MiB @1024 / 160 MiB @2048** — sekitar **1/100** dari ledger produksi 8 MB/segmen.
> Angka waktu di tabel ini **tidak boleh** dipakai langsung untuk kapasitas produksi; lihat §2a
> untuk ekstrapolasi byte yang eksplisit sebagai ekstrapolasi.

Sumber angka: `test-runs/capacity-bench-1024-2048-20261209.json`.

| Metrik | N=1024 | N=2048 | Catatan |
|---|---|---|---|
| Ukuran ledger (segmen) | 84.161.690 B (80 MiB) | 168.334.490 B (160 MiB) | generator 2 KB; produksi hingga 8 MB/segmen |
| `MAX_MANIFEST_BYTES` saat ini | 2.000.000 B | 2.000.000 B | — |
| **Ukuran manifest** | **501.822 B (25,1% cap)** | **1.003.582 B (50,2% cap)** | ±490 B/entri, linear |
| Peak memori manifest | 1.827 KiB | 3.602 KiB | `tracemalloc` |
| Bootstrap manifest | 2.450 ms | 4.824 ms | baca + hash + tulis |
| Ukuran indeks SQLite | 3.760.128 B | 7.577.600 B | cache turunan |
| Peak memori indeks | 345 KiB | 345 KiB | — |
| Bootstrap indeks | 2.777 ms | 5.596 ms | reconcile |
| Append steady (median 5×) | **19,3 ms** | **37,96 ms** | termasuk stat seluruh segmen |
| Append saat aktif penuh (memaksa seal) | 21,07 ms | 45,77 ms | — |
| Scrub v1 penuh | **862 ms** | **1.690 ms** | 168 MB / 1,69 s ≈ 100 MB/s |
| Stat sweep seluruh segmen | 2,395 ms (2,34 µs/berkas) | **5,085 ms** (2,48 µs/berkas) | biaya stat per append |
| Status scrub | `PASS`, `problems=[]` | `PASS`, `problems=[]` | 82.017 record @2048 |

### 2a. Ekstrapolasi BYTE untuk ledger produksi 2048 × ~8 MB ≈ 16,4 GB

Semua angka di bawah adalah **EKSTRAPOLASI LINEAR**, bukan pengukuran produksi. Dua titik ukur
yang tersedia: scrub v1 **9,4 s @655 MB** (restore drill) dan **25,2 s @4 GB** (A4c 512 segmen),
sha256 **0,79 s @655 MB**, re-seal restore **15,9 s @655 MB**. Ukuran produksi diasumsikan
8 MB/segmen penuh (batas `MAX_BYTES`), sehingga 2048 × 8 MB = **16,4 GB**.

| Operasi | Basis terukur | Laju | Ekstrapolasi 16,4 GB | Catatan |
|---|---|---|---|---|
| Scrub v1 penuh (hash + parse + receipt hash) | 9,4 s @655 MB; 25,2 s @4 GB | 14,4 ms/MB s.d. 6,15 ms/MB | **±101–235 s** | rentang = I/O dingin (basis 655 MB) vs hangat (basis 4 GB); parse JSON mendominasi |
| Scrub prefix-hash (Tahap 1, tanpa parse prefix) | 0,79 s @655 MB | 1,21 ms/MB | **±20 s** (±0,8–1,2 s @82) | ditambah parse tail saja; jika anchor tertinggal jauh, tail mendekati biaya scrub penuh |
| Re-seal restore (`--init-manifest`) | 15,9 s @655 MB | 24,3 ms/MB | **±398 s (±6,6 menit)** | 0,194 s/segmen × 2048 = 397 s (konsisten) |
| Memori puncak manifest | 3,6 MiB @2048 (entri 2 KB) | ±490 B/entri | **< 10 MiB** | ukuran entri manifest tidak tumbuh sebanding ukuran record; indeks SQLite ±345 KiB |
| Ruang disk backup | 16,4 GB ledger | 1× penuh + increment | **≥ 40 GB** (staging restore + salinan lama + margin); usul **60 GB** | `--link-dest` membuat harian/mingguan murah; salinan off-host mengikuti kebijakan operator |

**Margin terhadap timeout wrapper 600 s:** scrub v1 penuh pada 2048 segmen paling lambat
≈ **235 s** (39% dari 600 s), prefix-hash ≈ 20 s. Jadi **timeout 600 s masih memberi margin
≥2,5× hingga 2048 segmen**; tidak perlu dinaikkan untuk target 2048. Re-seal restore (±398 s)
berjalan manual di luar wrapper, juga di bawah 600 s tetapi dengan margin lebih tipis — jangan
menjalankannya di bawah beban I/O berat.

**Pernyataan urutan (tegas):** Tahap 1 anchor **disarankan selesai sebelum ledger melewati
±1.000 segmen** (≈ paruh 2027 pada laju 3,76/hari), tetapi **bukan prasyarat untuk menaikkan
cap**. Menaikkan `MAX_SEGMENTS` ke 2048 tidak bergantung pada Tahap 1; yang bergantung adalah
kenyamanan operasional saat gap anchor besar.

**`MAX_MANIFEST_BYTES` tetap dinaikkan ke 4 MB** (terukur 1,0 MB @2048 dengan entri 2 KB;
4 MB memberi margin ±4×, cukup untuk entri produksi yang lebih besar).

## 3. Inventaris SEMUA konstanta/berkas yang harus berubah

| # | Item | Lokasi (file:baris) | Nilai sekarang | Untuk 2048 |
|---|---|---|---|---|
| 1 | `MAX_SEGMENTS` | `screener_v33/spot_v4/native_watch_ledger_limits_v1.py:27` | `512` | **`2048`** |
| 2 | `MAX_TOTAL_BYTES` (cap L0 snapshot) | `screener_v33/spot_v4/native_watch_ledger_limits_v1.py:34` | `4_500_000_000` | **≥ 18_000_000_000** (2048×8 MB + slack) |
| 3 | `CAPACITY_ALARM_FRACTION` | `screener_v33/spot_v4/native_watch_ledger_limits_v1.py:37` | `0.80` | tetap 0.80 → `CAPACITY_ALARM_SEGMENTS=1638` (derivasi baris 38, otomatis) |
| 4 | `MAX_MANIFEST_BYTES` | `screener_v33/spot_v4/native_watch_ledger_rotation_v1.py:42` | `2_000_000` | **`4_000_000`** (manifest terukur 1,0 MB @2048; beri margin) |
| 5 | `MAX_PARTS` (rollback) | `screener_v33/spot_v4/native_watch_rollback_v1.py:25` | alias `MAX_SEGMENTS` | **tidak perlu literal**; otomatis ikut #1. Test identitas: `tests/test_spot_v4_native_watch_ledger_limits_v1.py:54` |
| 6 | Wrapper `--segment-cap` (repo) | `scripts/ops/spot_v4_native_ledger_scrub_scheduled_v1.py:293` | default `512` | default **`2048`** |
| 7 | Wrapper `--segment-cap` (libexec terpasang) | `/usr/local/libexec/spot-v4-native-ledger-scrub-scheduled-v1.py` (arg default, ±baris 293) | default `512` | default **`2048`** (deploy bersama #6) |
| 8 | Status: alarm hardcoded | `scripts/ops/spot_v4_native_ledger_status_v1.py:276` | `410` | derivasi `CAPACITY_ALARM_SEGMENTS` |
| 9 | Status: target proyeksi | `scripts/ops/spot_v4_native_ledger_status_v1.py:233` | `(410, 512)` | `(1638, 2048)` atau dari limits |
| 10 | Mirror Web: `MAX_BYTES` | `spot_v4_web/native_watch_read_model.py:30` | `8_000_000` | tetap (tidak berubah untuk 2048) |
| 11 | Mirror Web: batas baris tampilan | `spot_v4_web/native_watch_read_model.py:245,287` | `limit=64` | tidak terkait kapasitas segmen; tidak berubah |
| 12 | Test ambang alarm | `tests/ops/test_spot_v4_native_ledger_capacity_alarm_v1.py:100-101` | `409/410/512` literal | parameter dari `limits.CAPACITY_ALARM_SEGMENTS` / `MAX_SEGMENTS` |
| 13 | Test nilai limits | `tests/test_spot_v4_native_watch_ledger_limits_v1.py:32,64,65` | `512`, `410` literal | parameter |
| 14 | Test wrapper | `tests/ops/test_spot_v4_native_ledger_scrub_scheduled_v1.py:72-76` | `segment_cap=512`, `410/512` | parameter |
| 15 | Preflight L3 | `scripts/ops/spot_v4_l3_integrity_preflight_readonly_20261020.py:115` | baca `limits.MAX_SEGMENTS` | otomatis, tidak berubah |
| 16 | Snapshot L0 | `scripts/ops/spot_v4_l0_s8_native_watch_locked_snapshot_v1.py` | baca limits via path | otomatis, tidak berubah |

**Catatan `MAX_PARTS`:** nilainya bukan literal; ia mengimpor `MAX_SEGMENTS` sebagai
`MAX_PARTS`, jadi naik otomatis dan test identitas menjaganya. Jangan menambah literal baru.

## 4. Urutan sesi (1 sesi = 1 modul)

| Sesi | Modul | Isi | Uji |
|---|---|---|---|
| 1 | `native_watch_ledger_limits_v1.py` | #1 `MAX_SEGMENTS=2048`, #2 `MAX_TOTAL_BYTES`, #3 alarm tetap 0.8 | `tests/test_spot_v4_native_watch_ledger_limits_v1.py`, `tests/ops/test_spot_v4_native_ledger_capacity_alarm_v1.py` (diparameterkan) |
| 2 | `native_watch_ledger_rotation_v1.py` | #4 `MAX_MANIFEST_BYTES=4_000_000` | test manifest limit + benchmark N=2048 |
| 3 | `spot_v4_native_ledger_status_v1.py` (PR #1920) | #8/#9 parameter dari limits | `tests/ops/test_spot_v4_native_ledger_status_v1.py` |
| 4 | wrapper repo + libexec | #6/#7 `--segment-cap` default 2048 | `tests/ops/test_spot_v4_native_ledger_scrub_scheduled_v1.py` |
| 5 | parameterisasi test | #12–#14 | seluruh suite terkait |
| 6 (opsional) | mirror Web | #10/#11 diverifikasi tidak berubah | test web read model |

Satu sesi = satu modul; test menyertai modulnya. Jangan gabungkan perubahan konstanta dengan
perubahan perilaku anchor.

## 5. Uji yang wajib

- `MAX_SEGMENTS` tidak boleh lebih kecil dari jumlah segmen yang sudah sealed (rotation
  `_segments` akan menolak segmen di atas cap → tidak terbaca). Uji batas: N=2047 append OK,
  N=2048 append ditolak `NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT`.
- `MAX_TOTAL_BYTES > MAX_SEGMENTS × MAX_BYTES` (test yang sudah ada, nilai baru harus lulus).
- Alarm: `CAPACITY_ALARM_SEGMENTS = 1638`; 1637 → OK, 1638 → ALERT, 2048 → ALERT.
- Manifest N=2048 < `MAX_MANIFEST_BYTES` baru (terukur 1,0 MB < 4 MB).
- Status proyeksi target 1638/2048 dan gap anchor tetap benar.
- Benchmark ulang N=2048 setelah perubahan konstanta (harness yang sama).

## 6. Deploy dan rollback

- Perlu **rilis baru** (kode berubah). Deploy konstanta lebih dulu (sesi 1), lalu wrapper
  (sesi 4), lalu status (sesi 3) — tidak ada urutan ketat antar modul ini, tetapi jangan
  deploy konstanta tanpa test batas.
- Tidak ada migrasi data: segmen 000001–000082 tetap valid; cap hanya gerbang admission.
- **Rollback:** kembalikan konstanta ke 512 **hanya selama jumlah segmen sealed ≤ 512**.
  Setelah ledger melewati 512, rollback `MAX_SEGMENTS` ke 512 membuat segmen >512 tidak
  terbaca (fail closed). Rollback wrapper/status aman kapan saja.
- `MAX_TOTAL_BYTES` rollback aman selama total byte ≤ 4,5 GB.

## 7. Ketergantungan dengan Tahap 1 anchor

**Urutan yang disarankan: Tahap 1 (anchor prefix + GUARD ADVANCE) dulu, lalu kapasitas.**
Alasan:

- Kapasitas memperbesar jarak anchor yang mungkin (`PASS_GROWTH` bisa jauh lebih besar);
  GUARD ADVANCE dan klasifikasi prefix harus sudah ada agar pertumbuhan besar tidak
  disalahartikan sebagai tamper dan agar advance tidak menyahkan kehilangan.
- Keduanya menyentuh scrub/wrapper; menggabungkannya dalam satu deploy memperbesar risiko.
  Pisahkan sesi per modul.

**Tenggat:** alarm paling awal **2027-03-06** (410 segmen). Selesaikan Tahap 1 dan kapasitas
sebelum tanggal itu, dengan buffer minimal satu bulan (target internal **2027-02-01**).
Batas keras 512 sekitar **2027-04-02**; jangan dekati tanpa cap baru.

## 8a. Implementasi di branch (2026-12-10)

| Berkas | Perubahan |
|---|---|
| `screener_v33/spot_v4/native_watch_ledger_limits_v1.py` | `MAX_SEGMENTS=2048`, `MAX_TOTAL_BYTES=18_500_000_000`, `MAX_MANIFEST_BYTES=4_000_000` (baru, sumber terpusat) |
| `screener_v33/spot_v4/native_watch_ledger_rotation_v1.py` | impor `MAX_MANIFEST_BYTES` dari modul limits (literal 2 MB dihapus) |
| `scripts/ops/spot_v4_native_ledger_status_v1.py` | target proyeksi + field alarm diturunkan dari limits (`1638`, `2048`) |
| wrapper repo | alarm memakai `round()` (bukan `ceil`) agar 2048 × 0,8 = **1638**, konsisten dengan limits |
| test | limits/status/alarm diparameterkan untuk cap 512 dan 2048 |

Bukti sandbox (2026-12-10, dihapus setelah diukur):

- `test-runs/capacity-bench-2048-20261210.json` — N=2048: manifest **1.003.582 B** (< 4 MB),
  indeks 7.577.600 B, bootstrap manifest 5.860 ms, append steady median **39,35 ms**,
  scrub **1.792 ms**, `PASS`, 82.017 record.
- `test-runs/capacity-boundary-2048-20261210.json` — 2048 segmen tersegel + aktif
  7.999.900 B: append berikutnya ditolak `ValueError:NATIVE_LEDGER_ARCHIVE_SEGMENT_LIMIT`
  dan panjang aktif **tidak berubah** (`active_unchanged=true`).
- Suite fokus: `67 passed` (rotation, limits, status, alarm 512/2048, wrapper).

## 8b. Rencana rilis + rollback

1. Merge PR kapasitas setelah review; bangun **rilis immutable baru** dari SHA hasil merge.
2. Deploy konstanta lebih dulu; wrapper/status boleh menyusul. Tidak ada migrasi data.
3. Canary read-only: status + scrub pada salinan produksi harus `PASS`, alarm `1638`, target
   proyeksi `1638/2048`; wrapper dengan `--segment-cap 2048`.
4. **Rollback** `MAX_SEGMENTS` ke 512 **hanya selama segmen tersegel <= 512**. Setelah ledger
   melewati 512, rollback membuat segmen >512 tidak terbaca (fail closed) — rollback wrapper/
   status tetap aman kapan saja. `MAX_TOTAL_BYTES` rollback aman selama total <= 4,5 GB.

## 8c. Bukti dan batasan

- Angka benchmark: `test-runs/capacity-bench-1024-2048-20261209.json` (N=1024, 2048).
- Generator 2 KB/record, 40 record/segmen → ukuran absolut lebih kecil dari produksi
  (8 MB/segmen). Tabel §2 = **uji skala jumlah berkas** (160 MiB @2048); angka byte/waktu
  produksi di §2a adalah **ekstrapolasi linear** dari 655 MB/4 GB, bukan pengukuran.
- Tidak ada pengukuran produksi pada 1024/2048; tidak ada perubahan produksi.
- `MAX_MANIFEST_BYTES` tetap dinaikkan ke **4 MB**; jangan menurunkannya ke 2 MB karena
  manifest terukur 1,0 MB @2048 hanya menyisakan margin ±2×.
