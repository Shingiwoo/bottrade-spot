# Desain: Anchor Prefix-Aware untuk Native WATCH Ledger (v2)

**Tanggal:** 2026-12-09
**Status:** `DESIGN_ONLY / NO CODE CHANGE / NO RUNTIME CHANGE`
**Kelas usulan:** C untuk TAHAP 1 (membaca/mengklasifikasi), D bila TAHAP 2 (auto-advance) disetujui
**Menggantikan:** draf 2026-12-09 (v1) — lihat §9 untuk diff
**Dasar bukti:** `test-runs/phase2-destructive-20261209.json`, `test-runs/extra-tests-20261209.json`,
`test-runs/restore-drill-20261209.json`, `BOTTRADE_SPOT_LEDGER_PHASE2_PHASE3_REPORT_20261209.md` v2.

> Dokumen ini **tidak** mengimplementasikan apa pun. Tidak ada kode, unit, timer, ledger,
> atau anchor yang diubah. Implementasi menunggu persetujuan operator.

---

## 1. Ringkasan masalah (terukur)

| Aspek | Kondisi 9 Des 2026 |
|---|---|
| Cakupan scrub v1 | Semua segmen 1..N: `sha256`, parse + `receipt_id`, field manifest, rantai `previous_segment_sha256`, baris aktif |
| Biaya terukur | 82 segmen / 655.035.663 B / 21.397 record sealed + aktif ≈ **9,4 s** (restore drill v2); run terjadwal 11,6 s |
| Anchor v1 | 450 B; hanya `manifest_sha256` seluruh array + `last_segment_sha256` |
| Rotasi nyata | median **6,38 jam** (3 hari) / **6,93 jam** (7 hari, di luar jeda 21 hari Nov 12–Des 3); **bukan** 11–13 jam |
| Kapasitas | 655 MB pada 82 segmen; `MAX_BYTES` 8 MB/segmen; `MAX_SEGMENTS` 512; alarm 410 |
| Proyeksi 410/512 | 2027-03-06…03-17 / 2027-04-02…04-16 (median gap), atau 2027-03-28 / 2027-05-01 (skrip status, median bucket harian) |

Konsekuensi anchor v1: **setiap rotasi sah** mengubah `manifest_sha256` → `WARN|ANCHOR_STALE`
sampai `--advance-anchor` manual. Dengan rotasi ~6–7 jam, scrub harian hampir selalu WARN.
Operator lalu rutin advance → risiko **rubber-stamping**.

## 2. Threat model eksplisit (D1)

`receipt_id` adalah **hash isi baris** (`sha256` dari body tanpa field `receipt_id`), **bukan tanda
tangan kriptografis**. Tidak ada kunci privat, tidak ada otentikasi identitas penulis. Siapa pun
dengan hak tulis dapat membuat baris yang hash-nya konsisten. Karena itu jangan menyebutnya
"signature"; dokumen ini memakai "receipt hash".

### 2.1 Terdeteksi oleh anchor v2

| Serangan | Deteksi |
|---|---|
| Mengubah 1 byte pada segmen yang sudah di-anchor | `ALERT_PREFIX_TAMPERED` (sha256 prefix ≠ anchor), walau manifest di-rebuild |
| Menghapus segmen yang sudah di-anchor | prefix length/`segment_id` gap → `ALERT_PREFIX_MISSING_OR_GAP` |
| Menyisipkan/mengganti segmen lama dengan isi lain yang valid | sha256 prefix berbeda → `ALERT_PREFIX_TAMPERED` |
| Menyusun ulang manifest dari data yang diubah | tidak menolong: prefix dibandingkan langsung ke anchor, bukan ke manifest |
| Anchor v2 korup/tak terbaca | fail closed (`ALERT_ANCHOR_UNREADABLE`), tidak pernah diganti otomatis |
| Menghapus segmen tail setelah anchor | `segment_count` < prefix length → `ALERT_PREFIX_MISSING_OR_GAP` |

### 2.2 TIDAK terdeteksi

| Kondisi | Sebab |
|---|---|
| **Pemalsuan koheren pada tail sejak anchor terakhir** | tail belum punya komitmen eksternal; receipt hash bisa dihitung ulang. Tail diverifikasi penuh terhadap manifest saat ini, tetapi manifest bisa direbuild bersama data. |
| **Penyerang dengan hak root** | dapat menulis ulang anchor v2, ledger, manifest, dan state scrub sekaligus. Anchor hanya melindungi dari perubahan data/manifest tanpa kontrol anchor; bukan dari root yang berniat jahat. |
| Rollback seluruh direktori (ledger + manifest + anchor) ke snapshot lama yang konsisten | tidak ada counter monotonic eksternal (mis. hardware monotonic counter / remote append-only log). |
| Kehilangan yang "disahkan" operator | `--advance-anchor` menerima ledger lebih pendek secara diam-diam (temuan L5); kontrol manual §2a runbook yang menahan. |

