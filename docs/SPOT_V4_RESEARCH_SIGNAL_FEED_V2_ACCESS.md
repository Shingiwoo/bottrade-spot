# Spot V4 Research Feed V2 Access Boundary

The public V2 contract remains at:

`/mnt/spot/research/contracts/spot_v4_research_signal_feed_v2.json`

BOTTRADE-EXECUTE runs as user `bottrade-execute`. The Spot root `/mnt/spot` remains private (`0750 root:root`); the producer deployment grants only POSIX ACL traverse permission (`--x`) on that parent to `bottrade-execute`. The research and contracts directories remain readable/traversable and the contract file remains read-only to the consumer.

This is intentionally narrower than changing `/mnt/spot` to mode `0755` and does not grant BE write permission to Spot state, P4F, READY, or any producer internals.

The access rule is producer-owned and versioned in `scripts/deploy_spot_v4_research_feed_v2_publisher.sh` so future BS deployments preserve the stable consumer boundary.

Safety invariants remain unchanged: research only, SIMULATE only, `execution_effect=NONE`, Live hard blocked, Futures unchanged.
