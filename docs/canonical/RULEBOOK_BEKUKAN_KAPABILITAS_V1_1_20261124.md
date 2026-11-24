# RULEBOOK OPERASIONAL BOTTRADE-SPOT — "Bekukan Kapabilitas, Bebaskan Delta"

Status: **CANONICAL GOVERNANCE — MENGGANTIKAN OWNER HARD FREEZE 24 OKT 2026**
Version: **1.1**
Tanggal berlaku: **24 November 2026**
Kelas perubahan dokumen ini: **C** (mengubah aturan kontrak sistem, bukan repair)
Basis: audit read-only VPS 24 Nov 2026 07:25 CET + `docs/ARCHITECTURE.md` 8 Nov 2026

Prinsip tunggal:

> **Yang dibekukan adalah PENAMBAHAN kapabilitas. Yang dibebaskan adalah PENGURANGAN dan PERBAIKAN.**

Dokumen ini **tidak mengubah arsitektur**. Ia hanya mengganti cara mengklasifikasi perubahan.

---

## BAGIAN 0 — TIGA LARANGAN & DUA GUARDRAIL

Sistem boleh **diperbaiki** dan **disederhanakan** kapan saja.
Sistem **tidak boleh ditambah kapabilitasnya** selama freeze berlaku.
Setiap perubahan wajib **terklasifikasi**, **berbukti delta**, dan **bisa dibalik dalam satu langkah**.

Tiga larangan yang tidak bisa dilanggar:

1. **Klasifikasi dulu, ubah kemudian.** Tidak ada perubahan tanpa kelas tertulis.
2. **Tidak ada bukti delta = tidak ada deploy.**
3. **Tambah kapabilitas = otomatis ditolak** (kecuali Unfreeze Ticket, Bagian 11).

Dua guardrail mutlak:

- **Guardrail-1 (Kapabilitas):** tambah modul / service / timer / feeder / gateway / pipeline / jalur data / sumber data / authority baru = **Kelas D = TOLAK**.
- **Guardrail-2 (Secret):** **dilarang membaca** `.env`, `EnvironmentFile`, API key, token Telegram, chat ID, SSH key, `/proc/*/environ` — bahkan untuk audit. Jika audit butuh nilai, tanyakan ke owner.

Pelanggaran guardrail mana pun = sesi dihentikan, tanpa pengecualian.

---

## BAGIAN 1 — KAMUS FORMAL

| Istilah | Definisi Operasional |
|---|---|
| **Modul** | Unit bernama `M##` (mis. M08, M21, M22) dengan input, output, dan authority tertulis |
| **Kontrak modul** | Deklarasi formal input + output + authority + consumer (Bagian 5) |
| **Kapabilitas** | Kemampuan baru membaca sumber baru, menulis status baru, mengubah jadwal, memanggil pihak luar, atau menambah jalur data |
| **Delta** | Selisih terukur: baris kode, jumlah gate, status gate, jumlah READY, jumlah service/timer, jumlah source |
| **Canonical blocking** | Gate M9B/M9C/M9D/M1/M21 berstatus `BLOCKED`, `WAIT_SOURCE`, atau `NOT_PUBLISHED` yang mencegah READY kanonik |
| **Rollback point** | Commit SHA atau flag config yang mengembalikan sistem ke keadaan sebelum perubahan |
| **Sesi** | Satu unit kerja: 1 hipotesis, 1 bukti, 1 rollback point, 20–30 menit |
| **Kelas Deploy** | R0 / R1 / R2 — warisan sistem (Bagian 7.3), terpisah dari Kelas Perubahan A/B/C/D |
| **Receipt** | File bukti audit di `/mnt/spot/research/ops_audit_receipts/` |

Kata **"perbaikan"**, **"refactor"**, **"optimasi"**, **"enhancement"** **tidak dipakai** dalam klasifikasi. Hanya 4 kelas di Bagian 2.

---

## BAGIAN 2 — KLASIFIKASI 4 KELAS

### Kelas A — Repair
**Definisi:** input, output, authority, consumer, dan perilaku **identik** sebelum & sesudah. Hanya kesalahan implementasi yang diperbaiki.