**Kesimpulan threat model:** v2 mempersempit jendela dari "seluruh riwayat" menjadi "tail sejak
anchor terakhir", dan membuat penulisan ulang segmen lama *tidak bisa* menyamar sebagai
pertumbuhan. Ia tidak memberi jaminan terhadap root atau pemalsuan tail koheren; itu di luar
lingkup dan harus dinyatakan begitu kepada operator.

## 3a. TAHAP 1 FINAL — v1-compatible (KEPUTUSAN OPERATOR 2026-12-09)

> **K1:** Tahap 1 memakai **skema anchor v1 APA ADANYA**. Scrub menghitung prefix-hash entri
> `manifest[:k]` dengan `k = anchor.segment_count` (terbukti 7/7 cocok pada B1) + **GUARD
> ADVANCE** (`--acknowledge-loss`). Skema v2 (array prefix per segmen, §3) **DITUNDA**.
> Sesi ini hanya spesifikasi; kode scrub = sesi berikutnya, setelah wrapper v2 dideploy.

### B1. Algoritma Tahap 1 (compare-only, default tidak menulis)

Input: `root` (ledger), `anchor_dir` berisi `native-ledger-manifest-anchor.json` v1.

1. Baca anchor v1. Bila tak terbaca/korup → `ALERT` `ANCHOR_UNREADABLE` (fail closed); jangan
   pernah mengganti anchor. Bila anchor tidak ada → perilaku v1 sekarang (buat sekali) tetap.
2. `k = anchor.segment_count`; `N = len(manifest["segments"])`.
3. **Bila `k > N`** → `ALERT` `ALERT_LEDGER_SHORTER_THAN_ANCHOR:<N>/<k>`; tidak menulis apa pun.
   (Ini menutup L5 pada jalur compare; guard advance menutup jalur tulis.)
4. **Bila `k <= N`:** hitung `sha256` kanonik `manifest[:k]` — fungsi hash yang **sudah ada** di
   scrub v1: `hashlib.sha256(json.dumps(entries[:k], sort_keys=True, separators=(",",":"),
   allow_nan=False).encode()).hexdigest()`. Bandingkan dengan `anchor.manifest_sha256` **dan**
   `anchor.last_segment_sha256` dengan `manifest[:k][-1]["sha256"]` (bila `k>0`).
   - Sama keduanya → **prefix utuh** (`PREFIX_VERIFIED`).
   - Berbeda → `ALERT_PREFIX_TAMPERED`; tidak menulis, tidak advance.
5. Tail `k+1 .. N` diverifikasi **penuh** seperti scrub v1: sha256 berkas, parse + `receipt_id`,
   field manifest, rantai `previous_segment_sha256`, baris aktif. Tail tidak punya komitmen
   eksternal; ini batas yang diterima (§2.2).
6. Klasifikasi keluaran memakai kosakata B2; `--advance-anchor` tetap manual.

**Batas penting (harus dinyatakan ke operator):** segmen prefix **hanya** diverifikasi
`sha256` terhadap entri manifest; **tidak** di-parse ulang. Artinya:

- Perubahan isi segmen prefix yang juga mengubah entri manifest → `manifest[:k]` hash berubah →
  `ALERT_PREFIX_TAMPERED` (terdeteksi), tetapi **tidak bisa dilokalisasi** ke segmen mana;
- Perubahan yang membuat manifest dan berkas tetap konsisten dengan anchor (mis. penyerang
  menulis ulang anchor) tidak terdeteksi — sama seperti v1 (§2.2).

**Mitigasi:** jalankan **deep-scrub penuh berkala** (usul bulanan, di luar jadwal harian) yang
mem-parse ulang **semua** segmen termasuk prefix, sehingga `receipt_id`/rantai/field diperiksa,
bukan hanya `sha256`. Ini tidak mengubah jadwal harian Tahap 1.

### B2. Kosakata status/reason FINAL dan level wrapper

