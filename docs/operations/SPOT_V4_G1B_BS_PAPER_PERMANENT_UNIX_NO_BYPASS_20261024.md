# G1B BS + frozen PAPER persistent kernel Unix-only egress restriction

Date 2026-10-24 WIB. Source and scoped VPS maintenance, NOT a statement that global Binance public-IP governor is LIVE.

## Source and Binance requirements

Binance official Spot REST request weights and HTTP429/418: https://developers.binance.com/en/docs/products/spot/rest-api. The existing reviewed G1B unified market gateway exclusively sends public HTTPS when the full root-owned entire-IP policy exists; without that policy, all market requests MUST be rejected. BS and PAPER source already supports optional governed_uds via exact singleflight wrapper and peer SO_PEERCRED. Previous actual Web–BS–PAPER coordinated no-policy Unix-only negative rehearsal PASS (PR #1571), and Web's separately reviewed dynamic nft-cgroup firewall is now permanently active, preserving FRESH WSS9443 (PR #1572/#1573).

## One strict cutover without touching market/PAPER contract

Two static source-only systemd service dropins with late-sorted numbers 99 enforce existing BS and PAPER governed_uds mode and PrivateNetwork=yes, RestrictAddressFamilies=AF_UNIX, IPAddressDeny=any, NoNewPrivileges=yes and NO ambient/bounding capabilities. Original ExecStart/Python virtual environments/source releases/sockets remain unchanged, including frozen PAPER source. No new market requests or endpoints added. Their two original high-frequency market timers are PAUSED during the missing-policy admission HOLD to avoid log storms and stale signals being mistaken for actionable READY. This intentionally prevents fresh S8 BS/PAPER market snapshot updates; user confirmed the system is development-stage without active trading.

## Verification, restoration and scope

Only deploy after original service+timer active status, original source SHA hashes and WebSocket current freshness are saved to root-only rollback. Stop only the two S8 market timers, install one dropin per broker, verify units, restart only BS/PAPER, read actual kernel unit network restriction and test original fixed UID979 and UID978 market Unix sockets. With no root policy both must fail closed BEFORE any upstream Binance HTTP; no external established TCP for either broker. Web UI 200, WebSocket FRESH, global gateway held, Micro historic files protected.

Rollback (root manifest) removes ONLY these two 99 dropins, daemon-reloads, restarts the two original broker services and their two market timers, verifies direct receipts and Web continuity. No source modifications to trading/PAPER business code. Restoring direct modes without complete-IP governor loses the no-bypass enforcement; require explicit operator review.

Following this milestone, global-IP owner attestation remains a separate task. Need distinguish non-Binance service transports SentinelX, Telegram, CoinGecko from Spot Binance REST and enumerate all intermittent tasks, then create a genuine root-attested inventory and REAL SAME-IP governor first and next minute commits before market timers can resume. Only then admit Micro UID980 and Sonar fresh writer. A single socket sample never authorizes attestation.

PREDEPLOY: SOURCE_BS_PAPER_UNIX_ONLY_READY / LIVE_GLOBAL_IP_GOVERNOR_HOLD / MICRO_SONAR_LIVE_HOLD.

## Actual VPS root rollout — 2026-10-24 06:18–06:21 WIB