Kriteria wajib (semua):
- Test yang ada **tetap lulus tanpa diubah**.
- Output byte-identik atau schema-identik untuk input uji yang sama.
- Tidak ada modul, source, timer, atau service baru.
- Tidak menyentuh kontrak modul lain.

Contoh sah: fix parsing timestamp M27, perbaiki race condition M22, perbaiki typo writer M21.
Bukan Kelas A: "merapikan" sambil mengubah perilaku → Kelas C.

Izin: bebas, kapan saja, **prioritas #1** jika memblokir canonical.

### Kelas B — Simplify
**Definisi:** jumlah baris / cabang / service / file / dependency **berkurang**; output sama atau **lebih akurat**; kontrak tidak berubah.

Kriteria wajib:
- `git diff --stat` menunjukkan **net-line ≤ 0** di luar file test.
- Tidak ada file modul baru.
- Tidak ada sumber data baru.
- Test lama tetap lulus; boleh menambah test **pengunci** simplifikasi.
- Kontrak modul **tidak berubah** (kalau berubah → Kelas C).

Contoh sah: hapus cabang mati M12, gabung dua fungsi identik M19, hapus logging ganda M23.
Bukan Kelas B: "menyederhanakan" dengan mengganti sumber data → Kelas D.

Izin: **selalu boleh**, diprioritaskan setelah Kelas A.

### Kelas C — Bounded Change
**Definisi:** perilaku berubah **di dalam kontrak modul yang sudah ada**.

Kriteria wajib:
- Hanya menyentuh **satu modul** per sesi. Jika >1 → sesi berhenti, pecah.
- Hipotesis tertulis: *"Jika X diubah, maka Y berubah dari A ke B, karena Z."*
- Ada **bukti delta kuantitatif** (Bagian 6).
- Ada rollback point yang bisa diaktifkan dalam 1 langkah.
- Kontrak modul diupdate jika output berubah (Bagian 5).

Contoh sah: ubah threshold net TP1 M22 (dengan bukti capture), perbaiki logika veto M19 untuk kasus tertentu, terbitkan baseline macro W46/W47 memakai logika publish yang sudah ada.
Bukan Kelas C: tambah gate baru, tambah sumber baru, ubah siapa yang berwenang menulis READY.

Izin: boleh, dengan prosedur sesi penuh (Bagian 7).

### Kelas D — New Capability
**Definisi:** salah satu dari:
- Modul / service / timer / feeder / gateway / pipeline / jalur data baru.
- Sumber data eksternal baru.
- Status / authority baru (mis. writer READY baru).
- Consumer baru yang punya otoritas keputusan.
- **Mengaktifkan kembali kapabilitas yang dimatikan** (mis. flag LIVE).

Izin: otomatis **DITOLAK** selama freeze. Satu-satunya jalan: **Unfreeze Ticket** (Bagian 11).

Contoh: menambah M41, menambah sumber FRED baru, menambah feeder Telegram, mengaktifkan M24 (BE) ke LIVE.

### Edge Case

| Kasus | Kelas | Alasan |
|---|---|---|
| Fix bug M27 **dan** tambah sumber FRED baru | **D** | Menambah source = kapabilitas |
| Hapus 200 baris kode mati M12 | **B** | Net-line turun, output sama |
| Ubah threshold M22 + update kontrak M22 | **C** | Perilaku berubah, kontrak disesuaikan |
| Rename variabel M21 | **A** atau **B** | A tanpa net-line turun; B jika ikut hapus redundansi |
| Aktifkan flag LIVE | **D** | Mengaktifkan kapabilitas eksekusi |
| Ubah jadwal timer Macro | **C** | Perilaku berubah, dalam kontrak timer existing |
| Terbitkan W46/W47 pakai logika publish existing | **C** | Perilaku berubah, dalam kontrak macro existing |
| Buat mekanisme publish macro baru | **D** | Kapabilitas baru |
| Investigasi read-only tanpa mengubah kode | **A (read-only)** | Aman, didorong |
| Ganti path store state (`/var/lib/...`) | **D** | Mengubah topologi |
| Membuat folder/dokumen kanonis baru | **C** | Menambah permukaan dokumen, bukan kapabilitas runtime |

