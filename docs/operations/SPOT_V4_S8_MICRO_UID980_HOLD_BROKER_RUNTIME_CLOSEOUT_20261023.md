# S8 Attention Sonar — UID980 restricted Unix broker, production acceptance

Date 2026-10-23, 11:37–11:48 WIB. Source PR #1519 merge SHA 339b298cf5df510f95453e4b1c7bbb9c07140985.

## Audit -> Repair -> Test -> Deploy -> Verify

| Gate | Result | Evidence |
| --- | --- | --- |
| Audit | PASS | PAPER socket admits UID978, BS admits UID979, Micro previously had no socket. Deployed Web source matches Git and makes **direct REST calls in addition to WebSocket**. Web journald over 20min around 11:39 WIB emitted 102 G1B REST response events (60 KLINES, 42 TICKER_PRICE; all HTTP200 with Binance used-weight headers); the Web source also contains exchangeInfo REST. Therefore three-owner BS/PAPER/MICRO IP attestation is incomplete. |
| Repair | PASS | Dedicated no-network UID977/GID974 Micro UDS server, kernel SO_PEERCRED exact UID980, parent 0710, socket 0660; every allowed framed request receives a negative GLOBAL_IP_GOVERNOR_HOLD payload and **no market request is forwarded**. |
| Test | PASS | Four focused tests cover peer UID validation, path restriction, wrong broker UID and no-network/no-timer systemd scope. |
| Deploy | PASS | Root-owned exact Git archive in /opt/bottrade-spot/releases/339b298cf5df510f95453e4b1c7bbb9c07140985; new static/manual spot-s8-public-market-micro-hold.service installed and started; no enablement, timer, restart policy or PAPER OnSuccess. |
| Verify | PASS for restricted transport | systemd active UID977 spotv4market, GID974 spotv4micro, PrivateNetwork=yes, AF_UNIX only and no caps. /run/bottrade-spot-public-market/micro/market.sock owner UID977:GID974 mode 0660, parent 0710. UID980 connected, verified kernel server UID977 and received exact negative HOLD. UID978 and UID979 denied (EACCES 13). |
| Micro preflight | PASS for truthful HOLD | Running previously installed UID980 Micro owner preflight returned HOLD_GLOBAL_IP_GOVERNOR_NOT_ATTESTED, producer_admitted=false, global_ip_budget_attested=false, new_market_requests=0, state_mutations=0, trading_mutations=0. |
| Micro/Sonar live | HOLD | Micro worker is not installed, PAPER trigger absent, production all-IP governor missing; neither historical Micro nor Sonar producer has changed state. |

## Production invariants and rollback

- Source file SHA256 eeb72e27dad7bf6801ec3cb6e5d40f7b0b80ce97f0a593b77c12579065af70a4 matches Git merge.
- Post-check existing public BS/PAPER broker services, S8 timers remain active. Original protected Micro latest size 380927 / epoch mtime 1791690090, original Sonar latest 273989 / epoch mtime 1792623103. No S8 canonical latest.json was created.
- Web /api/v2/sonar HTTP200 with 100 historical coins and truthful STALE, private /api/v2/research/evidence HTTP401 unauthenticated. No trading, Telegram, READY/PAPER/BE/LIVE or Web service mutation.
- Root-only 0600 rollback manifest at /opt/bottrade-spot/rollback/sonar-micro-market-hold-339b298cf5df510f95453e4b1c7bbb9c07140985/rollback_manifest.json contains SHA parity and stop/remove/daemon-reload. Stop the isolated Micro HOLD unit to remove its socket; BS/PAPER untouched.

## Next independent gate

1. Inventory and control **Web presentation REST** KLINES, TICKER_PRICE and exchangeInfo under the real same-IP budget alongside BS/PAPER and other host/external senders. Web Spot WebSocket on port 9443 is not the entire Web egress. Do not fabricate complete-owner attestation from a three-UID file.
2. Deploy live all-sender atomic admission with verified current exchangeInfo REQUEST_WEIGHT, reconciliation of IP used-weight response headers and 429/418 backoff, no bypass. Only after this PASS, replace the deny-only UID980 broker with a reviewed forwarding peer-authenticated market-only broker.
3. Activate Micro UID980 producer and FAST handoff under natural-cycle QA, then restore the original nine-file 954546364-byte Attention Sonar history with single-writer registration/watermark preservation and genuine fresh timestamps.

Verdict: MICRO_UID980_TRANSPORT_DEPLOY_PASS / REAL_MARKET_GOVERNOR_HOLD / MICRO_PRODUCER_HOLD / SONAR_LIVE_HOLD.
