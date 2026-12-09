# Ringkasan Bukti — Native WATCH Ledger (2026-12-09)

**Status:** `DOCS + SANDBOX EVIDENCE / NO PRODUCTION CHANGE / NO DEPLOY`
**Ruang lingkup:** ringkasan angka kunci dari sesi 2026-12-09. JSON besar, dump, dan data
pelanggan **tidak** disertakan; angka lengkap ada di arsip operator di luar repo.

---

## 1. Klasifikasi wrapper: tabel input → keluaran persis

Fungsi murni `classify()` pada commit `8678587`, dijalankan dengan input buatan (rc, problems,
status, reason, jumlah segmen, jumlah anchor). `segment_cap=512`, `alarm_fraction=0.8`,
`stale_segments=6`.

| Kasus | level | reasons |
|---|---|---|
| `PASS`, `problems=[]`, rc0, seg71/anchor71 | `OK` | `[]` |
| `INVALID`, `MANIFEST_ANCHOR_MISMATCH`, `[ANCHOR_MISMATCH]`, rc2, seg71/anchor67 | `WARN` | `["ANCHOR_STALE"]` |
| idem, seg74/anchor67 | `WARN` | `["ANCHOR_STALE","ANCHOR_STALE_DEEP:7seg"]` |
| `PASS`, `problems=[]`, rc0, seg77/anchor71 | `WARN` | `["ANCHOR_STALE_DEEP:6seg"]` |
| `INVALID`, `[SHA256_MISMATCH:000003]`, rc2 | `ALERT` | `["SHA256_MISMATCH:000003"]` |
| `INVALID`, `[ANCHOR_UNREADABLE,ANCHOR_MISMATCH]`, rc2 | `ALERT` | `["ANCHOR_UNREADABLE","ANCHOR_UNREADABLE"]` |
| `PASS`, seg410/anchor409, rc0 | `ALERT` | `["CAPACITY_ALARM:410/512"]` |
| tidak ada report, rc1 | `ALERT` | `["SCRUB_TOOL_FAILED"]` |
| `PASS_GROWTH`, `problems=[]`, rc0 (wrapper v2) | `WARN` | `["PASS_GROWTH","ANCHOR_STALE:3seg"]` |
| `PASS_GROWTH`, `problems=[]`, **rc2** | `ALERT` | `["SCRUB_NONZERO_WITHOUT_PROBLEMS"]` |
| status tak dikenal, `problems=[]`, rc0 | `ALERT` | `["SCRUB_UNKNOWN_STATUS:SOME_NEW_STATUS"]` |
| `PASS`, reason tak dikenal, `problems=[]`, rc0 | `ALERT` | `["SCRUB_UNKNOWN_STATUS:NEW_REASON_TOKEN"]` |
| `INVALID`, reason exception bebas, rc2 | `ALERT` | `["SCRUB_NONZERO_WITHOUT_PROBLEMS"]` (tidak berubah) |
| `ALERT_PREFIX_TAMPERED` / `ADVANCE_REFUSED_*`, rc0 | `ALERT` | status tersebut |
| timeout scrub | `ALERT` | `["SCRUB_TIMEOUT"]` |

**Kontradiksi D1 diselesaikan:** baris "status baru + `problems=[]` + rc=2 → OK" **tidak benar
untuk kode yang berlaku**. `classify()` baris 83–86 menambahkan `SCRUB_NONZERO_WITHOUT_PROBLEMS`
untuk `rc != 0` tanpa problems, sehingga rc=2 sudah `ALERT`. Satu-satunya celah senyap adalah
**rc=0**; wrapper v2 menutupnya lewat allowlist status/reason.

## 2. Opsi C — retry deterministik (A3)

Kerusakan disuntikkan dengan membalik 1 byte di tengah salinan pada fungsi baca; salinan hanya
ditulis setelah verifikasi.

| Kasus | Iterasi | Terdeteksi | Retry | Hasil |
|---|---|---|---|---|
| RECOVER (rusak pada percobaan pertama) | 60 | 60 | 60 | 60/60 valid + subset ledger |
| EXHAUST (rusak setiap percobaan) | 60 | 300 | 240 | 60/60 gagal keras, 0 salinan buruk |

## 3. Kapasitas 2048 — dua skala yang berbeda

| Skala | N=1024 | N=2048 |
|---|---|---|
| Uji **jumlah berkas** (segmen sintetis 2 KB, ledger 80/160 MiB) | manifest 501.822 B; scrub 862 ms | manifest 1.003.582 B; scrub 1.690 ms |
| **Ekstrapolasi byte** (2048 × 8 MB ≈ 16,4 GB) | — | scrub v1 ±101–235 s; prefix-hash ±20 s; re-seal restore ±398 s; memori <10 MiB; disk backup ≥40 GB (usul 60 GB) |