| Status/reason yang dipancarkan scrub | Level wrapper | Catatan |
|---|---|---|
| `PASS` (v1), `problems=[]` | `OK` | tidak berubah |
| `PASS` + `ANCHOR_MISMATCH` (v1) | `WARN` `ANCHOR_STALE` | ambang lama `gap>=6` **tetap** untuk keluaran v1 |
| `PASS_GROWTH`, gap **< 30** | `OK` (INFO) | prefix terverifikasi + tail valid + `N>k`; `PASS_GROWTH` + `ANCHOR_STALE:<gap>seg` hanya di field `info` status.json, **tanpa notifikasi** |
| `PASS_GROWTH`, gap **>= 30** | `WARN` | `ANCHOR_STALE_DEEP:<gap>seg`; saran advance manual; `PASS_GROWTH` tetap di `info` |
| `PASS_GROWTH`, gap tidak terbaca | `WARN` | tidak bisa membuktikan `<30`; alasan `PASS_GROWTH` (fail closed) |
| `ANCHOR_STALE_DEEP` | `WARN` | **hanya bila prefix terbukti**; ambang **30 segmen** |
| `ALERT_PREFIX_TAMPERED` | `ALERT` | jangan advance |
| `ALERT_PREFIX_MISSING_OR_GAP` | `ALERT` | gagal tertutup |
| `ALERT_LEDGER_SHORTER_THAN_ANCHOR` | `ALERT` | L5 di jalur compare |
| `ADVANCE_REFUSED_LEDGER_SHORTER` | `ALERT` | keluaran advance manual |
| `ADVANCE_REFUSED_PREFIX_CHANGED` | `ALERT` | idem |
| `ADVANCE_REFUSED_ANCHOR_UNREADABLE` | `ALERT` | idem |
| `ANCHOR_UNREADABLE` | `ALERT` | tidak berubah |
| `INVALID`/`UNAVAILABLE` (v1) | `ALERT` | alasan bebas (exception); rc=2 |
| `CAPACITY_ALARM:<n>/<cap>` | `ALERT` | tidak berubah |
| `SCRUB_UNKNOWN_STATUS:*` | `ALERT` | dibuat wrapper v2 |
| `SCRUB_TIMEOUT` | `ALERT` | dibuat wrapper v2 |

**Aturan ambang 30 vs 6 (celah T3c):** ambang **30 segmen** hanya boleh berlaku pada keluaran
scrub Tahap 1 yang menyatakan `PREFIX_VERIFIED`. Scrub v1 lama **tidak** membuktikan prefix;
untuk keluarannya wrapper wajib tetap memakai ambang lama **`gap >= 6`**. Wrapper v2 harus
membedakan keduanya dari `status`/kosakata, bukan dari angka gap saja. Jika ragu, perlakukan
sebagai v1 (fail closed ke ambang 6). `PASS_GROWTH` dengan gap < 30 adalah rotasi biasa:
wrapper mencatatnya di `info` (bukan `reasons`) dan **tidak** mengirim notifikasi; transisi
shallow WARN→OK juga tidak mengirim RECOVERY.

### B3. GUARD ADVANCE (wajib di Tahap 1)

Sebelum menulis anchor baru, `--advance-anchor` memeriksa magnitudo dan prefix (bukan hanya
`manifest_sha256`):

| Kondisi | Tanpa pengakuan | Dengan `--acknowledge-loss --loss-reason "..."` |
|---|---|---|
| `N < k` | **TOLAK** `ADVANCE_REFUSED_LEDGER_SHORTER:<N>/<k>`, exit non-zero, tidak menulis | arsip anchor lama + receipt, lalu tulis anchor baru |
| `N >= k` dan `manifest[:k]` cocok dengan anchor | lanjut normal (arsip + tulis) | idem |
| `N >= k` tetapi prefix berbeda | **TOLAK** `ADVANCE_REFUSED_PREFIX_CHANGED`, exit non-zero | arsip + receipt, lalu tulis |
| anchor korup/tak terbaca | **TOLAK** `ADVANCE_REFUSED_ANCHOR_UNREADABLE` | **tetap TOLAK** |
| data scrub tidak bersih | **TOLAK** seperti sekarang | tetap TOLAK |

- `--loss-reason` **wajib** bersama `--acknowledge-loss`; ditulis apa adanya (tanpa rahasia).
- Sebelum menulis: arsip anchor lama byte-for-byte (pola `anchors/` yang ada) **dan** tulis
  `advance-receipts.jsonl` append-only di direktori anchor: waktu UTC, `old_segment_count`,
  `new_segment_count`, `records_lost`, `prefix_mismatch_segments`, alasan, `operator`,
  `sha256` anchor lama/baru.
- Tanpa flag: **tidak menulis apa pun** selain JSON penolakan.

### B4. Dampak restore dan apa yang ditunda dari v2

Setelah restore + re-seal, `inode`/`mtime_ns`/`size_bytes` entri manifest berubah, sehingga
`manifest[:k]` **tidak** akan cocok dengan anchor lama — ini **diharapkan**, bukan tamper.
Prosedur restore tetap: compare-only → `ANCHOR_MISMATCH` saja → **advance eksplisit dengan
arsip** (runbook v2 §8). Bila backup lebih pendek dari anchor, §2a tetap wajib (berhenti +
pengakuan operator); guard baru menolak otomatis tanpa pengakuan.

**Ditunda dari v2 dan alasannya:**

- **Array prefix per segmen** (§3): memberi lokalisasi segmen dan verifikasi restore tanpa
  manifest. Ditunda karena (a) menambah format/tulisan anchor baru sebelum wrapper terbukti,
  (b) keuntungan lokalisasi belum diperlukan selama 7/7 anchor v1 cocok, (c) operator memilih
  perubahan sekecil mungkin (K1).
- **Verifikasi restore tanpa manifest:** dengan v1, restore tetap memverifikasi per segmen
  terhadap manifest backup + scrub penuh; tidak bisa mengklaim lebih.