- Source PR #1575 MERGED SHA e47ea07d77b6d8195f6daedb2e510467b4ec62dd. Four focused source tests PASS. The root deployment stages exact merged two 99-numbered systemd dropins, only changes the environment/network lockdown of existing pinned brokers and never touches their original ExecStart, frozen PAPER contract modules or current Python releases.
- Two original market timers spot-v4-unified-bs-v1.timer and spot-v4-canonical-signal-dev-paper-v1.timer were deliberately PAUSED; both remained INACTIVE after successful cutover. No trading live; new BS/PAPER snapshots necessarily stop refreshing while root global policy is absent. Web rolling WSS9443 remains FRESH and the protected static Web nft firewall remains active.
- Original first installation attempt was automatically rolled back because service ActiveState was returned before market Unix socket file was created (FileNotFoundError on first BS peer request). A second attempt tested correctly and failed acceptance only because WebSocket was checked at a single transient stale instant. Both attempts removed only the new BS/PAPER overrides, restarted original brokers and market timers; all previous sources and Web remained healthy.
- Third attempt used bounded Unix socket connection readiness and WS freshness polling. **ACTUAL PERMANENT CUTOVER PASS:** fixed UID979 BS and UID978 PAPER public klines via their original sockets both returned real MARKET_ONLY_DENIED without root global attestation, with zero outbound TCP connections from either broker. Effective systemd for both: PrivateNetwork=yes, RestrictAddressFamilies=AF_UNIX, IPAddressDeny=0.0.0.0/0 ::/0 and SPOT_V4_G1B_PUBLIC_SENDER_MODE=governed_uds. Web /health, /macro, /sonar HTTP200; market WebSocket connected=true/stale=false. Both timers stayed inactive. No private requests, actual Binance weight ledger, trades or Sonar writes were initiated.
- Root mode0600 rollback /opt/bottrade-spot/rollback/g1b-bs-paper-unix-only-e47ea07d-20261024/rollback_manifest.json contains original systemd unit text and network settings, two exact merged source checksums, actual denial and socket observations, and steps to remove ONLY the new overrides. Explicit reactivation of original market timers requires an operator decision, because returning to direct mode loses kernel no-bypass.
- Read-only actual TCP sample immediately preceding rollout showed BS and PAPER on 443, Web on 9443, and separate services SentinelX (UID994), Shingiwoo Telegram adapter (UID991), and CoinGecko USDtD provider (UID974, intermittently) on 443. These are distinct service identities, NOT evidence that any made Binance Spot REST calls. Original G1B inventory model counts every outbound 443 socket from any unrelated service as an unadmitted owner; it also reports UNKNOWN_PROCESS if ss has a transient fd without PID. The root sample cannot prove complete same-IP owner attestation, and no policy has been created or falsely approved.

POSTDEPLOY verdict: BS_KERNEL_UNIX_ONLY_PASS / PAPER_KERNEL_UNIX_ONLY_PASS / WEB_HTTPS_NO_BYPASS_AND_WSS_FRESH_PASS / BS_PAPER_MARKET_TIMERS_INTENTIONALLY_PAUSED / FULL_IP_OWNER_ATTESTATION_HOLD / LIVE_QUOTA_LEDGER_HOLD / MICRO_SONAR_LIVE_HOLD.

## Actual root six-snapshot HTTPS owner census — 2026-10-24 06:23 WIB

The VPS read-only root inventory sampled six established TCP snapshots in about three seconds, attributing cgroups from procfs and omitting all remote addresses. Root-only mode0600 record:
 /opt/bottrade-spot/rollback/g1b-bs-paper-unix-only-e47ea07d-20261024/last_preflight_egress_census.json

Canonical SHA256: 4e2a7f052f98f144cbd32ec6441dfc754d767ac1a5cdaa7734ecba3d04e30f40.

All six snapshots observed Web UID0 market WebSocket remote port9443; SentinelX UID994 remote HTTPS port443; Shingiwoo Telegram UID991 remote HTTPS port443. No unknown PID appeared in these samples, and kernel Unix-only BS/PAPER had no established TCP. An intermittent separately verified CoinGecko UID974 transport has fixed source URL https://api.coingecko.com/api/v3/global, not Binance. The SentinelX core unit pins its hub to https://mcp.sentinelx.app. Telegram's exact upstream authorization and future sender scope remain not independently attested.

Crucial interpretation: the previous generic G1B inventory flags every HTTPS/WebSocket socket outside BS/PAPER as an unadmitted owner even when it belongs to a named non-Binance provider or the real Binance WebSocket at 9443. These are NOT automatically Spot REST REQUEST_WEIGHT consumers. Conversely, the current sample does NOT prove absence of all future unauthorized Binance clients. Complete public-IP attestation and live quota ledger therefore remain absent. Do NOT mark entire_public_ip_inventory_verified or all_senders_admission_enforced as true from this socket sample.

Remaining operator admission blocker is enforceable host-wide non-G1B Binance REST prevention while allowing essential SentinelX/Telegram/CoinGecko network transports, and verifying intermittent timer or root jobs. Only then root-sign the genuine complete-IP policy, bootstrap and reconcile real first/next-minute headers through the existing shared gateway, reopen S8 timers, then Micro UID980 and Sonar fresh writer. No fake quota, trading or historical-state mutations.

POSTDEPLOY: BS_PAPER_UNIX_ONLY_PASS / WEB_WS_FRESH_AND_REST_GUARDED_PASS / SIX_SNAPSHOT_CGROUP_CLASSIFICATION_PASS / FULL_IP_ATTESTATION_HOLD / LIVE_GOVERNOR_HOLD / MICRO_SONAR_LIVE_HOLD.
