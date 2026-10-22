# S8 G1B Gate A — Original-Owner Runtime / Source-Mapping Delta (2026-10-22)

**Type:** read-only delta audit of existing Gate A evidence. **No new service or market requests.**
**Authority:** existing frozen Market Data & Intelligence #1, Unified BS owner, and Signal Dev PAPER consumer.
**Baseline:** Git main `46805d68209ab760fcbe6ea3975ddc07eb1d9b13`, read on 2026-10-22. VPS `vmi3305168`, SentinelX privileged **read-only inspection**, ~10:35–10:46 UTC.
**Previous evidence reused:** `/mnt/spot/research/ops_audit_receipts/root/p2a_g1b_two_owner_static_graph_20261019T1045Z.json`, `p2a_g1b_two_owner_egress_20261019T121300Z.json`, `p2a_g1b_single_egress_architecture_20261019T103707Z.json`. The 2026-10-19 source audit had `GATE_A_PASS_SOURCE_EVIDENCE_HOLD_DYNAMIC_OWNER_COVERAGE`. This report **does not redo that evidence or reinterpret it as full live Gate A PASS**.

## A. Actual runtime owner & transport identity (22 October)

| Existing owner/service | Real immutable release / UID | Verified network boundary | In-scope market transport |
|---|---|---|---|
| Unified BS `spot-v4-unified-bs-v1.service` | `aab7fe83e008083585316715104105d7198b1f0f`, `spotv4bs` UID979 | `PrivateNetwork=yes`, `IPAddressDeny=0.0.0.0/0 ::/0`, `RestrictAddressFamilies=AF_UNIX`, `NoNewPrivileges=yes` | `/run/bottrade-spot-public-market/bs/market.sock` via `BinancePublicClient._get_json` when S8 opt-in |
| PAPER `spot-v4-canonical-signal-dev-paper-v1.service` | `4f2a97f940bb42dc24d4f83a6035e23aaad0db2a`, `spotv4paper` UID978 | Same effective AF_UNIX and IP sandbox restrictions | `/run/bottrade-spot-public-market/paper/market.sock` via S8 client |
| BS public-data broker | `55d861b63c3543bae7fbc6488d8b8c77a886e318`, `spotv4market` UID977 | Dedicated `spotv4market:spotv4bs` socket mode 0660; broker has outbound INET | Actual executable `spot_v4_s8_public_market_bs_singleflight_v1`; coalesces identical exchangeInfo for 45s, **not shared-IP weight accounting** |
| PAPER public-data broker | `3b433d6758c152d1a01166e0ae2fd08971e51303`, `spotv4market` UID977 | Dedicated `spotv4market:spotv4paper` socket mode 0660; broker has outbound INET | Actual executable `spot_v4_s8_public_market_unix_broker_v1`, different release from BS |
| BS and PAPER state | `/var/lib/bottrade-spot-s8/bs` / `paper` | Distinct private owner roots mode 0700 | No cross-owner mutable output assumed |

Both brokers and both recurring BS/PAPER timers were active at audit. PAPER is an on-demand oneshot: inactive between cycles does not imply failure. Both original services set `SPOT_V4_S8_TRUSTED_CODE_ROOT` and `SPOT_V4_S8_PUBLIC_MARKET_SOCKET`, with distinct paths. Production `screener_v33/client.py` in both exact releases sends Spot public GET via `s8_public_market_uds_client_v1.get_public_market_json` when opt-in is present, with no legacy HTTP fallback inside this client branch. These **do not prove** other libraries/processes are covered.

## B. Reused source map — update to current executable trees

Read-only AST/string-literal walk began at the two **actual ExecStart** entry scripts and followed literal child script paths and importable project-local Python modules. This is a bounded candidate graph, **not** an exhaustive dynamic execution trace.

| Owner | Literal candidate scripts / edges | Transitive project-local Python modules / edges | Transitive modules containing BinancePublicClient | Potential direct-HTTP library modules | Parsing |
|---|---:|---:|---:|---:|---|
| Unified BS | 35 / 34 | 105 / 128 | 11 | 6 | 0 parse errors |
| PAPER | 11 / 10 | 47 / 50 | 4 | 2 | 0 parse errors |

Source references can be dead branches or import-only modules; counts are **not running services, distinct requests, or actual IP weight**. BS macro module uses `__import__('os')` for filesystem operations; it does not by itself prove a dynamic market endpoint. Unresolved runtime-created script arguments, shell descendants, plugin imports, network retry attempts and other same-IP tenants remain an explicit audit limit.

**Known Spot public endpoint routes via existing shared client / egress allowlist:** `GET /api/v3/exchangeInfo`, `/api/v3/ticker/24hr`, `/api/v3/ticker`, `/api/v3/klines`, `/api/v3/aggTrades`. Broker source allows **public GET only**. Endpoint weight is not granted by this source map.

