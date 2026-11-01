# S8 compact JSON flag forwarding correction — 1 Nov 2026

## Observed production mismatch
Initial source PR #1865 enabled scanner --compact-json but the deployed S8 native launcher passed only --omit-csv even though the S8 service environment contained BOTH opt-ins. Live process argv was observed and confirmed: --omit-csv true, --compact-json false. Therefore **the initial deployed change is CSV omission only**; no new compact JSON output had been proved. Do not claim compact-output success from initial release a6c0f75b.

## Correction
One S8 native launcher conditional now forwards --compact-json only when SPOT_V4_S8_DISCOVERY_COMPACT_JSON=1; default behavior remains unchanged. Pure-BS EXPECTED_BLOBS pins the new launcher Git SHA. A new runner-captured fixture verifies both flags are present under explicit opt-ins and absent by default. This is only scanner file-format behavior, no strategy/READY/PAPER/Telegram/BE/LIVE or external market API changes.

## Production acceptance
Use an immutable exact-merged-SHA S8 release and a versioned Web-independent unit override, retaining old release for rollback. Test natural completed scanner run output: zero result CSV, compact JSON byte-for-byte, original incremental JSONL/READY readable, successful BS/Pure/Fresh operation, and Web healthy. No forced concurrent writer or deletion of historical JSON/JSONL. Initial deployed opt-in remains unproven for compact JSON until this test passes.
