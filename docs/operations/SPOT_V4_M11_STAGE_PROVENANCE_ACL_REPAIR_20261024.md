# M11 Stage Provenance ACL Repair — 2026-10-24

## Scope

Sesi ini hanya memperbaiki **M11 Stage provenance** pada existing Unified Opportunity owner.
Tidak ada perubahan pada M37/Web, Canonical READY, PAPER, BE, Telegram, entry policy,
strategy matrix, atau live order authority.

## Defect

Production `stage_provenance_cycle_diagnostics.json` berhenti pada:

```text
status = WAIT_SOURCE_PROVENANCE
reason = EXISTING_STAGE_LEDGER_CORRUPT_OR_WRITE_FAILED
checked = 0
```

Stage receipt ledger sendiri valid. Root cause ada pada validator private Native WATCH ledger:
operator memberi named POSIX ACL read-only untuk user SentinelX agar evidence VPS dapat
dibaca. ACL itu membuat effective mode terlihat sebagai `0640`, walaupun
`group::---`, `other::---`, dan named user hanya `r--`. Validator lama menolak
semua mode bits `& 077`, sehingga ACL observability read-only disalahartikan sebagai
broad permission.

## Repair

Merge implementation: `a5ce67a3995ba555c8dd113470c0a82358d1acd1` (PR #1601).

`native_watch_ledger_rotation_v1.py` sekarang:

- tetap menerima ledger normal `0600`;
- menerima effective `0640` hanya bila POSIX ACL membuktikan owner `rw`,
  group/other tidak punya akses, ACL mask read-only, dan named user hanya read-only;
- tetap fail-closed untuk plain `0640` tanpa ACL terverifikasi, `0644`, named group,
  write/execute ACL, symlink, archive sequence corruption, duplicate receipt, truncated
  JSONL, dan signature/hash mismatch.

Tidak ada perubahan pada pembentukan Stage, lane, setup, qualification, READY, atau order.

## Test evidence

Targeted tests pada merged code:

```text
native watch ledger rotation + existing Stage owner writer = 30 PASS
live production ledger precheck                           = PASS
signed Native WATCH receipts verified                    = 1232
archive segments                                         = 4
active receipts                                          = 188
pending split                                            = false
```

Shadow reproduction dengan exact merged code dan copy production state juga menghasilkan:

```text
status                = PASS_RESEARCH_STAGE_RECEIPT_CYCLE
checked               = 5
receipts_appended     = 0
native_watch_appended = 3
ready_mutation        = false
paper_mutation        = false
live_order_change     = false
```

## Deployment

Immutable release path:

```text
/opt/bottrade-spot/releases/a5ce67a3995ba555c8dd113470c0a82358d1acd1
```

Deployment menggunakan existing `spot-v4-unified-bs-v1.service` dan timer existing.
Tidak dibuat scheduler atau owner baru.

Catatan: deployment attempt pertama melakukan rollback karena deploy monitor mengambil
baseline diagnostics sebelum old service selesai. Journal membuktikan diagnostics
`2026-10-24T11:30:01Z` berasal dari old release process yang baru selesai
`2026-10-24T11:30:50Z`. Gate deployment diperbaiki agar baseline dibaca setelah old
service inactive. Ini adalah correction pada deployment verification, bukan perubahan
logic M11.

## Production acceptance

**Status: PENDING_VPS_VERIFY**

Acceptance final wajib:

```text
PASS_RESEARCH_STAGE_RECEIPT_CYCLE
checked > 0
native_watch_enabled = true
ready_mutation = false
paper_mutation = false
be_mutation = false
live_order_change = false
timer = active/enabled
ExecStart = exact merged release a5ce67a3...
```

Dokumen ini tidak boleh dipromosikan menjadi DONE sampai natural timer cycle production
memenuhi acceptance di atas.