**Additional detected potential Binance REST edges, NOT automatically executable/approved:**
- PAPER `scripts/spot_v4_major_mover_context_v1.py` has direct `urllib.request.urlopen` and constructs Spot `GET /api/v3/ticker/price` plus separate futures/positioning endpoints. This route is **not on the S8 public-GET allowlist** and is not evidence of working broker dispatch. The current PAPER journal during natural minute cycles reported `MICRO_SONAR_MINUTE_SIDECAR.status=SKIP_S8_MICRO_PARENT_NOT_ROOT` and `MAJOR_MOVER_CONTEXT_SIDECAR.status=SKIP_MICRO_NOT_PASS`: this specific downstream helper is currently **skipped, not a verified active Spot request**. Fixing that skip is a separate owner integration task, not authorization to open direct networking.
- The BS transitive `scripts/spot_v4_sop_analysis_data_packet_v2.py` contains raw `urlopen` source for Spot klines and `/api/v3/depth`; the `macro_m9b_btc_visible_spot_depth_v1.py` module only **interprets already supplied depth data**. This direct acquisition is a **latent research path**, not proof it ran in the sampled S8 cycles. The depth endpoint is not approved for G1B/P2-A acquisition. If called within the sandboxed BS process without an authorized UDS route it should fail closed, not silently receive network access.
- CoinPaprika/CoinGecko USDT.D, macro/FRED/public releases, and Telegram notifications are non-Binance-Spot domains; Futures `fapi` paths and BE signed/private endpoints remain separate policy domains. Never charge unrelated APIs as verified Spot REST weight.

## C. Bounded actual network census

Six sequential one-second passive `ss` snapshots, **zero new Binance requests**, saw external established TCP connections belonging to seven PIDs in categories: S8 BS broker (UID977); `cloudflared`; `sshd-session` (two PIDs); SentinelX; Web process; and existing Telegram notifier. The PAPER broker had no observed external established connection during those six seconds; its active listener was independently confirmed.

**Limits:** socket snapshots omit transient connections and do not identify the HTTPS URL/hostname behind a remote IP. Thus this observation does not establish that the remaining PIDs do/don't call Binance Spot, nor does it bound unknown processes and workloads on the public egress IP. Absence from a 6-second sample is not proof of zero weight. Public IP is intentionally omitted from this document. No additional traffic was generated.

## D. Gate A acceptance / next safe gate

| Criterion | Finding | Admission |
|---|---|---|
| Existing 19-Oct BS/PAPER source script-map evidence | Source-only gate already passed | **KEEP PASS** |
| New immutable actual owner UID, AF_UNIX, UDS socket/source mapping | Verified on 22-Oct production | **PASS (scoped)** |
| Current PAPER Micro/major-mover dynamic stage | Real natural journal shows skip; not silently counted as an upstream Spot call | **CLASSIFIED SKIP** |
| Transitive imported/literal candidate modules | Bounded map above; conditional/dynamic execution not exhaustive | **PARTIAL** |
| Cross-PID/cross-service IP-weight tenancy and all actual retry senders | Other tenants and request attempts not exhaustively attributable | **HOLD** |
| One IP-wide REQUEST_WEIGHT governor across both live broker senders | Neither deployed BS singleflight nor PAPER broker proves this | **NOT YET DEPLOYED** |

**Gate A disposition:** `PASS_PRIOR_SOURCE_MAP_PLUS_CURRENT_UID_BOUNDARIES / HOLD_FULL_DYNAMIC_AND_SAME_IP_TENANT_COVERAGE`. This is **not** `G1B_GATE_A_FULL_PASS` and does not authorize G1B Gate B production cutover. Completing the remaining coverage should use existing service process/cgroup logs and an approved **passive, bounded** attribution mechanism on the actual egress, including retry senders and possible other Spot tenants; no new scanner/API probes and no extra public IP. If exact all-tenant request attribution is unavailable, retain a conservative unknown-tenant reserve and DO NOT claim full per-IP ownership.

Official references: https://developers.binance.com/en/docs/products/spot/rest-api#limits (request weight and `X-MBX-USED-WEIGHT-*`, per-IP 429/418/`Retry-After`) and https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market (endpoint-specific weight). Historical source blueprint: `docs/operations/SPOT_V4_P2A_G1B_SINGLE_IP_ARCHITECTURE_INTEGRATION_BLUEPRINT_20261019.md`.

## Process / side effects

**AUDIT** source+runtime delta PASS. **REPAIR/TEST/DEPLOY of any G1B executable:** NOT STARTED; do not fabricate their acceptance. Documentation-only Git review, merge and verification is allowed independently; it requires **no application deployment**. No source modules/market clients, systemd, timers, permissions, state, READY, PAPER, BE, LIVE, Telegram, or exchange-order behavior changed; no extra Binance request. Preserve the existing immutable releases/rollback and no-independent-owner rule. Trading SOP v2.1 remains primary; v2.2 is research entry timing, outside this gate.
