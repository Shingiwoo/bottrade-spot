# G1B Gate A — Third-Owner Web Public-REST Attribution and Passive Egress Audit
_Date: 2026-10-22. Source authority: the immutable production release, not a historical Git checkout._

**Scope:** targeted continuation of Gate A after PR #1478. No Binance REST probes, changed production code, receiver changes, new scanner, order, network policy, broker deployment, or service restart.

## Sources and actual running services

- Previous Gate A owner/source map is preserved from `docs/operations/SPOT_V4_P2A_G1B_SINGLE_IP_ARCHITECTURE_INTEGRATION_BLUEPRINT_20261019.md` and `docs/operations/SPOT_V4_S8_G1B_GATE_A_ORIGINAL_OWNER_RUNTIME_DELTA_20261022.md`; that source census was **not** a proof of every IP tenant.
- Git baseline: `bd76da4f92bdee5f330fec3b72a37a036ca418d8`; VPS host `vmi3305168`; bounded root read-only SentinelX inspection on 2026-10-22 ~10:52–10:58 UTC.
- Actual BS: `spot-v4-unified-bs-v1.service`, UID979 `spotv4bs`, release `aab7fe83e008083585316715104105d7198b1f0f`, `PrivateNetwork=yes`, `RestrictAddressFamilies=AF_UNIX`, `IPAddressDeny` IPv4/IPv6. UDS reader `/run/bottrade-spot-public-market/bs/market.sock`.
- Actual PAPER: `spot-v4-canonical-signal-dev-paper-v1.service`, UID978 `spotv4paper`, release `4f2a97f940bb42dc24d4f83a6035e23aaad0db2a`, same sandbox shape, PAPER UDS socket. No blanket claim about its nonrunning minute-to-minute process.
- Actual two public brokers: UID977 `spotv4market`; BS service `spot-s8-public-market-bs.service` release `55d861b63c3543bae7fbc6488d8b8c77a886e318`; PAPER broker `spot-s8-public-market-paper.service` release `3b433d6758c152d1a01166e0ae2fd08971e51303`. Both have INET and distinct UDS consumers.
- **New potential same-IPv4-IP market-data tenant:** `fresh-rotation-web.service`, PID1228437 at inspection, UID0, real working release `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/sonar-public-private-separation-903a11d2-20261022`. Unlike BS/PAPER, `PrivateNetwork=no`, `IPAddressDeny` blank and network address-family restrictions absent. It is a read-only presentation owner, NOT a new READY/PAPER owner, but Web public Spot REST calls can still consume egress-IP weight.
- `spot-v4-account-performance-v2.service` and separately scheduled macro/service jobs have INET-eligible effective units and must be considered as **other conditional tenants**, not assumed concurrently active or part of the two BS/PAPER market-only brokers. Bottrade-execute intake/router shown inactive with private AF_UNIX sandbox; private BE/order authority must not be routed into public broker.

## Third-owner Web exact public endpoint reachability (current immutable code)

| Current Web module | Trigger from existing Web | Outbound public Binance transport | Rate/cadence evidence | Classification |
| --- | --- | --- | --- | --- |
| `spot_v4_web/chart_data.py` | `app.py` `GET /api/v2/candidate-chart/{symbol}` and Quick Radar | direct `urllib.request.urlopen` to `https://api.binance.com/api/v3/klines` | `SpotKlineCache` 5-second per-key TTL, bounded candles; request on cache miss | **REACHABLE_DIRECT_REST; not UDS governed** |
| `spot_v4_web/alert_data.py` | `app.py` candidate-alert snapshot, focused-position price reads/provider | direct `urllib.request.urlopen` to `https://api.binance.com/api/v3/ticker/price` | `SpotAlertPriceCache` 2-second per-symbol TTL; request on cache miss | **REACHABLE_DIRECT_REST; not UDS governed** |
| `spot_v4_web/quick_radar_v2_shadow.py` | `GET /api/v2/quick-radar` | direct ETHBTC `/api/v3/klines` plus SpotKlineCache for other symbols and BTC | bounded function; per-minute radar cache; on-demand | **REACHABLE_DIRECT_REST; not UDS governed** |
| `spot_v4_web/market_stream.py` | `GET /api/v2/market-movers/live` and candidate workspace/alert/chart via `MARKET_MOVER_STREAM.ensure_started` | direct `https://data-api.binance.vision/api/v3/exchangeInfo`; separate Binance market WebSocket stream | `EXCHANGE_INFO_TTL_SECONDS=1800`; background refresh/retry on stream thread | **REACHABLE_DIRECT_REST and OBSERVED_STREAM_THREAD; WS is not equivalent to REST weight** |
| `spot_v4_web/macro_daily.py` | imported/read-side daily snapshot helper | `https://api.binance.com/api/v3/klines` | dated snapshot at 07:00 WIB; precise runtime invocation/cadence not proven | **SOURCE_EDGE_CONDITIONAL** |

Web source paths above were inspected in the *current effective release*. The HTTP routes are reachable from normal existing Web requests, but no extra HTTP requests were generated during this audit and therefore **counts, status codes, per-request headers, and exact URL-level attempts remain unknown**. Direct source existence and a live TLS socket do not prove the same call happened at the sampling instant. Web source has no single per-IP admission with BS/PAPER in the verified release. None of the Web UI visibility authorizes Web to make trading decisions.

