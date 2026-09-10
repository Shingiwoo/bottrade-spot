# Settlement Feed V1 systemd ReadOnlyPaths fix

`systemd-analyze verify` showed that environment substitutions are not expanded in `ReadOnlyPaths=` for `${BS_FROZEN_DIR}` and `${BS_SETTLEMENTS_DIR}`. Those entries were therefore ignored.

The publisher already uses `ProtectSystem=strict`, which makes the filesystem read-only except the explicitly writable research contract path. The fix keeps `/mnt/spot/research/publisher` explicitly read-only and removes the invalid variable-based path entries. `ExecStart` continues to consume the producer-owned frozen and settlement directories from `settlement.env`.

No strategy, READY, order, Live, or Futures behavior changes.
