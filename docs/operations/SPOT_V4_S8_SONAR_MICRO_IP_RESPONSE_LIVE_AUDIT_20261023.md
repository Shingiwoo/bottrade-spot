# S8 Sonar — Live BS/PAPER IP header audit after Micro admission source PR #1506

Date: 2026-10-23 around 09:08 WIB, read-only. Original production broker services, schedules, files, and market request patterns unchanged.

## Observed

- PR #1506 merged: offline UID980 Micro request allowlist and fail-closed global quota contract. The 140 nonroot unit/regression tests pass. This does not add a producer or an exchange request.
- Journal evidence from existing Binance public-market responses, no new fetch:
  - PAPER owner from its 2026-10-23T02:07:49Z and 02:08:49Z events: the X-MBX-USED-WEIGHT-1M observations included 292, 294 and 70; HTTP200; shared_ip_quota_governor=false.
  - BS owner at 2026-10-23T02:08:51Z and 02:08:54Z: the corresponding header observations included 72 and 78; HTTP200; live_quota_governor=false, owner_only_usage_attributable=false.
  - These are **IP-level headers** at distinct times and a calendar-minute rollover, not per-owner quotas or independently guaranteed future capacity.
- Protected Micro latest timestamp still 2026-10-11; Micro service wrapper remains absent, dedicated /run/bottrade-spot-public-market/micro/market.sock absent. Existing PAPER sidecar reports SKIP_S8_MICRO_PARENT_NOT_ROOT, BS Sonar reports SKIP_S8_SONAR_STATE_NOT_RESTORED.
- The last protected Micro archive had 407 symbols; Micro market request estimated 928 weight/min from its original exchangeInfo+24h+1m rolling queries. No dynamic current Binance limit or all-tenant shared-IP ownership/reservation was attested. No third sender approved.
- Nine-file, 954,546,364-byte canonical Sonar historical backup and Web STALE status remain untouched. No PAPER/READY/BE/LIVE/Telegram changes.

## Binding conclusion

A live sender can only be authorized with a separately reviewed **atomic cross-process all-IP admission**, trustworthy used-weight evidence, current dynamic limit, unknown-sender handling, 429/418 backoff, kernel peer identity and rollback. PR #1506's synthetic unit tests are not authorization for production.

**Verdict: MICRO_SOURCE_CONTRACT_PASS / EXISTING_SENDER_HEADER_EVIDENCE_PASS / SHARED_IP_GOVERNOR_NOT_LIVE / MICRO_AND_SONAR_PRODUCER_HOLD.**