### B5. Matriks kompatibilitas dan urutan deploy

| Scrub \ Wrapper | Wrapper lama | Wrapper v2 |
|---|---|---|
| **Scrub v1 lama** | perilaku sekarang (OK/WARN/ALERT) | **identik** (regresi D1 wajib) |
| **Scrub Tahap 1 baru** | status baru + `problems=[]` + rc0 → **OK diam** (RISIKO); rc2 → ALERT `SCRUB_NONZERO_WITHOUT_PROBLEMS` | pemetaan B2 benar; status/reason tak dikenal → ALERT |

**Urutan wajib: wrapper v2 dulu, lalu scrub Tahap 1, lalu kapasitas 2048.** Wrapper v2 aman
terhadap scrub lama; scrub baru di bawah wrapper lama bisa silent pada rc0.

| Sesi | Modul | Target | Rollback |
|---|---|---|---|
| 1 | wrapper v2 (`/usr/local/libexec/...scheduled-v1.py`) | deploy ≈ **2026-12-20** | kembalikan berkas libexec lama (byte-for-byte); unit tidak berubah |
| 2 | scrub Tahap 1 (`scripts/ops/spot_v4_native_ledger_scrub_v1.py`) | ≈ **2027-01-10** | kembalikan scrub rilis lama; anchor v1 tidak diubah |
| 3 | kapasitas 2048 (limits/rotation/status/wrapper cap) | ≈ **2027-02-05** | konstanta ke 512 hanya selama segmen ≤512; wrapper/status kapan saja |

Tenggat alarm paling awal **2027-03-06**; target 2048 memberi buffer ≈1 bulan.

### B6. Tes penerimaan Tahap 1 (harus lulus sebelum deploy scrub)

| Kasus | Harapan |
|---|---|
| L5: ledger 80 vs anchor 82 | compare `ALERT_LEDGER_SHORTER_THAN_ANCHOR`; advance tanpa flag `ADVANCE_REFUSED_LEDGER_SHORTER`, tanpa tulis |
| L5 + `--acknowledge-loss` | arsip + receipt 2 segmen hilang; anchor baru 80 |
| T3c growth (3 rotasi sah) | `PASS_GROWTH` (WARN), **bukan** ALERT; advance tanpa flag diizinkan |
| T3c rewrite koheren segmen ≤N | `ALERT_PREFIX_TAMPERED`; advance ditolak `ADVANCE_REFUSED_PREFIX_CHANGED` |
| T3b flip 1 byte + pulihkan `mtime_ns` | `ALERT_PREFIX_TAMPERED` (bukan hanya `SHA256_MISMATCH` manifest) |
| Anchor korup | `ANCHOR_UNREADABLE`; advance + ack tetap ditolak |
| Prefix diubah 1 byte | `ALERT_PREFIX_TAMPERED` |
| Segmen di-anchor hilang | `ALERT_PREFIX_MISSING_OR_GAP` / `ALERT_LEDGER_SHORTER_THAN_ANCHOR` |
| Tail disisipi baris valid | tail verify gagal (`RECEIPT_INVALID`/`CHAIN_BROKEN`), ALERT |
| Ketujuh anchor arsip nyata (seg-64/65/67/71/72/76/aktif-82) | `PREFIX_VERIFIED` 7/7 pada salinan data di sandbox |
| Regresi v1 | scrub v1 lama tetap `PASS`/`ANCHOR_STALE` dengan anchor v1; tidak ada perubahan perilaku |

## 3. Bentuk anchor v2 (DITUNDA — bukan Tahap 1)

```json
{
  "model": "SPOT_V4_NATIVE_LEDGER_MANIFEST_ANCHOR_V2",
  "ledger_root": "/var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1",
  "segment_count": 82,
  "prefix": [
    {"segment_id": "000001", "sha256": "…"},
    {"segment_id": "000002", "sha256": "…"}
  ],
  "manifest_sha256": "…",
  "last_segment_sha256": "…",
  "last_segment_id": "000082",
  "sealed_record_count": 21397,
  "record_count": 21565,
  "scrubbed_at": "2026-12-09T…Z"
}
```

- `prefix` = komitmen per segmen untuk **semua** segmen yang sudah di-anchor.
- Field v1 dipertahankan agar pembaca lama (yang mengabaikan field baru) tetap jalan.
- Ukuran terukur/estimasi: 450 B (v1, 82 segmen) → v2 ±90–100 B/entri: **±8 KB @82**, **±46–51 KB @512**, **±184–205 KB @2048**. Batas `MAX_MANIFEST_BYTES` 2 MB tidak terancam; `MAX_SEGMENTS` 512 tetap mengikat sampai operator menaikkannya.

## 4. Dua tahap implementasi (D2)

### TAHAP 1 — klasifikasi saja (Class C)

Perilaku default **tidak** menulis anchor.

