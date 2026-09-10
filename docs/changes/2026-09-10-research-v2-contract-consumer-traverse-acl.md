# Research V2 contract consumer traverse ACL

Root cause: `/mnt/spot` is intentionally `0750 root:root`, so the BE service user could not traverse to the otherwise-readable stable research contract. Direct consumer tests outside the service sandbox could therefore pass while systemd intake failed.

Fix: the BS publisher deployment grants `bottrade-execute` only `--x` ACL on `/mnt/spot`; it does not make the Spot root world-readable and does not grant BE write access. The stable contract remains `/mnt/spot/research/contracts/spot_v4_research_signal_feed_v2.json`.

No strategy, READY, order, Live, or Futures behavior is changed.