**Aturan default:** jika ragu antara dua kelas, **pilih yang lebih tinggi** (A→B→C→D).

---

## BAGIAN 3 — POHON KEPUTUSAN

Wajib dilewati **secara eksplisit** sebelum mengubah apa pun; tulis jawabannya di sesi.

```
1. Apakah menambah modul / service / timer / feeder / gateway /
   pipeline / jalur data / sumber data / authority baru,
   ATAU mengaktifkan kapabilitas yang dimatikan?
   └─ YA  → KELAS D → STOP. Butuh Unfreeze Ticket.
   └─ TIDAK → lanjut

2. Apakah output / authority / consumer / kontrak modul berubah?
   └─ TIDAK → lanjut
   └─ YA    → KELAS C → bukti delta + update kontrak

3. Apakah jumlah baris / cabang / file / service berkurang?
   └─ YA    → KELAS B (prioritas tinggi)

4. Apakah hanya memperbaiki kesalahan tanpa mengubah perilaku?
   └─ YA    → KELAS A

5. Tidak masuk semua di atas → KELAS C (default aman)
```

Jika ragu → **naik kelas**, jangan turun.

---

## BAGIAN 4 — (Dihapus, digabung ke Bagian 5)

---

## BAGIAN 5 — KONTRAK MODUL (SOFT-LANDING)

### 5.1 Lokasi
- **Default sekarang:** blok `## CONTRACT: M##` di dalam `docs/ARCHITECTURE.md`.
- **Folder `contracts/M##.yaml`** hanya boleh dibuat setelah owner mengizinkan lewat Unfreeze Ticket. Membuat folder kontrak baru tanpa ticket = **Kelas D**.

### 5.2 Format minimal
```yaml
module: M21
name: READY Writer (canonical)
authority: READY_WRITER
input:
  sources: [M18, M19, M20]
  schema: ready_input_v1
output:
  schema: ready_output_v1
  status: [READY, HOLD, REJECT]
consumers: [M22, M37, M23]
forbidden:
  - menulis status selain READY/HOLD/REJECT
  - memanggil BE (M24)
  - membaca sumber non-listed
notes: |
  Hanya modul ini yang boleh menulis canonical READY.
  Perubahan pada blok ini = Kelas C minimum.
```

### 5.3 Aturan kontrak
- Perubahan kontrak **selalu** Kelas C minimum.
- Kontrak yang **menambah** source/consumer/authority → otomatis **Kelas D**.
- Kontrak yang **mengurangi** field → **Kelas B** (prioritas).
- Setiap perubahan kode wajib menyebut: *"kontrak M## tidak berubah"* atau *"kontrak M## berubah: [detail]"*.

---

## BAGIAN 6 — FORMAT BUKTI DELTA

### 6.1 Lokasi & penamaan
- **Wajib** di path existing: `/mnt/spot/research/ops_audit_receipts/` (bukan folder baru).
- Nama file: `YYYY-MM-DD_<modul>_<kelas>.md` — contoh `2026-11-24_M21_A.md`.

### 6.2 Format per kelas

**Kelas A**
```markdown
# Bukti A — M27 — 2026-11-24
Hipotesis: fix parsing timestamp
Test lama: 66/66 lulus
Output sebelum: <sha256>
Output sesudah: <sha256>   (harus sama)
SHA dites: <sha>
SHA dideploy: <sha>
Kelas deploy: R0
```

**Kelas B**
```markdown
# Bukti B — M12 — 2026-11-24
Hipotesis: hapus cabang mati
Net-line (non-test): -147
File modul baru: 0
Test lama: 42/42 lulus
Output sebelum = sesudah untuk 100 kasus
SHA dites: <sha> | SHA dideploy: <sha>
Kelas deploy: R1
```

**Kelas C**
```markdown
# Bukti C — M22 — 2026-11-24
Hipotesis: net TP1 0.8% -> 1.0% menaikkan capture realistis
Metrik: capture_pct (30 hari paper)
Sebelum: 0.62%
Sesudah (backtest 30d): 0.78%
Gate terdampak: M21 READY count (525 -> 525)
Rollback: git revert <sha> atau flag PAPER_NET_TP1=0.8
Kontrak berubah? TIDAK (threshold, bukan schema)
SHA dites: <sha> | SHA dideploy: <sha>
Kelas deploy: R1
```

