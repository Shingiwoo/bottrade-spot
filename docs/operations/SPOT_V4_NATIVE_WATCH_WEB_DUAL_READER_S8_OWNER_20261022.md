# Native WATCH Web 1.0/1.1 reader-first and S8 exact owner — 2026-10-22

## Actual current production blocker

PR #1459 FAST 15m provenance source was deployed as part of existing immutable
Unified BS release 72ff0ddb... under UID979 spotv4bs. WATCH_ONLY remained
OFF: the currently served Bottrade Web presentation release still rejects
Native Pattern-Lane WATCH schema 1.1.0 and uses old legacy /home/.../research.
Git main already had a 1.0/1.1 reader but the live presentation/current module
was an older, distinct SHA. The S8 state root has owner UID979 mode0700,
whereas the old reader admitted root-owned parent dirs only.

## Repair (existing read model only)

- Retain schema 1.0.0 and 1.1.0 support, SHA256 receipt validation, exact
  current Opportunity/episode/Market Context/Generation joins, bounded
  14-pattern geometry reason codes and explicit no-READY/BE/LIVE effects.
- For 1.1, a signed FAST 15m packet may be present in packet SHA map even if
  its frame was causally rejected and FAST stayed PARTIAL; it is not a reason
  to discard otherwise valid 1h/4h/1d evidence. Never accept an unattested
  15m frame, a contradictory FAST status, invalid native status, or a bogus
  diagnostic reason. Keep previously valid signed 1.1 packets compatible.
- Permit the original root-owned ledger and the existing S8 UID979 private
  ledger only (S8 parent 0700, file UID979 0600). Reject relaxed ACL and links.
- Web adapter native-only opt-in SPOT_V4_WEB_NATIVE_S8_READ_ONLY=READ_ONLY
  chooses the fixed /var/lib/bottrade-spot-s8/bs/research. It reads original
  Opportunity, Market Context, Phase3 and Generation from that SAME root;
  never joins native S8 ledger with historical /home context packets. All
  other Web board/READY/PAPER research roots remain unchanged. Invalid opt-in
  fails closed. Native WATCH projections still require exact candidate ID
  before appearing in reconciliation; do not invent cross-root opportunity.

## Process gates

Audit: current Web reader and scoped BS writer source, service isolation, prior
working Web release and two producer identity roots. Repair: 2 existing Web
modules only plus regression tests. Test: focused Web L2/L4, schema, adapter,
reconciliation, historic negative fixtures as UID0 in isolated source.
Deploy: approved immutable presentation release based on current serving
release, updating only the two reviewed modules, reader-first before BS writer.
Verify: Web /health and private response parity, effective opt-in, no source
leaks or READY grants; then enable existing BS Stage WATCH_ONLY on the same
UID979 owner. Require a naturally completed BS cycle, attested diagnostics,
and Web exact-current read result before claiming full WATCH deployment PASS.

This is an incremental bug-fix release, not a requirement to complete the
whole 8 Stage x 14 Pattern x 3 Lane roadmap. Keep original Web symlink and BS
drop-in under rollback if any admission or health check fails.