## Passive same-egress network evidence, no network probes

1. `/proc/PID/cgroup` maps Web PID1228437 to `fresh-rotation-web.service`, BS broker PID999049 to `spot-s8-public-market-bs.service`, and PAPER broker PID1013329 to its distinct service. Host/Both broker network namespace `net:[4026531833]`; active BS owner process had private namespace `net:[4026532281]`.
2. A corrected **18-sample, ~7-second passive socket census** (`ss -Htupn`, no API requests) attributed:
   - `spot-s8-public-market-bs.service`, UID977: 173 observed socket-sample appearances, **72 different TCP source ports** to remote port443. **These are not 72 REST requests, 72 successful responses, or 72 Binance weights.**
   - `fresh-rotation-web.service`, UID0: 18 socket appearances, 1 TCP source port to remote port9443. The Web process also had a kernel thread named `spot-v4-binance` (truncated). This is consistent with its market-stream code; no claim that a Web REST call was sampled.
   - The same passive sample saw SentinelX and Telegram HTTPS sockets, which are other destinations/classes and not automatically counted as Spot REST.
3. A separate bounded **14-second passive TCP SYN-only observation** found zero outgoing SYN packets matching that narrow capture filter. It did not save payload or PCAP. **Absence in that interval is not evidence of no outbound REST traffic**; it cannot substitute for actual sender/header instrumentation.
4. Host IPv4 default route shows the same source IPv4 egress for host network-namespace programs. No assumption that external NAT/IP neighbors or inactive hourly/daily services are absent. No reverse DNS evidence claimed as exact HTTPS routing.
5. Effective Web service has `PrivateNetwork=no`, no explicit IP deny. Its Binance public HTTP client does **not** use the protected BS/PAPER S8 UDS brokers. This is an **additional real application request route** omitted from a two-owner-only G1B assumption.

## Binance current normative boundary

Official documentation verified 2026-10-22: https://developers.binance.com/en/docs/products/spot/rest-api#limits ; IP-scoped `REQUEST_WEIGHT` headers `X-MBX-USED-WEIGHT-*`, endpoint/parameter-specific cost, `429`, `418`, `Retry-After`; every connected application sharing a public IP may affect observed weight. Also https://developers.binance.com/en/docs/products/spot/rest-api (market-only base `data-api.binance.vision`). Whether specific Binance origins share a specific upstream counter must be validated from authoritative header evidence, **not inferred from DNS or socket peer IP**. Do not confuse WS stream connection state with Spot REST weight or grant `/api/v3/depth` from this analysis.

## Gate A outcome and independent follow-up fix

| Audit / acceptance | Verdict |
| --- | --- |
| Reused original two owner source-map and actual immutable UID/UDS mapping | **PASS (scoped)** |
| Additional Web source/route/owner/cgroup classification | **PASS (scoped)** |
| Spot public REST actual sender complete across Web, BS, PAPER, conditional services/children, and same-IP retry attempts | **HOLD_INCOMPLETE** |
| Per-request `X-MBX-USED-WEIGHT-*`, owner attribution, Web on-demand rate/cadence, other-IP tenants and unknown quota reservation | **NOT_PROVEN** |
| Real shared-IP governor and broker rollout | **GATE_B_NOT_AUTHORIZED** |

**Gate A disposition:** `PASS_THREE_OWNER_SOURCE_CLASSIFICATION_HOLD_COMPLETE_SAME_IP_BINANCE_SPOT_EGRESS`. No synthetic proof or short `ss` sample can be promoted to `GATE_A_FULL_PASS`.

**Next independently deployable milestone (requires its own Audit→Repair→Test→Deploy→Verify):** reconcile **existing** Web presentation market-data fetches with frozen Market Data & Intelligence #1. Design a fail-closed, centrally attributed public-only Web transport (or source-backed snapshot consumer), with no extra scanner, no BE/READY authority, and preserve Web UI availability and rollback; inspect existing Web origin consumers before choosing a cutover. Separately attribute all effective IP tenants and retries, and reconcile fresh Binance response headers in the **real actual sender** before Gate B. This is not authorization to route Web through a private BS/PAPER socket or to grant root to market broker. If current Web calls cannot be safely cut over, preserve them as explicitly ungoverned quota tenants and HOLD discretionary P2-A research.

### Side effects / operation

`EXECUTABLE_SOURCE_CHANGE=NO`, `SERVICE_RESTART=NO`, `SYSTEMD_CHANGE=NO`, `NO_NEW_BINANCE_PROBES=TRUE`, `READY_MUTATION=NO`, `PAPER_MUTATION=NO`, `BE_MUTATION=NO`, `LIVE_ORDER_CHANGE=NO`, `EXCHANGE_ORDER_ACTION=NONE`. Documentation-only recording is not an application deployment. Keep 20–30-minute bounded sessions. SOP Analisis v2.1 remains the primary decision standard and v2.2 timing is still shadow, unrelated to this quota audit.