### 6.3 Aturan bukti
- **Tidak ada file bukti = tidak ada deploy.**
- SHA yang dites **harus sama** dengan SHA executable yang dideploy.
- Metrik harus **angka**, bukan narasi.

### 6.4 Tiga SHA yang sah berbeda

| Lapisan | Boleh berbeda? |
|---|---|
| GitHub `main` | Boleh lebih baru dari VPS |
| VPS source checkout (`/home/bottrade-spot-sync`) | Boleh lebih lama dari `main` |
| Executable produksi (`/opt/bottrade-spot/releases/<sha>`, Web `presentation/current`) | Boleh lebih lama dari source |
| **SHA yang dites** vs **SHA executable yang dideploy** | **HARUS sama** |

Rumus: **"SHA yang dites = SHA yang dideploy"**, bukan "sama dengan GitHub main".

### 6.5 Kejujuran Status

Setiap klaim wajib menyebut level yang diverifikasi:

| Klaim | Level verifikasi |
|---|---|
| "Sudah merge" | Git — **bukan** berarti deployed |
| "HTTP 200" | Transport — **bukan** berarti data FRESH |
| "Service active" | Systemd — **bukan** berarti siklus sukses |
| "FRED cache valid" | Cache — **bukan** berarti macro `source_complete` |
| "READY count = 947" | Kumulatif historis — **bukan** posisi terbuka |

**Larangan:** mencampur level. Bukti harus eksplisit: *"diverifikasi di level [siklus/endpoint/JSON/diff]"*.

### 6.6 Batas bukti (wajib dicantumkan)

Setiap file bukti **wajib** diakhiri baris:

> "Bukti ini menilai level **[siklus | endpoint | JSON state | diff kode]**. Tidak menilai kualitas sinyal, akurasi TP1, atau profitabilitas."

---

## BAGIAN 7 — PROSEDUR SESI

### 7.1 Batas waktu
**20–30 menit per sesi.** Jika habis → berhenti, dokumentasikan, lanjut sesi berikutnya.

### 7.2 Tujuh langkah wajib

| Langkah | Aksi | Output wajib |
|---|---|---|
| 1 | **Klasifikasi** lewat Pohon Keputusan | Kelas A/B/C/D tertulis di komit |
| 2 | **Hipotesis** satu kalimat | Tertulis di komit |
| 3 | **Rollback point** ditentukan | SHA / flag tercatat |
| 4 | **Ubah** (hanya 1 modul) | Diff terbatas |
| 5 | **Test lokal VPS** | Semua lulus + SHA cocok |
| 6 | **Bukti delta** ditulis (Bagian 6) | File di `ops_audit_receipts/` |
| 7 | **Deploy + Verify** | Status gate sebelum/sesudah |

Aturan berhenti:
- Langkah 4 menyentuh **>1 modul** → **STOP**, pecah.
- Langkah 5 gagal → **STOP**, kembali ke langkah 2.
- Langkah 7 gate canonical **memburuk** → **rollback segera**.

### 7.3 Kelas Deploy (warisan sistem)

| Kelas | Definisi | Verifikasi minimum |
|---|---|---|
| **R0** | Perubahan trivial (typo, log, docs) | Test lokal lulus |
| **R1** | Perubahan logika dalam satu modul | Test + bukti delta + verify gate |
| **R2** | Perubahan menyentuh gate/authority | R1 + audit owner + jendela rollback eksplisit |

Kelas Deploy **terpisah** dari Kelas Perubahan. Contoh: Kelas B dengan dampak kecil = R0; Kelas C yang menyentuh gate = R2.

### 7.4 Format pesan komit wajib
```
[M##|KELAS-A|DEPLOY-R0] hipotesis singkat

kontrak: tidak berubah | berubah: <detail>
delta: <ringkas angka>
rollback: <sha/flag>
evidence: ops_audit_receipts/YYYY-MM-DD_M##_<kelas>.md
test-sha: <sha>
deploy-sha: <sha>
```