Timeout wrapper **600 s tetap cukup** (margin ≥2,5× pada scrub terburuk 235 s). `MAX_MANIFEST_BYTES`
dinaikkan ke **4 MB**. Tahap 1 disarankan sebelum ±1.000 segmen, **bukan** prasyarat menaikkan cap.

## 4. Wrapper v2 — bukti uji

- `pytest -v tests/ops/test_spot_v4_native_ledger_scrub_scheduled_v1.py` → **25 passed**.
- Canary release-root palsu, `--no-notify`, tanpa jaringan:
  `clean_pass=OK`, `pass_growth=WARN`, `unknown_status=ALERT`, `timeout=ALERT`, `child_leftover=none`,
  `notification_sent=false` pada semua kasus.
- SHA berkas yang diuji = `9f0304df7fb5d1e0be6ab118780b08805950f33e0366e4a20be6f7c02ea40682`.
- SHA salinan terpasang sebelum deploy = `61f377c62b64f0f420a4d7ccbefbdce49e84ce6f3d3021af25f5d2a047bc9216`.

## 5. Produksi (referensi awal sesi, tidak diubah)

| Objek | Nilai |
|---|---|
| Segmen | 82 |
| `sha256` manifest | `5b860e9c488816649b10efc4c4bf66f11c59bdba88bacba524d2a80d2a29c368` |
| `sha256` anchor | `737313b16700bf42eec4dc017509db01c323069b66301a1360ab6c3cd338a58e` |
| Rilis berjalan | `eb93c4885e8cd2b136fc2916d23448a85446ea60` |

Tidak ada deploy, restart, perubahan unit/timer, atau tulisan ke ledger/manifest/anchor pada sesi ini.

## 6. Sentinels/akun layanan

`sentinelx` = akun layanan (`uid=994`, shell `/bin/false`, anggota `bottrade-data`), menjalankan
`sentinelx-cloud-core` dan 14 unit `spot-v4-*`. Tidak ada unit `sentinelx` yang menyebut path
ledger native dan tidak ada fd ledger terbuka. Klaim "tidak ada pembaca" diturunkan menjadi
**BELUM DIKONFIRMASI OPERATOR**; keputusan ACL menunggu operator.

## 7. Indeks dokumen

| Dokumen | Isi |
|---|---|
| `NATIVE_LEDGER_ANCHOR_PREFIX_DESIGN_20261209.md` | desain + **§3a Tahap 1 final** (v1-compatible, guard, matriks, sesi) |
| `NATIVE_LEDGER_RESTORE_RUNBOOK_V2_20261209.md` | restore per-berkas, ACL, §7a dikoreksi |
| `NATIVE_LEDGER_CAPACITY_2048_RUNBOOK_20261209.md` | runbook kapasitas + §2a ekstrapolasi byte |
| `NATIVE_LEDGER_BACKUP_TICKET_V3_20261209.md` | tiket backup + A3 + lingkup `ops_scratch_20261125` |
| `NATIVE_LEDGER_MANUAL_ADVANCE_PROCEDURE_20261209.md` | prosedur advance operator |
| `NATIVE_LEDGER_PR1920_REVIEW_NOTE_20261209.md` | catatan review PR #1920 |
| `NATIVE_LEDGER_WRAPPER_V2_RECEIPT_DRAFT_20261209.md` | draf receipt Kelas D wrapper v2 |

## 8. Scan rahasia sebelum commit

Perintah (pola token bot, chat id numerik, private key, AWS/GitHub key, SSH key, password/secret):

```bash
grep -nE 'bot[0-9]{6,}:[A-Za-z0-9_-]{20,}|[0-9]{8,12}:[A-Za-z0-9_-]{30,}|-100[0-9]{8,}|chat_id[[:space:]]*[:=]|TELEGRAM_(BOT_)?TOKEN[[:space:]]*=|BEGIN [A-Z ]*PRIVATE KEY|AKIA[0-9A-Z]{16}|ghp_[A-Za-z0-9]{20,}|ssh-(rsa|ed25519) [A-Za-z0-9+/]{20,}|password[[:space:]]*[:=]|secret[[:space:]]*[:=]' \
  docs/operations/NATIVE_LEDGER_*.md /root/ops_scratch_20261125/doc/*.md
```

Hasil: **NO_HITS**. Satu-satunya kemunculan kata "token/chat ID" adalah kalimat larangan
("tidak membaca `.env`, token, chat ID"), bukan nilai rahasia.
