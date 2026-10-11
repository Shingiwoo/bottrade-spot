# S8 G1/G2 root installation audit — 2026-10-11

**Result: G1 PASS, G2 PASS, S8 not activated.**

Operator reported a successful pinned virtual environment installation for source commit `db63782bb5658ef19440df016475489493fd12c3`, with 18 dependencies, 7 trusted application imports, and no broken requirements.

Independent read-only SentinelX audit verified:

- New root-owned release exists with exact source/tree/archive provenance.
- All **2703** application file checksums pass.
- All **2827** nested app entries and **5780** nested venv entries are root-owned, no writable group/other bits or symlinks.
- Dependency lock SHA256 is `b03cc94bb9425cce98bb2d7ec76f881d918c69b7712b25ae8a87117dcaecdff1`, consistent with install provenance.
- New interpreter passes pip check, 18 installed distributions and 7 application module origins.
- **272/272** isolated regression tests pass using the newly installed venv.
- Both live unit ExecStart configurations still reference the legacy Python, not the new release.
- Protected Micro directory remains accessible under UID980 ACL, and inaccessible to UID994. Protected packet contents were not independently read by UID994.

Read-only receipt on VPS:
`/mnt/spot/ext/tmp/spot-s8-g3-next-release-20261011/g1_g2_root_postinstall_uid994_attestation_20261011.json`

Receipt SHA256: `5343d8bec910a228e1d290ddbb2e08702286e7473438a7577f7f2c5fd69ed95b`.

**Pending:** UID980 credential/read-only packet test, frozen S7 lineage, effective PAPER/LIVE restrictions, actual single-owner Micro-to-FAST freshness, rollback-proof cutover.

**Decision:** `PASS_G1_G2_ROOT_RELEASE_ATTESTED_S8_NO_GO`. No service restart, trading or runtime cutover took place in this audit.