---

## BAGIAN 8 — ROLLBACK

| Kelas | Mekanisme rollback |
|---|---|
| A | `git revert <sha>` |
| B | `git revert <sha>` |
| C | `git revert <sha>` **atau** flag config (`FLAG_X=0`) yang mematikan perilaku baru |
| D | Tidak berlaku (butuh unfreeze ticket) |

**Aturan:** rollback **tidak boleh** melibatkan migrasi data, penghapusan state, atau langkah manual berantai. Jika butuh >1 langkah → perubahan **tidak layak**, desain ulang.

---

## BAGIAN 9 — ANTREAN PRIORITAS

1. **A — Repair yang memblokir canonical.** Kriteria: gate M9B/M9C/M9D/M1/M21 berstatus `BLOCKED`, `WAIT_SOURCE`, atau `NOT_PUBLISHED`.
   Contoh saat ini (24 Nov 2026): kegagalan `spot-v4-macro-daily-0700-v1` karena baseline W45 kedaluwarsa = P1.
2. **B — Simplify.** Selalu boleh jika tidak ada A.
3. **C — Bounded Change** yang ada di backlog dengan hipotesis.
4. **D — Tidak ada**, selama freeze.

**Aturan pemilihan:** jika >1 item di kelas sama, pilih **delta metrik terbesar dengan risiko terkecil** (mis. jumlah gate yang terbuka kembali).

**Investigasi read-only (Kelas A investigasi)** boleh mendahului semuanya karena tidak mengubah apa pun.

---

## BAGIAN 10 — GUARDRAIL & DETEKSI

### 10.1 Guardrail-1: Kapabilitas
> Tambah modul / service / timer / feeder / gateway / pipeline / jalur data / sumber data / authority baru = Kelas D = TOLAK.

### 10.2 Guardrail-2: Secret
> Dilarang membaca `.env`, `EnvironmentFile`, API key, token Telegram, chat ID, SSH key, `/proc/*/environ` — bahkan untuk audit.

### 10.3 Deteksi otomatis Guardrail-1

Target skrip: `ops/governance/check_scope_v1.sh` (lokal VPS, wajib lulus sebelum deploy).

> **STATUS: BELUM ADA.** Pembuatan skrip ini adalah pekerjaan terpisah **Kelas C** (tooling baca-saja, tidak menambah kapabilitas runtime) dan belum boleh dianggap aktif sampai ada receipt-nya. Sampai itu terjadi, Guardrail-1 diperiksa manual lewat Pohon Keputusan Bagian 3.

**Cakupan yang sudah aktif (24 Nov 2026):** `ops/governance/check_canonical_governance_v1` menegakkan Guardrail-1 pada diff PR, tetapi hanya pada penanda Kelas D yang bisa dibuktikan dari nama path: berkas `.service`/`.timer` baru, path `feeder/`/`gateway/`/`pipeline/` baru, direktori top-level baru di luar himpunan existing, dan URL sumber eksternal baru di `config/`. Delta di dalam pohon existing (Kelas A/B/C) lolos gate ini tetapi tetap wajib bukti delta Bagian 6 — gate ini sinyal, bukan pengganti klasifikasi. `check_scope_v1.sh` tetap dibutuhkan untuk gating deploy di VPS.

Rancangan isi (untuk sesi implementasi berikutnya):

```bash
git diff --stat HEAD~1 HEAD > /tmp/diff.txt

# Kapabilitas baru
grep -E "\.(service|timer)$|feeder/|gateway/|pipeline/" /tmp/diff.txt \
  && echo "KELAS D TERDETEKSI" && exit 1

# Modul baru di luar whitelist existing
grep -E "modules/M[0-9]+/" /tmp/diff.txt \
  | grep -vE "M(08|09|10|11|12|13|14|18|19|20|21|22|23|24|27|37)" \
  && echo "MODUL BARU TERDETEKSI" && exit 1

# Sumber baru
git diff HEAD~1 HEAD -- sources.yaml 2>/dev/null \
  | grep -E "^\+.*(http|api|endpoint)" \
  && echo "SUMBER BARU TERDETEKSI" && exit 1

echo "Scope OK"
```