Alur:
1. Baca anchor v2 (`prefix`). Untuk setiap entri, hash file segmen secara streaming dan bandingkan. **Tidak** mempercayai manifest pada langkah ini.
2. Verifikasi penuh tail `anchor.segment_count+1 .. N` (parse + receipt hash + rantai + field manifest), lalu bandingkan manifest dengan hasil verifikasi.
3. Klasifikasi:

| Kondisi | Level | Alasan |
|---|---|---|
| prefix cocok, tail valid, manifest konsisten, `segment_count == anchor.segment_count` | `OK` | — |
| prefix cocok, tail valid, `0 < gap < 30` | `OK` (INFO) | `PASS_GROWTH` + `ANCHOR_STALE:<gap>seg` hanya di `info` |
| prefix cocok, tail valid, gap ≥ **30 segmen** | `WARN` | `ANCHOR_STALE_DEEP:<gap>seg` → saran advance manual |
| prefix **tidak** cocok (sha/`segment_id`/gap) | `ALERT` | `PREFIX_TAMPERED` / `PREFIX_MISSING_OR_GAP` |
| anchor tak terbaca/korup | `ALERT` | `ANCHOR_UNREADABLE` (fail closed) |
| problem data lain | `ALERT` | alasan yang ada sekarang |

4. `--advance-anchor` **tetap manual**. Operator diminta menjalankannya hanya saat `PASS_GROWTH`
   dengan gap besar (usulan ≥30 segmen) atau setelah restore (§7). Default compare-only tidak berubah.
5. Migrasi v1→v2: pada `--advance-anchor` manual pertama setelah scrub penuh `PASS`, tulis anchor
   v2 (prefix lengkap) dan arsipkan anchor v1. Tidak ada tulisan otomatis.

### 4.1a GUARD ADVANCE — wajib di TAHAP 1

`--advance-anchor` **tidak boleh** hanya membandingkan `manifest_sha256`. Sebelum menulis
anchor baru, guard wajib memeriksa **magnitudo** dan **prefix**, bukan hanya hash agregat:

| Kondisi saat `--advance-anchor` | Tanpa flag pengakuan | Dengan `--acknowledge-loss` |
|---|---|---|
| `ledger.segment_count < anchor.segment_count` | **TOLAK**, `ADVANCE_REFUSED_LEDGER_SHORTER:<ledger>/<anchor>`, exit non-zero, tidak menulis anchor | arsipkan anchor lama, tulis receipt loss, baru tulis anchor baru |
| `segment_count >= anchor` **dan** semua `anchor.prefix` cocok (sha + `segment_id`) | lanjut normal (arsip + tulis) | idem |
| `segment_count >= anchor` tetapi ada `anchor.prefix` yang tidak cocok (sha/`segment_id`/gap) | **TOLAK**, `ADVANCE_REFUSED_PREFIX_CHANGED`, exit non-zero, tidak menulis anchor | arsipkan anchor lama, tulis receipt, baru tulis anchor baru |
| anchor tak terbaca/korup | **TOLAK**, `ADVANCE_REFUSED_ANCHOR_UNREADABLE` (fail closed) | tetap **TOLAK** (pengakuan tidak boleh mengganti comparator yang rusak) |
| data scrub tidak bersih (`SHA256_MISMATCH`, `RECEIPT_INVALID`, …) | **TOLAK** seperti sekarang | tetap **TOLAK** |

**Aturan flag `--acknowledge-loss`:**

- Hanya berlaku untuk dua kondisi pertama yang bisa disengaja: ledger lebih pendek, atau prefix
  berubah karena restore/penulisan ulang yang disadari. **Tidak** berlaku untuk anchor korup,
  data scrub tidak bersih, atau kegagalan I/O.
- Flag **wajib** disertai `--loss-reason "<teks>"` (atau stdin) yang ditulis apa adanya (tanpa
  rahasia) ke receipt.
- Sebelum menulis anchor baru, guard **mengarsipkan anchor lama** (byte-for-byte, pola arsip yang
  sudah ada) **dan** menulis receipt JSON append-only di direktori anchor, mis.
  `advance-receipts.jsonl`, berisi: waktu UTC, `old_segment_count`, `new_segment_count`,
  `records_lost` (dari `record_count` anchor vs ledger), `prefix_mismatch_segments`, alasan,
  `operator`, dan `sha256` anchor lama + baru.
- Tanpa flag, guard **tidak** menulis apa pun (selain keluaran JSON penolakan).

**Mengapa ini wajib:** temuan L5 membuktikan `--advance-anchor` v1 menerima 80 segmen saat
anchor 82 dan menulis `anchor_advanced=true`. Guard ini menutup jalur "kehilangan yang disahkan
diam-diam" dan membuat pemulihan/penulisan ulang yang disengaja tercatat, bukan tersamar.

**Bentuk keluaran penolakan (contoh):**

```json
{"status":"INVALID","reason":"ADVANCE_REFUSED_LEDGER_SHORTER",
 "segment_count":80,"anchor_segment_count":82,"state_write":false,
 "anchor_write":false,"acknowledge_loss":false}
```

