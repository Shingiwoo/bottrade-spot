# G1B S8 PAPER actual sender response attribution — 2026-10-23

## Source authority
This incremental Gate A milestone follows verified actual Web sender PR #1483 and BS broker sender PR #1485. The original PAPER production broker still lacked final HTTP response X-MBX-USED-WEIGHT and Retry-After attribution. Its frozen source is NOT equivalent to Git main: main has a source-only synthetic two-owner rate governor which is NOT authorized as real production Binance request admission. Replacing the frozen PAPER broker with main's experimental broker is explicitly forbidden.

Original immutable PAPER broker:
- scripts/ops/spot_v4_s8_public_market_unix_broker_v1.py SHA256 74f741e7a19f2c6c9029e78431593be9c97f4234550d968ac3f4ded5cfbd8230
- screener_v33/spot_v4/s8_market_only_egress_contract_v1.py SHA256 e22f57a1d757f62b68f6b70c9c958e17ca16f1e68432971fa132693ef2a43724
- service spot-s8-public-market-paper.service is nonroot UID977 group spotv4paper, UDS /run/bottrade-spot-public-market/paper/market.sock and trusted SO_PEERCRED UID978.

Official Binance Spot limits https://developers.binance.com/en/docs/products/spot/rest-api : REQUEST_WEIGHT is IP-wide; X-MBX-USED-WEIGHT headers are not exclusive to any single owner. HTTP429 and escalating 418 require Retry-After handling; this source patch observes them but does not grant permission or implement cooldown.

## Repair
New scripts/ops/spot_v4_s8_paper_public_sender_receipts_v1.py is a strict frozen-source-only runtime launcher. At startup it checks the exact immutable frozen broker AND egress contract SHA256, rejecting different code including synthetic Git-main broker. It wraps only frozen broker's credentialless_session() created requests.Session.get method. The existing original HTTP GET is invoked exactly once, with identical args, returning identical requests.Response. After a completed HTTP response, it logs a small sanitized structured record in existing service journal:
- fixed owner S8_PAPER_MARKET_BROKER, fixed endpoint class enum, bounded UTC timestamp, integer HTTP status, validated numeric X-MBX-USED-WEIGHT interval counters and Retry-After seconds for 403/418/429.
- NEVER URL/symbol/query, hostname/IP, account/API key, secret headers, response body or exception text. Metadata errors fail open to existing market data. Environment SPOT_V4_G1B_PAPER_SENDER_TELEMETRY=0 disables output without disabling requests.
- No new REST calls, extra retry, endpoints, timeout changes, cache or trading authority. No change to frozen UDS socket, UID978 credential check, original 0660, original trusted GET allowlist, original private request deny or body parsing. PAPER remains network isolated and uses existing public market broker only.

## Gated acceptance
Audit -> Repair -> Test: fake-response success, 429/418, header-only logging, exactly-once request identity, original market-only private POST denial, origin allowlist, disabled telemetry, frozen-SHA guard, original broker structural regressions and documentation policy tests. Source test 31 PASS in isolated git clone; production frozen-source tests must also pass in staged immutable release.

Immutable PAPER staging must copy EXACT original running 3b433d6758c152d1a01166e0ae2fd08971e51303 app and pinned venv, overlay only new launcher. Never copy Git-main broker or synthetic governor. Stage owner UID977 import and frozen SHA PASS before any cutover.

Safe deployment: only while PAPER original oneshot service inactive MainPID 0; pause only PAPER timer, allow running PAPER cycle to finish naturally with a bounded hold, install later-sorting reversible drop-in for PAPER market broker WorkingDirectory, PYTHONPATH and ExecStart original pinned venv + new launcher, restart only PAPER market broker; preserve active BS broker/timer, Web, UID978 UDS ACL and READY/PAPER/BE/LIVE no mutation. Check new PID/cwd and exact socket readiness with bounded wait; rollback to old drop-in/restart broker and restore PAPER timer on any failed gate. Do NOT initiate Binance REST request just to prove logging; require naturally occurring responses.

Gate A complete all same-IP owner/conditional services and retries remains HOLD; Gate B global real atomic quota reservation/reconciliation and 429/418 cooldown remains NOT_AUTHORIZED. USDT.D external CoinGecko transport is separate, not Binance REST weight. No new market-data authority.

Production deployment status at initial source commit: PENDING real immutable cutover and naturally observed PAPER receipts.