### 10.4 Deteksi Guardrail-2 (Secret)

Sebelum commit:

```bash
git diff --cached | grep -iE "(\.env|api[_-]?key|token|chat[_-]?id|ssh-rsa)" \
  && echo "SECRET TERDETEKSI" && exit 1
```

Jika gagal → perubahan **ditolak**, tanpa diskusi.

---

## BAGIAN 11 — UNFREEZE TICKET (Kelas D)

### 11.1 Format
File: `docs/canonical/unfreeze/UNFREEZE-YYYYMMDD.md`

```markdown
# Unfreeze Ticket — 2026-11-15
Kelas: D
Kapabilitas baru: <nama>
Alasan: <mengapa repair/simplify tidak cukup>
Dampak jika tidak dibuat: <canonical blocked / risiko>
Dampak jika dibuat: <modul baru, timer baru, dll>
Rollback: <mekanisme>
Masa berlaku: <sampai tanggal>
Disetujui: <nama owner>
```

### 11.2 Aturan
- Tanpa ticket → **D ditolak**, tanpa diskusi.
- Ticket **berjangka**; setelah habis → kapabilitas baru masuk audit (Kelas B: masih perlu? jika tidak, hapus).
- Maksimal **1 ticket aktif** pada satu waktu.
- **Mengaktifkan kapabilitas yang dimatikan** (mis. LIVE OFF → LIVE ON) **wajib** lewat ticket dengan alasan eksplisit dan jendela rollback.

### 11.3 Kuota saat ini
**0 / 1 terpakai.**

---

## BAGIAN 12 — SINKRONISASI DOKUMENTASI

- Setiap sesi **wajib** menambah satu baris log di `docs/ARCHITECTURE.md` (atau `docs/canonical/CHANGE_CONTROL.md` untuk perubahan tata kelola):
  ```
  YYYY-MM-DD HH:MM | M## | KELAS | DEPLOY | hipotesis | delta ringkas | status
  ```
- Perubahan kontrak **wajib** update blok `## CONTRACT: M##` pada sesi yang sama.
- Bukti delta **wajib** ada di `/mnt/spot/research/ops_audit_receipts/` pada sesi yang sama.
- **Tidak boleh** ada sesi yang mengubah kode tanpa 3 hal di atas.

---

## BAGIAN 13 — AUDIT BERKALA

### 13.1 Mingguan
- Jalankan pemeriksaan scope (manual sampai `check_scope_v1.sh` ada) pada seluruh diff minggu itu.
- Baca semua receipt minggu itu.
- Jika ada pelanggaran tak terdeteksi → evaluasi metode deteksi.

### 13.2 Bulanan
- Audit Kelas B: setiap modul ditanya *"masih perlu?"*. Jika tidak → jadwalkan simplifikasi/penghapusan.
- Timer/service idle >30 hari = kandidat B.

### 13.3 Setelah Unfreeze Ticket berakhir
- Audit kapabilitas baru: terbukti berguna? Jika tidak → hapus (Kelas B).

### 13.4 Setelah item P1 macro selesai
- Audit apakah `AUTO_PUBLISH_DISABLED` masih tepat atau seharusnya menjadi default-on. Ini **Kelas C**.

---

## BAGIAN 14 — KASUS CONTOH (dari audit 24 Nov 2026)

### Kasus 1 — Macro daily gagal (`VALID_WEEKLY_BASELINE_REQUIRED`)
Situasi: `spot-v4-macro-daily-0700-v1.service` exit 1 karena pointer baseline masih W45 sementara minggu berjalan W47.

- **Investigasi read-only dulu (Kelas A investigasi):** baca `latest_weekly_run.json` dan `macro_baseline_active.json`.
- Jika W46/W47 bisa diterbitkan dengan sumber dan logika publish existing → **Kelas C**, sesi terpisah, verify `m9b_gate` berubah.
- Jika butuh sumber baru atau mekanisme publish baru → **Kelas D**, butuh Unfreeze Ticket.
- Output investigasi: `/mnt/spot/research/ops_audit_receipts/2026-11-24_M_macro_A.md`.