**Tes penerimaan guard (wajib lulus sebelum deploy):**

| Kasus | Harapan |
|---|---|
| L5: ledger 80, anchor 82, `--advance-anchor` tanpa flag | **GAGAL** dengan `ADVANCE_REFUSED_LEDGER_SHORTER`, `state_write=false`, anchor tidak berubah, exit non-zero |
| L5 + `--acknowledge-loss --loss-reason ...` | arsip anchor lama ada, receipt berisi 2 segmen hilang, anchor baru 80 segmen |
| T3c growth: 3 rotasi sah di atas anchor | kena klasifikasi `PASS_GROWTH` (WARN/INFO), **bukan** ALERT; advance tanpa flag tetap diizinkan karena prefix cocok |
| T3c rewrite: segmen ≤ N ditulis ulang koheren | `ALERT_PREFIX_TAMPERED`; advance tanpa flag **ditolak** `ADVANCE_REFUSED_PREFIX_CHANGED` |
| T3b: flip 1 byte + pulihkan `mtime_ns` | scrub v2 `ALERT_PREFIX_TAMPERED` (deteksi), bukan hanya `MANIFEST_OR_SEGMENT_MISMATCH` |
| Anchor v2 korup | `ANCHOR_UNREADABLE`; advance dengan `--acknowledge-loss` tetap ditolak |

### TAHAP 2 — auto-advance (opsional, Class D)

Hanya bila operator menyetujui. Auto-advance **hanya** saat `PREFIX_VERIFIED + TAIL_VALID`
(klasifikasi `PASS_GROWTH`), tidak pernah saat `ALERT`, dan tidak pernah saat `manifest_initialized`
(run yang baru rebuild manifest). Ini menutup rubber-stamping tanpa memberi wewenang tulis diam-diam
kepada scrub.

## 5. Konsekuensi hardening (D3)

Unit terjadwal saat ini sengaja read-only secara struktural:
`User=root`, `ProtectSystem=strict`, `ReadWritePaths=/var/lib/bottrade-spot-ledger-scrub` saja.
Artinya **auto-advance tidak mungkin** tanpa perubahan unit.

| Opsi | Cara | Kelebihan | Kekurangan |
|---|---|---|---|
| **A. Perlebar `ReadWritePaths`** unit scrub | tambah direktori anchor | satu unit | memberi scrub hak tulis anchor **sepanjang waktu**, termasuk saat ALERT; melanggar prinsip read-only terjadwal |
| **B. Unit advance terpisah** | unit one-shot baru, `ReadWritePaths` hanya `/mnt/spot/research/ops_audit_receipts`, dipicu wrapper saat `PASS_GROWTH` | scrub harian tetap read-only; hak tulis sempit & terpisah; mudah di-disable | satu unit + timer/trigger tambahan (Class D) |

**Rekomendasi: Opsi B.** Pertahankan scrub read-only; jadikan penulisan anchor kemampuan
terpisah yang eksplisit dan bisa dicabut. Opsi A ditolak karena memperluas hak tulis ke seluruh
jalur scrub.

## 6. Dampak ke wrapper Class D (D4)

### 6.1 Tabel klasifikasi baru (wrapper `classify`)

| Level | Alasan | Tindakan |
|---|---|---|
| `OK` | — (INFO `PASS_GROWTH`, `ANCHOR_STALE:<gap>`) | tidak ada notifikasi; advance manual bila gap mendekati 30 |
| `WARN` | `ANCHOR_STALE_DEEP:<gap>` | sarankan advance manual (≥30) |
| `ALERT` | `PREFIX_TAMPERED` | jangan advance; eskalasi |
| `ALERT` | `PREFIX_MISSING_OR_GAP` | fail closed; eskalasi |
| `ALERT` | `ANCHOR_UNREADABLE` | fail closed |
| `ALERT` | problem data lama (`SHA256_MISMATCH`, `RECEIPT_INVALID`, …) | seperti sekarang |
| `ALERT` | `CAPACITY_ALARM`, `SCRUB_*` | seperti sekarang |

Catatan: `PASS_GROWTH` gap < 30 kini **OK/INFO**, bukan WARN — prefix dan tail sudah
terverifikasi, jadi rotasi harian tidak perlu notifikasi. Gap ≥ 30 tetap WARN agar operator
melihat bahwa anchor perlu di-advance. `info` hanya ditulis ke status.json dan tidak pernah
masuk signature notifikasi.

### 6.2 Modul yang berubah dan sesi

| Sesi | Modul | Perubahan |
|---|---|---|
| 1 | `/usr/local/libexec/spot-v4-native-ledger-scrub-scheduled-v1.py` (wrapper) | peta alasan baru, `PASS_GROWTH`, `ANCHOR_STALE_DEEP`, **status tak dikenal fail closed** (lihat D1) |
| 2 | `scripts/ops/spot_v4_native_ledger_scrub_v1.py` | baca/tulis anchor v2, klasifikasi prefix/tail, **GUARD ADVANCE**, `--acknowledge-loss`, migrasi v1→v2 pada advance manual |
| 3 | `screener_v33/spot_v4/native_watch_ledger_rotation_v1.py` (hanya bila perlu helper hash prefix; hindari bila bisa) | helper murni + test |
| 4 (TAHAP 2, Class D) | unit advance terpisah + wiring wrapper | hanya bila disetujui |

