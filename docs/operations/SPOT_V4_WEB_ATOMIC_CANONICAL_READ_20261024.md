# SPOT V4 Web Atomic Canonical Read — Production Architecture Closeout 2026-10-24

Status: **REPAIR PASS / TEST PASS / DEPLOY PASS / NATURAL-CYCLE VERIFY PASS**

## Scope

Repair ini hanya mengubah existing M37/M39 Web presentation read boundary. Ia tidak mengubah Unified BS producer, Discovery, Stage, Entry, Qualification, Primary-4 tradeability rules, Canonical READY, PAPER, Telegram, BE, atau LIVE order.

Implementation:
- PR #1615
- merge `a34f32a0f1a3e481710e45469140aa7d753d207f`
- closeout PR #1616 / main baseline `a12ca178aa93383db69538aa366800bd374c4381`

Active immutable Web release:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-canonical-snapshot-stability-a34f32a0-20261024
```

Exact rollback:

```text
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/aef0558081b821191c0db83218807a048d490f3f
```

## Incident / root cause

Web process tetap hidup, Cloudflare tidak menunjukkan incident pada exact failure window, dan Web→Binance requests tetap HTTP 200, tetapi `/api/v3/live-root` dapat 503 ketika Unified BS sedang menulis generation baru.

Existing `_snapshot_cached()` sebelumnya membuang effective cache validity begitu producer fingerprint berubah. Snapshot kemudian dibangun dari beberapa producer-owned files yang diperbarui bertahap. Di tengah cycle, Web dapat membaca mixed generation dan fail walaupun generation sebelumnya sudah lengkap dan tervalidasi.

Ini adalah **consumer atomicity defect**, bukan bukti Binance down, bukan Primary-4 defect, dan bukan alasan mengubah producer/trading authority.

## Current atomic-read contract

M37 Web menggunakan producer fingerprint di sekitar rebuild:

```text
fingerprint_before
-> build/revalidate canonical presentation snapshot
-> fingerprint_after
```

Snapshot baru hanya boleh menjadi cache current bila:

```text
fingerprint_before == fingerprint_after
AND canonical read/validation succeeds
```

Jika producer berubah selama read atau source sementara tidak konsisten:

1. Web tidak commit mixed-generation candidate.
2. Bila ada cache dari **last completed validated canonical snapshot** dan `ui.source_evaluated_at` berumur <= 600 detik, Web mengembalikan deep copy cache itu dengan:
   - `ui.status=UPDATING`
   - `canonical_update_in_progress=true`
   - `presentation_snapshot_mode=LAST_COMPLETED_CANONICAL`
   - `update_reason=<exact reason>`
   - `last_completed_snapshot_age_seconds`
   - `decision_authority=NONE`
   - `execution_effect=NONE`
   - `presentation_only=true`
3. Jika tidak ada completed cache yang sah, source timestamp invalid/future, atau grace >600 detik, Web tetap **fail closed**.
4. Setelah producer selesai dan fingerprint stabil, read berikutnya commit generation baru dan kembali `FRESH`.

Reason baru:

```text
PRODUCER_SNAPSHOT_CHANGED_DURING_READ
```

Existing transient retry `CONSUMER_SNAPSHOT_IN_PROGRESS` tetap berlaku. Atomic-read grace **bukan general stale-cache fallback** dan tidak boleh dipakai untuk menyembunyikan source stale yang bukan akibat bounded producer update.

## Module ownership

- **M36 Unified BS scheduler/producer:** tetap menulis canonical source menurut existing owner/cadence. Tidak diubah.
- **M37 Web read model:** pemilik atomic consumer boundary, cache/fingerprint validation, `UPDATING` presentation semantics.
- **M39 Web deployment:** immutable release/symlink/rollback.
- **M40 QA/receipts:** tests, production receipt, natural-cycle verification.
- **M21 READY / M22 PAPER / Telegram / BE:** unchanged.

## Access / operational boundary

Normal diagnosis:
- loopback `/health`, `/api/latest`, `/api/v3/live-root`
- Web service status/journal
- active `presentation/current`
- Git `spot_v4_web/app.py` and focused tests

Root is required only for:
- immutable Web release creation/ownership
- atomic symlink cutover/rollback
- `fresh-rotation-web.service` restart
- root-owned deployment receipt inspection when delegated read is absent

A Web-only atomic-read repair must **not** restart Unified BS or PAPER merely because Web was unavailable during a producer write.

## Production verification

Deployment receipt:

```text
/mnt/spot/research/ops_audit_receipts/root/web_atomic_snapshot_a34f32a0_20261024.txt
```

Recorded acceptance:
- Python compile PASS
- focused tests 8/8 PASS
- `git diff --check` PASS
- canonical governance PASS
- documentation sync PASS
- localhost/domain observation: 155/155 + 155/155 HTTP 200 across three windows
- natural `UPDATING / LAST_COMPLETED_CANONICAL` observed with `PRODUCER_SNAPSHOT_CHANGED_DURING_READ`
- next read naturally returned new `FRESH` generation
- no new Cloudflare request error / HTTP 503 during observed production window
- no READY/PAPER/Telegram/BE/LIVE mutation

Current post-closeout audit also verifies:
- active release is `web-canonical-snapshot-stability-a34f32a0-20261024`
- `fresh-rotation-web.service=active/running`
- `/health`, `/api/latest`, `/api/v3/live-root`, `/candidate` HTTP 200
- M37 remains `M37_PRIMARY4_TRADEABILITY_V1`
- selection remains `EXACT_CURRENT_M19_TRADEABILITY_LEXICOGRAPHIC_NO_SCORE`
- weak padding remains false

## Telegram / external contracts

Telegram contract is explicitly unchanged by this repair. No Telegram route, public ID, message lifecycle, dedup, READY owner, or sender is modified.

External Intelligence and other independent sources keep their own freshness. A completed Web canonical snapshot does not make an independently stale source fresh.

## Known separate observation

During production verification Unified BS could remain `activating` beyond the nominal five-minute timer interval. This was recorded as a **separate producer-performance observation** and intentionally not mixed into the atomic Web repair. Future work on that symptom must begin at M36 and remain its own bounded repair session.

## Repair rule for future recurrence

For “API unavailable while BS is updating”:
1. identify whether the producer fingerprint is changing;
2. inspect Web atomic state/reason and cache source age;
3. verify last completed snapshot is still within the 600-second contract;
4. do not broaden stale fallback;
5. do not modify M19/Primary-4/READY to solve a presentation atomicity defect;
6. root cutover only if source repair is actually required.

