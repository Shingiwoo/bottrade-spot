# v3.3.22 Replay Discovery and Early Trigger Fix

## Fixed defects

1. Historical replay no longer disappears when Main has no eligible lane.
2. ZKC/ZAMA validators cannot pass when artifacts or candidates are absent.
3. Pullback execution no longer waits exclusively for a 15m StochRSI curl.
4. A completed pump peak remains in phase memory for 24 hours.
5. WAIT_RETEST records are replay-eligible.

## Pullback contract

Setup:
- 15m Pullback lane eligibility remains unchanged.

Execution:
- closed 5m EMA13 reclaim; or
- closed 5m micro-LH reclaim; or
- two-bar EMA13 acceptance with rising EMA13.

Existing entry-zone, invalidation, TP1-room, R:R, anti-chase, spread, and
post-pump gates remain mandatory.

## Acceptance

`replay_zkc_zama_v3322.sh` derives each peak from Binance 15m candles,
sweeps pre-peak checkpoints, samples post-peak checkpoints, writes one
consolidated artifact, and fails closed when:
- ZKC has no valid early READY;
- ZKC first becomes READY after peak;
- a post-pump ZKC record becomes READY;
- ZAMA has no valid CONTINUATION_RECLAIM READY;
- artifacts are absent or invalid.