Satu sesi = satu modul. Skrip status (`spot_v4_native_ledger_status_v1.py`, PR #1920) tidak wajib
berubah untuk TAHAP 1; ia bisa menampilkan `anchor.gap` yang sudah ada.

### 6.3 Deploy — urutan aman: **wrapper dulu, scrub kemudian**

Alasan (hasil bedah statik wrapper D1): wrapper lama memperlakukan problem string yang tidak
dikenal sebagai `data_problems` → `ALERT` (fail closed), tetapi **mengabaikan** `status` dan
`reason` yang tidak dikenal bila `problems` kosong dan `returncode` 2 → bisa `OK` (diam). Maka:

- **Scrub dulu = risiko silent**: scrub v2 bisa memancarkan status/reason baru dengan
  `problems=[]`; wrapper lama akan menyebutnya `OK` tanpa notifikasi.
- **Wrapper dulu = aman**: scrub lama belum memancarkan status baru; pemetaan baru wrapper inert.
  Setelah wrapper baru aktif (yang memperlakukan status/reason tak dikenal sebagai ALERT), baru
  scrub v2 boleh menggantikannya.

Urutan:

1. Test unit + sandbox untuk kedua modul.
2. **Deploy wrapper v2** (sesi 1) dengan default yang kompatibel v1; verifikasi satu run
   `--no-notify` terhadap scrub lama → `OK`/`ANCHOR_STALE` seperti sebelumnya.
3. **Deploy scrub v2** (sesi 2), default **compare-only**; jangan langsung `--advance-anchor`.
4. Scrub manual penuh → `PASS`/`OK`; lalu `--advance-anchor` manual pertama menulis anchor v2
   (dengan GUARD ADVANCE & arsip anchor v1).
5. Verifikasi scrub berikutnya `OK`; baru pertimbangkan TAHAP 2.
- Jangan mengubah unit/timer pada TAHAP 1.

### 6.3a Rollback per sesi

| Sesi | Rollback |
|---|---|
| 1 wrapper | kembalikan file libexec lama (backup byte-for-byte); unit tidak berubah; scrub tetap v1 |
| 2 scrub | kembalikan `spot_v4_native_ledger_scrub_v1.py` ke rilis lama; anchor v2 tetap kompatibel (pembaca v1 mengabaikan `prefix`, `manifest_sha256` dipertahankan) |
| 3 helper rotasi | revert modul + test; scrub v2 yang sudah deploy tidak boleh bergantung pada helper baru bila sesi 3 dilewati |
| 4 TAHAP 2 | disable unit advance terpisah; scrub kembali read-only; anchor v2 tidak diubah |

Rollback tidak boleh menghapus arsip anchor atau `advance-receipts.jsonl`.

### 6.4 Rollback

- Anchor v2 **kompatibel mundur**: pembaca v1 mengabaikan `prefix`; `manifest_sha256` tetap dipertahankan.
- Rollback kode ke rilis lama: scrub v1 tetap bisa membaca anchor v2 (field dikenal) dan membandingkan `manifest_sha256`; tidak perlu menghapus `prefix`.
- Rollback TAHAP 2: matikan unit advance terpisah; scrub kembali read-only; anchor v2 tidak perlu diubah.
- Arsip anchor lama dipertahankan (`anchors/native-ledger-manifest-anchor-<ts>-seg<N>.json`).

## 7. Rencana uji (D5)

Tes penerimaan (harus lulus sebelum deploy):

| Kasus | Harapan |
|---|---|
| T3b — flip 1 byte segmen sealed + `os.utime(ns=)` memulihkan `mtime_ns`, size & inode sama | hot path append **lolos** (sudah terbukti); scrub v1 `INVALID` (`SHA256_MISMATCH` + `RECEIPT_INVALID`, sudah terbukti); scrub v2 `ALERT_PREFIX_TAMPERED` |
| T3c — anchor basi 3 rotasi vs rewrite koheren segmen ≤ N | v1: keduanya `WARN|ANCHOR_STALE` **identik** (sudah dibuktikan); v2: growth `PASS_GROWTH`, rewrite `ALERT_PREFIX_TAMPERED` |
| Prefix diubah 1 byte | `ALERT_PREFIX_TAMPERED`, tidak advance |
| Segmen di-anchor hilang | `ALERT_PREFIX_MISSING_OR_GAP` |
| Tail disisipi baris valid | tail verify gagal/`ALERT`; tidak advance |
| Anchor v2 korup | `ALERT_ANCHOR_UNREADABLE`, fail closed |
| Migrasi v1→v2 | anchor v2 pertama hanya ditulis oleh `--advance-anchor` manual setelah scrub `PASS`; arsip v1 ada |
| Restore (D6) | segmen hasil restore diverifikasi terhadap `prefix` anchor; gap/segment_id harus cocok |
| Regresi v1 | scrub v1 membaca anchor v2 tanpa error; `manifest_sha256` tetap sama |
| **GUARD: L5 80 vs 82** | `ADVANCE_REFUSED_LEDGER_SHORTER`, tanpa tulis anchor |
| **GUARD: L5 + ack** | arsip + receipt reason + anchor 80 |
| **GUARD: T3c rewrite** | `ADVANCE_REFUSED_PREFIX_CHANGED` |
| **GUARD: T3c growth** | `PASS_GROWTH`; advance diizinkan |
| **GUARD: anchor korup + ack** | tetap ditolak |
| Wrapper: status/reason BARU tak dikenal | `ALERT` (fail closed), bukan `OK` |

Uji harus diulang ≥20 kali untuk kasus yang nondeterministik (mis. ENOSPC); laporkan jumlah.

## 8. Peran v2 dalam restore (D6)

Setelah restore + re-seal, `manifest_sha256` berubah karena inode baru. Dengan v2:

1. Scrub compare-only memverifikasi setiap segmen hasil restore terhadap **`prefix` anchor v2 lama**.
   Bila isi segmen identik dengan yang di-anchor, sha256 prefix cocok meski manifest berubah.
2. `PASS_GROWTH`/prefix cocok → advance manual diizinkan (dengan arsip).
3. Bila ada segmen yang **hilang** atau **berbeda**, klasifikasi `ALERT_PREFIX_MISSING_OR_GAP` /
   `ALERT_PREFIX_TAMPERED`; restore **wajib berhenti** dan menerapkan aturan backup-lebih-pendek (§2a runbook).
4. Ini menggantikan ketergantungan v1 pada satu `manifest_sha256` yang selalu berubah saat restore.

## 9. Skala (D7)

| Segmen | Ukuran ledger (≈8 MB/segmen) | Ukuran anchor v2 (≈95 B/entri) | Perkiraan scrub v2 |
|---|---|---|---|
| 82 | 0,66 GB | ±7,8 KB | ±0,8–1,2 s (hash prefix) + tail |
| 512 | 4,09 GB | ±49 KB | ±5–8 s hangat; ±10–15 s bila I/O dingin |
| 2048 | 16,4 GB | ±195 KB | ±20–25 s hangat; ±35–50 s dingin |

Dasar: sha256 655 MB pada sandbox = **0,79 s** (≈830 MB/s, cache hangat); scrub v1 penuh 82 segmen
9,4 s dan benchmark 512 segmen 25,2 s (A4c). Angka 2048 adalah **ekstrapolasi linear**, belum diukur;
`MAX_SEGMENTS` saat ini 512 sehingga 2048 memerlukan keputusan konfigurasi terpisah.
Keuntungan v2 bukan hanya waktu, tetapi prefix di-hash **tanpa parse JSON**, sehingga biaya steady
state turun dari O(total record) menjadi O(prefix bytes) + O(tail).

## 10. Rekomendasi urutan (belum dikerjakan)

1. Setujui TAHAP 1 (Class C, compare-only).
2. Implementasi sesi 1 (scrub) + test T3b/T3c sebagai tes penerimaan.
3. Sesi 3 (wrapper) + peta alasan baru.
4. Deploy rilis baru, migrasi anchor v1→v2 lewat advance manual pertama.
5. Putuskan TAHAP 2 (Class D) dan pilih Opsi B bila disetujui.

**Berhenti di sini.** Tidak ada kode/unit/timer yang diubah pada tugas ini.

## 11. Diff ringkas v1 → v2 dokumen

| Butir | Draf v1 | v2 |
|---|---|---|
| Threat model | tidak eksplisit; memakai kata "signature" | eksplisit: terdeteksi vs tidak; receipt hash ≠ tanda tangan |
| Tahapan | satu usulan | TAHAP 1 klasifikasi (C), TAHAP 2 auto-advance (D) |
| Auto-advance | disebut "boleh" | hanya `PREFIX_VERIFIED + TAIL_VALID`, manual dulu; ambang 30 segmen |
| Hardening | disebut singkat | dua opsi unit, rekomendasi unit advance terpisah |
| Class D | tidak | tabel klasifikasi, modul, sesi, deploy, rollback |
| Uji | daftar singkat | kasus T3b/T3c + 5 kasus negatif + migrasi + regresi v1 |
| Restore | tidak dibahas | prefix v2 jadi pembanding hasil restore |
| Skala | 46 KB @512 | 46–51 KB @512, 195 KB @2048, estimasi waktu berbasis pengukuran |
| Angka | "11–13 jam", "701 MB" | **6,4–6,9 jam**, **655 MB** (terukur) |
