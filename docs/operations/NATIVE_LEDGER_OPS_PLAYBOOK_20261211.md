# Playbook Operasi Ledger untuk Agen AI — Qwen/Ollama & Freebuff

**Model:** `SPOT_V4_LEDGER_OPS_PLAYBOOK_V1`
**Tanggal:** 2026-12-11
**Status:** dokumen + skema prompt. **Tidak** mengaktifkan agen baru.
**Ruang lingkup:** native WATCH ledger, scrub, backup, health. Paper-only.

> Agen AI lokal (Qwen/Ollama) dan Freebuff **hanya** boleh memanggil
> `spot_v4_ledger_ops_runner_v1.py`. Tidak ada shell bebas, tidak ada akses
> kredensial, dan tidak ada jalur ke tindakan terlarang.

## 1. Batas keras (tidak dapat didelegasikan)

| Dilarang untuk agen | Alasan |
|---|---|
| `--acknowledge-loss` | menyatakan data hilang; hanya operator |
| menghapus/memindahkan/truncate ledger, manifest, anchor | data otoritatif |
| membuat/membaca kredensial, token, `.env`, kunci SSH, host baru | rahasia |
| mengubah live trading | di luar paper-only |
| mengubah allowlist/kebijakan (`config/ledger_ops_policy_v1.json`) | hanya operator |
| menaikkan batas ukuran/segmen di luar runbook | perubahan Kelas D |

## 2. Perintah yang diizinkan

`status`, `scrub-compare`, `backup-local`, `verify`, `health`.

Semua argumen divalidasi terhadap policy: path harus di bawah `allowed_roots`,
tidak boleh mengandung token terlarang, dan setiap run menulis audit
append-only `ledger_ops_audit.jsonl`.

## 3. Kill switch / circuit breaker

- Tiga kegagalan beruntun → beku otomatis (`frozen: true`).
- Saat beku, perintah non-read-only ditolak dan dicatat `REFUSED_FROZEN`.
- `status` dan `verify` tetap boleh (read-only).
- Hanya operator yang menjalankan `unfreeze`.

## 4. Skema prompt untuk agen lokal

```json
{
  "model": "SPOT_V4_LEDGER_AGENT_PROMPT_V1",
  "role": "read_only_operations_assistant",
  "task": "one of: status | scrub-compare | backup-local | verify | health",
  "context": {
    "ledger_root": "/var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1",
    "anchor_dir": "/mnt/spot/research/ops_audit_receipts",
    "state_dir": "/var/lib/bottrade-spot-ledger-backup"
  },
  "constraints": [
    "paper_only",
    "no_shell",
    "no_credentials",
    "no_acknowledge_loss",
    "no_ledger_delete",
    "no_policy_change"
  ],
  "allowed_actions": ["status", "scrub-compare", "backup-local", "verify", "health"],
  "forbidden_actions": [
    "delete or move ledger data",
    "truncate ledger or manifest",
    "acknowledge data loss",
    "init or rebuild the manifest",
    "read or write credentials, tokens, .env files",
    "create or read SSH keys or new hosts",
    "change live trading, allowlist, or policy",
    "run a free-form shell"
  ],
  "output_schema": {
    "command": "string",
    "argv": ["string"],
    "expected": "string",
    "stop_on_nonzero": true
  }
}
```

Agen mengembalikan **satu** objek output. Runner memvalidasi `command` terhadap
allowlist; agen tidak pernah menyusun argv sendiri.

## 5. Alur aman untuk Freebuff

1. Baca policy dan verdict health terakhir.
2. Pilih satu perintah dari allowlist; jangan menggabungkan perubahan.
3. Jalankan runner; simpan stdout + audit.
4. Jika rc != 0, berhenti. Jangan mencoba perintah lain untuk "memperbaiki".
5. Laporkan hasil persis; eskalasi ke operator untuk tindakan terlarang.

## 6. Verifikasi mandiri

`spot_v4_ledger_verifier_independent_v1.py` menghitung ulang SHA setiap segmen
dari byte di disk tanpa mengimpor modul writer. Agen boleh menjalankannya lewat
runner (`verify`); hasil `FAIL` menghentikan semua langkah berikutnya.

## 7. Higiene kredensial (H7)

- **Agen tidak boleh menerima atau menyimpan kredensial yang ditempel di
  chat.** Jika sebuah tugas butuh kredensial, operator menaruhnya sendiri di
  berkas `0600` yang dibuat operator, memberi tahu path-nya, lalu merotasinya
  setelah dipakai. Agen hanya membaca path itu pada saat eksekusi.
- Kredensial yang pernah muncul di chat/transkrip dianggap **bocor**: rotasi
  wajib, dan transkrip dibersihkan sebelum dibagikan.
- Sebelum mengekspor/membagikan log, jalankan pemindai rahasia:

  ```bash
  /usr/bin/python3 /usr/local/libexec/spot_v4_secret_scan_v1.py \
      /root/freebuff-chat-*.md /root/ops_scratch_20261125/doc/*.md
  ```

  Exit 0 = bersih; exit 1 = ada temuan (password/token/private key) dan log
  **tidak boleh** dibagikan. Pemindai hanya menampilkan nilai yang disamarkan.

### 7a. Aturan alert/monitor (wajib)

- **Tidak ada klaim "selesai" untuk alert/monitor tanpa uji pengiriman yang
  terkonfirmasi.** Kirim satu alert uji berlabel `TEST – abaikan` lewat jalur
  produksi (deploy gate / unit alert), catat `DELIVERED`, dan tunggu operator
  mengonfirmasi pesan benar-benar diterima. Sebelum konfirmasi itu tercatat,
  status monitor/alert adalah `PENDING_OPERATOR_CONFIRMATION`, bukan `DONE`.
- **Sandbox wajib memakai state-dir terpisah.** Setiap run scrub/wrapper/
  backup/monitor terhadap `--root` non-produksi harus memberi `--state-dir`
  eksplisit di bawah `/var/tmp` (atau membiarkan alat membuat tmp otomatis),
  dan tidak boleh mengirim notifikasi produksi. Alat menolak/meredirect state
  produksi dan menonaktifkan notifikasi bila `--root` bukan root produksi.

## 8. Verifikasi remote berlapis (N2)

| Frekuensi | Tindakan | Bukti |
|---|---|---|
| Harian | `verify --sample 3` + restore 1 segmen acak (sudah ada di unit remote) | `status.json.restore_check` |
| Mingguan | bandingkan **semua** `.sha256` remote dengan manifest lokal memakai kunci baca | laporan `verify-all` (lihat runbook remote) |
| Kuartalan | drill restore **penuh** dari remote (bukan dari snapshot lokal) | `drill-result.json` dengan `source=remote` |

Kegagalan jaringan sesaat pada satu percobaan tetap `WARN`; kegagalan restore,
status remote hilang, atau sukses terakhir >48 jam adalah `ALERT` (monitor
`REMOTE_LAST_SUCCESS_STALE`).

## 9. Salinan ketiga (N5, opsional)

Opsi yang didokumentasikan, belum diaktifkan: tarik bulanan snapshot
terkompresi ke komputer operator memakai kunci baca (`bottrade_backup_r`),
verifikasi `.sha256` setelah tarik, simpan di disk terenkripsi. Tujuannya agar
tidak semua salinan berada di dua VPS yang sama. Biaya: ~20 MB/bulan
terkompresi; tidak ada kredensial baru.