### Kasus 2 — Market mover 1h/4h kosong
Klasifikasi tentatif **A (investigasi)**. Tentukan: bug komputasi (A), perubahan cara hitung (C), atau sumber memang tidak tersedia sehingga butuh sumber baru (D).

### Kasus 3 — Tiga SHA berbeda
**Bukan defect.** Tidak ada perbaikan, tidak masuk antrean. Ini memvalidasi Bagian 6.4.

### Kasus 4 — Capital Rotation nested STALE
Klasifikasi tentatif **A → C** setelah investigasi read-only. Outer FRESH, inner STALE.

### Kasus 5 — `spot-v4-dev-sonar-fresh` berstatus `activating`
Klasifikasi **A (investigasi)**. Bukan failed unit; bisa jadi long-running normal.

### Kasus 6 — Hapus 200 baris mati di M22
**Kelas B.** Bukti: net-line -200, output identik, test lama lulus. Deploy **R0**, tanpa ticket.

### Kasus 7 — Usul dashboard web baru
**Kelas D** (modul + consumer baru). Tanpa ticket → **ditolak**.

---

## BAGIAN 15 — RINGKASAN SATU HALAMAN

> **Klasifikasi dulu. Bukti delta wajib. Rollback satu langkah. Tambah kapabilitas = tolak. Jangan baca secret.**

- **4 kelas perubahan:** A (repair), B (simplify), C (bounded), D (new = tolak).
- **3 kelas deploy:** R0, R1, R2 (terpisah dari A/B/C/D).
- **2 guardrail:** kapabilitas + secret.
- **3 gerbang:** Pohon Keputusan → Bukti Delta → pemeriksaan scope.
- **1 jalur khusus:** Unfreeze Ticket (maks 1 aktif, berjangka).

Batas sesi: 20–30 menit, 1 modul, 1 hipotesis, 1 bukti, 1 rollback.
Lokasi bukti: `/mnt/spot/research/ops_audit_receipts/YYYY-MM-DD_M##_<kelas>.md`.
Batas bukti: level siklus/endpoint/JSON/diff — **bukan** kualitas sinyal.

---

## BAGIAN 16 — STATUS BERLAKU (24 Nov 2026)

| Item | Status |
|---|---|
| Owner Hard Freeze (24 Okt 2026) | **Digantikan** oleh rulebook ini |
| Kelas A/B/C/D | **Aktif** |
| Kelas Deploy R0/R1/R2 | **Aktif** (warisan) |
| Guardrail Secret | **Aktif** |
| Pemeriksaan scope otomatis | **Sebagian aktif**: Guardrail-1 di gate PR (lihat baris berikut); `check_scope_v1.sh` untuk deploy VPS masih **belum ada** (Kelas C, sesi terpisah) |
| `ops/governance/check_canonical_governance_v1` | **Selaras** sejak 24 Nov 2026: `validate_owner_existing_only` diganti `validate_capability_freeze` (Kelas D via path `.service`/`.timer`, `feeder`/`gateway`/`pipeline`, top-level baru, URL sumber baru di `config/`). Larangan menyeluruh atas "berkas baru" di luar docs/tests **dicabut**; kedalaman sebenarnya tetap ditentukan klasifikasi Bagian 2. |
| Unfreeze Ticket | **Aktif**, kuota 0/1 |
| P1 terbuka | Macro daily `VALID_WEEKLY_BASELINE_REQUIRED` (baseline W45, minggu W47) |
| Investigasi read-only tertunda | Market mover 1h/4h, Capital Rotation nested STALE, Sonar `activating` |
| Bukan defect | Tiga SHA berbeda (main / source / executable) |

**Sesi berikutnya yang direkomendasikan:** investigasi read-only P1 macro (Kelas A investigasi, ±20 menit), output = keputusan final P1 = C atau D.

---

**Berlaku efektif:** 24 November 2026
**Peninjauan berikutnya:** setelah P1 selesai, atau 30 hari, mana lebih dulu.
**Perubahan pada rulebook ini sendiri = Kelas C minimum** (bukan A), karena mengubah kontrak aturan sistem.
