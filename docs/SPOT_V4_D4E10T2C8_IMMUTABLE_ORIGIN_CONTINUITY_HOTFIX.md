# D4E10T2C8 immutable-origin checkpoint-continuity hotfix

## Proven defect

Production full-owner fallback forensic found:

- 48 `CHECKPOINT_IDENTITY_MISMATCH`;
- 48/48 fallback symbols changed `origin_observation_id`;
- 48/48 changed `lineage_id`;
- rolling 72-hour origin eviction was historically reconstructed for all 48;
- terminalization and ordinary bounded cycles were ruled out.

`canonical_continuation_observations()` selected an apparent immutable origin
only after applying the continuation rolling-retention window.

## Fix contract

Existing continuation fields keep their current rolling-window semantics.

New metadata:

- `immutable_origin_observation_id`
- `immutable_origin_checkpoint_at`
- `immutable_origin_first_discovered_at`

New checkpoints use those immutable fields for identity.

For already-valid legacy checkpoints, the persisted checkpoint remains
authoritative for only:

- `lineage_id`
- `scan_anchor_at`

Current symbol, cutover, previous terminal, strategy version and detector
contract must still validate exactly. Invalid/corrupt checkpoints are never
adopted.

This avoids changing historical detection fingerprints, because detection
fingerprints include `lineage_id`.

## Explicitly unchanged

- room minimum 4%;
- freshness 12m;
- risk;
- SMC;
- anti-chase;
- FAIR;
- max symbols 60;
- Telegram;
- live-order policy;
- signal qualification math.
