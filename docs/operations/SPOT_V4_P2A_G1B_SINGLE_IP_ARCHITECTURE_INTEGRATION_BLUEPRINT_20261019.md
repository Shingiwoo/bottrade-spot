# G1B Integrated Architecture

Date: 2026-10-19. Documentation-only architecture consolidation; do not deploy.

## Normative architecture and milestone

Scope: P2-A Comparative Coin Selection, G1B shared-IP Binance Spot request-weight ownership, on the existing public VPS IP. Status: ARCHITECTURE BASELINE CAPTURED; LIVE G1B HOLD. This is a **single integration milestone**, not an added scanner, broker owner, collector, strategy, scheduler, PAPER authority, READY authority or production change.

Source priority: docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md, docs/plans/SPOT_V4_PRIMARY_OBJECTIVE_RESEARCH_ROADMAP_V1_20261002.md, docs/operations/SPOT_V4_P2A_MARKET_RS_SOURCE_BINDING_20261018.md. SOP ANALISIS CRYPTO v2.1 is the primary decision standard; V2.2 is entry timing only. Frozen sector #1 (Market Data & Intelligence) owns acquisition; Unified Discovery > Opportunity > Market Context > Structure/Entry > Final Qualification > ONE Canonical READY remains sole trading decision path. Signal Dev PAPER, BE execution and read-only Web retain independent authorities. No thirteenth logical component or parallel trading path is permitted.

Objective: coordinate **all reachable original Spot public data readers**, including relevant Unified BS and Signal Dev children, at the actual egress IP so existing work is safe without additional public IP or REST polling. This G1B prerequisite does not itself make per-coin flow, executable depth, macro, structure or entry suitable for trading. New P2-A four-coin source request budget: ZERO pending separate G1-G6 gates.

## Original-VPS architecture receipt and actual running boundaries

One read-only cross-owner root-only receipt: /mnt/spot/research/ops_audit_receipts/root/p2a_g1b_single_egress_architecture_20261019T103707Z.json, SHA256 2faf201fae6b233fc70bca72f6bb2407956e815f1b0e46b33397d1330f52d806. Keep original receipt private. Git main read at capture: 9869220daafeefdcd118a90af540dfaf222d0f2c. Original live screener_v33/client.py SHA256 bae1502cd10311e59a9b66bc2a0ea5e34e45c7c2639d2a8bfa994f2654a21163, **different** from Git client and without the G1B default-OFF observer module in active app. Immutable Web release separately 4af87a2647f2472617e3bd16fdf6faa46e34aed3; health FRESH, decision_authority NONE, best_coin_now null and all trading mutation flags false. Git merge is NOT deployment evidence.

Original Unified BS timer, Canonical Signal Dev PAPER timer, FRED daily timer and Web service were active. Original Unified BS and Signal Dev root-run oneshots share original app/venv. An active timer is not proof of continuously running children. No S8 public-market UDS socket or broker service installation found. Existing candidate S8 Git code is marked NOT INSTALLED or ENABLED, with allowlist of /api/v3/exchangeInfo, /api/v3/ticker/24hr, /api/v3/ticker, /api/v3/klines and /api/v3/aggTrades. **There is no real shared-IP weighted admission implementation** in the current S8 broker/egress contract, and its allowlist does not yet cover eventual P2-A executable depth. The separate flock quota and header models are synthetic/offline.

Static inventory across **281** original app/scripts/*.py files, including historical/inactive sources, identifies overlapping categories: **51** files with BinancePublicClient construction, **12** containing Binance Spot REST origin literal, **4** direct requests.get/post/request files, **4** urllib.request.urlopen files and **17** subprocess.run/Popen files. Counts must NEVER be summed as running clients, IP quota, active bypasses or requests. True service-to-child reachable network calls are currently UNKNOWN.

Official Binance Spot contract: https://developers.binance.com/en/docs/products/spot/rest-api#limits . REQUEST_WEIGHT is IP-scoped, NOT API-key-scoped; response X-MBX-USED-WEIGHT intervals, dynamic /exchangeInfo rateLimits and endpoint-specific weight must be obeyed. 429 requires Retry-After/backoff and repeated violations may incur 418 ban. Previous bounded G1 sample measured 6000/min with sparse observed peak 2479, NOT proven spare capacity. Hypothetical 70/80% stop cutoffs in earlier G1B research are NOT implemented exchange mandates.

## Architecture owner / trust / egress matrix

| Existing owner | Current evidence | Gap (NOT proven) | Integration contract |
| --- | --- | --- | --- |
| Market Data & Intelligence #1 | Original direct Binance client; optional S8 market-only code in Git | Per-IP quota and no-fallback bypass coverage | One existing market data boundary must own all public market GET admission and observed cost |
| Original Unified BS + MC/P6/canonical stages | Timer active; shared app; inherited child environments | Actual reachable children and retry/endpoint weight per owner | Preserve original pipeline and causality; route only public market reads through approved existing #1 |
| Original Signal Dev PAPER + external Micro Sonar | Timer active; absolute APP_ROOT; explicit child env; external versioned Micro Sonar | Child source/effective egress/privilege across stage | Keep one PAPER owner; only its real Binance Spot public-data acquisition joins same quota |
| Immutable Web | Separate versioned release, read-only projection, authority NONE | Not Binance budget/READY owner | Never add an independent Web REST market scanner |
| Direct REST / same public IP tenants | requests/urllib/direct URLs present in source; others may exist on shared IP | Real reachable bypass/cost unknown | Account for every actual in-scope Spot caller; reserve unknown IP headroom, never assume zero |
| Existing S8 UDS source | Public-only allowlist and intended non-root peer boundary; no active VPS socket | Not deployed, no weight governor, no depth allowlist | Harden existing S8 market-data capability only; no second independent broker |
| BE/Telegram/private account API | Distinct security/authorization domain | Must not be routed through public GET-only broker | Remain separately authorized and unchanged |

### One permitted logical target

    Binance Spot public-only REST (existing egress IP)
                         ^
                         | one quota/accounted public market transport
                         |
        Existing Market Data & Intelligence #1
       [existing S8-capability candidate, not live]
       [dynamic shared-IP REQUEST_WEIGHT and retry ledger]
                    ^                  ^
                    |                  |
         original Unified BS     Signal Dev market readers
                    |                  |
         Discovery -> Opportunity -> MC -> Qualification
                    |
                ONE READY
                    |
           Signal Dev PAPER / BE handoff
                    |
             Web GET projection / Research

This is ONE internal integration of an existing frozen sector, not a new daemon/scheduler/decision owner by renaming. If the S8 security boundary cannot be reconciled with existing producers, stop and obtain explicit architectural authorization rather than create a second market consumer. Keep Web, Telegram and BE roles unchanged.

## One coherent G1B implementation work package

**Gate A: Both owners together, complete reachable egress topology.**
Starting from actual systemd ExecStart, source SHA, service user and working dir, traverse original Unified BS and Signal Dev reachable subprocess/script/import graph, including external Micro Sonar where actually executed. Classify EVERY reachable network edge: Binance Spot public REST with endpoint+parameters/multi-symbol weight and retry/cadence, Binance public WS, macro/USDT.D non-Binance, account/trade/private API, or inactive historical code. The static 51/12/4/4/17 categories are leads only. Determine natural owner identities, same-IP external tenants, and exact deployed venv/root for both owners. No new REST probes or data collectors needed to make this source inventory. New discretionary quota remains zero until unknown consumers are bounded.

**Gate B: Actual-sender one-IP weighted governor inside the existing Market Data component.**
Use already existing S8 public-market UDS code as candidate transport, without weakening public-GET allowlist, non-root UID, credentialless TLS, peer verification, kernel isolation or no-fallback guarantees. In the real outbound sender, atomically reserve endpoint-specific REQUEST_WEIGHT from dynamic Binance /exchangeInfo intervals, including parameter/batch costs, retries, bursts, minute rollover and concurrent owners. Reconcile fresh X-MBX-USED-WEIGHT interval headers; missing/bad/stale headers, unknown owner, unknown other-IP tenants, 429/418 Retry-After and 403 WAF must block **discretionary** new work. Trusted owner derived from service/UDS peer identity, not a spoofable caller string. Do not assume a final-response-only observer sees retries or that global counter deltas identify a PID. The existing G1B flock sandbox and optional response observer are research, NOT deployable quota enforcement. Preserve original BS natural schedule pending explicit production rollout governance.

**Gate C: Exact original owner/source cutover, not partial patches.**
Stage one internally consistent, immutable-versioned original app release for BOTH original owners and all actual import/child roots, venv, config/input state, UDS security and database/output contracts. Account for Signal Dev absolute APP_ROOT, inherited/explicit child environments and separate Micro Sonar runtime. Prove public market client equivalence, MC/P6/Opportunity IDs, closed-bar source, error/backoff, Telegram/PAPER/BE isolation, whole original-cycle latency and rollback. Never copy just current Git client into old app, silently change services, activate a second scanner or double-fetch Binance. Do not install/downgrade packages into the active shared venv. Any future service cutover is separately authorized, under short finite gate, with exact rollback SHA and no trading mutation.

**Gate D: Finite existing-traffic observation and zero extra API calls.**
After A-C and separately approved cutover, observe a complete natural Unified BS and Signal Dev publication across Binance weight windows; record actual upstream weights, attempted retries, owner reservations, IP headers, failures/burst, source freshness, MC-to-P6 lineage and side-effect controls. A Binance IP header does not measure a single process's weight. Keep the current single egress IP and leave four-coin research acquisition OFF. Unattributed or ungoverned routes, cost overflow, security/UID change, 403/418/429, source identity mismatch or regression => STOP discretionary acquisition, preserve original behavior, follow verified rollback. NO optional new API consumer before full gate acceptance.

**Gate E: Real G1B acceptance before P2-A pilot.**
Require exhaustively reachable Spot public REST routes governed at ONE actual sender, no direct fallback, validated dynamic quota and endpoint weights/retries, trusted owner identity, real bounded per-owner observation with IP-wide reconciliation plus reserve for unobserved consumers, zero unauthorized 429/418, unchanged original BS/PAPER/BE/Web semantics, exact rollback rehearsal and root-only receipts. Then separately evaluate G2–G6; a G1B PASS never automatically permits depth/flow collection, READY, PAPER or LIVE.

## Consolidate past results; do not restart one-file research

Prior authentic G1A bounded header sampling; synthetic G1B flock and policy tests; Git default-OFF observer; original source parity, overlay, root staging; Micro Sonar pinned Git worktree, permissions, source/venv lock and root-private offline snapshot are **evidence inputs** to Gates A–D. None is a live owner, standalone service, market-signal permit or reason to generate another Micro-only audit PR. The offline Micro Sonar 13-pin venv result is helpful compatibility evidence; it does NOT by itself prevent implementation of a shared-IP market quota inside #1. Resume Micro-specific work only if an actual owner reachability or privilege cutover integration test proves a concrete blocker.

**Decision authority:** P2-A Web remains observational, best_coin_now null, no new strategy, READY/PAPER/BE/LIVE, Telegram or execution permission. No new independent public market daemon, socket, collector or scheduler was deployed by this documentation change.

| Cross-cutting acceptance | As of original VPS architecture audit |
| --- | --- |
| Frozen existing one Market Data owner and Canonical READY | PASS_DOCUMENTED |
| Whole active owner and endpoint reachable graph | HOLD_PARTIAL_STATIC; next Gate A |
| Existing S8 market-only transport source | GIT_PRESENT, NOT_INSTALLED |
| Actual global IP REQUEST_WEIGHT reservation | NOT_IMPLEMENTED |
| Original BS + Signal Dev atomic cutover/rollback | NOT_PROVEN |
| G1A original finite IP header sampling | PASS_BOUNDED_ONLY |
| G1B per-owner admission and shared IP coordination | HOLD |
| G2 | PASS_BRIEF_CONNECTIVITY_ONLY, not sustained data source |
| G3–G6 | NOT_STARTED |
| Four-coin live P2-A source pilot | NOT_AUTHORIZED |
| Original Web and READY/PAPER/BE/LIVE | MUST_REMAIN_UNCHANGED |

**Next single work item, max 20 minutes:** Complete Gate A **in one cross-owner batch**: existing original Unified BS and Signal Dev systemd ExecStart, real reachable subprocess/Spot-client and direct-HTTP map, weights/params/retries, external egress consumers and classified no-go routes. Do not create a new audit tool for every child; the Gate A deliverable is ONE matrix and its verified original-runtime receipt. Then implement Gate B using the **existing S8 market-data source** as one scoped code integration, not another separate research process.

**Rollback for this session:** Git-doc-only revert of this document and related runbook/change record. No original app, Web release, timers, Binance API, systemd, network interface, ACL, shared venv or trading artifacts changed.


## Gate A first cross-owner result — original source static literal graph, NOT actual execution

The architecture work also completed an initial two-owner graph in one read-only pass. Root-only VPS evidence: /mnt/spot/research/ops_audit_receipts/root/p2a_g1b_two_owner_static_graph_20261019T1045Z.json, SHA256 **b954ae59eb9ae05cd27ad2fc162d5b86c3a5a529aa1c33653a210e0056a08c81**. Original Unified BS entrypoint yields **33 candidate script nodes, 32 literal child edges**, with **8** source files containing BinancePublicClient construction and **0** direct requests/urllib syntactic sites within that literal-node subset. Original Signal Dev yields **9 nodes, 8 literal edges**, with **2** BinancePublicClient construction sites, **1** direct requests syntactic site and **1** explicit Spot origin literal. These numbers are syntactic reachable candidates, NOT real execution, child concurrency, source-complete import graph, or per-owner quota. Dynamic subprocess arguments, imported package functions, third-party worktrees and peers on the same IP are beyond this limited graph. There is no claim the apparent zero in any syntax category means actual direct HTTP bypass is absent. **Gate A result = PASS_STATIC_GRAPH_ONLY / HOLD_DYNAMIC_NETWORK_EDGES**.

This is real architecture-first consolidation: the next unit of work is a single two-owner **actual runtime route classification**, then one existing S8-source request-weight enforcement integration, rather than another individual Micro Sonar patch or a second gateway. No original service modified.


## 2026-10-19 WIB — G1B Gate A both-owner egress domain and endpoint matrix (OFFLINE; NOT LIVE ATTRIBUTION)

**Purpose:** Complete one bounded, cross-owner architecture task rather than another individual Micro Sonar source review. Original Unified BS and Signal Dev retain their existing frozen roles under Market Data & Intelligence #1. This does NOT activate a broker, request collector, shared IP governor, Web market source, READY, PAPER, Telegram, BE or LIVE change. Main SOP crypto v2.1 and V2.2 entry timing remain separate.

**Original VPS provenance:** Git main baseline e7322949d2e5ed4fd064f2428554cddf239ba444; original live screener_v33/client.py SHA256 bae1502cd10311e59a9b66bc2a0ea5e34e45c7c2639d2a8bfa994f2654a21163. Both service ExecStarts and shared root-run venv were inspected without disclosing environment secrets. New offline Gate A analyzer: scripts/ops/spot_v4_p2a_g1b_two_owner_egress_matrix_v1.py, plus tests/ops/test_spot_v4_p2a_g1b_two_owner_egress_matrix_v1.py. It reads pinned source only, never imports original app, executes child scripts, sends Telegram, calls Binance, or modifies service. It writes root-only JSON receipt /mnt/spot/research/ops_audit_receipts/root/p2a_g1b_two_owner_egress_20261019T121300Z.json, SHA256 **830da0950fe4198b58f8313919009239ebe3e92d8f7f24f22b28547379e7c1d4**.

**Source-level facts, not measured process/request counts:**
- Unified BS original entrypoint literal-subprocess graph has 33 candidate script nodes and 8 files with BinancePublicClient constructor calls. Signal Dev has 9 candidate script nodes and 3 egress candidate files, two with central client constructor and one direct Spot/Futures urllib access.
- Original central BinancePublicClient GET route literals: /api/v3/exchangeInfo, /api/v3/ticker/24hr, /api/v3/ticker, /api/v3/klines and /api/v3/aggTrades. The existing per-instance limiter and urllib3 automatic retries cannot prove cross-process shared-IP request-weight safety.
- In Signal Dev child spot_v4_major_mover_context_v1.py line 213, urllib call to Binance Spot /api/v3/ticker/price?symbol=BTCUSDT. This endpoint is NOT in the existing Git S8 market-only source allowlist. That gap must be included in a future separately reviewed S8 contract and endpoint-weight migration, not silently bypassed or expanded in this task.
- The same child separately uses Binance Futures origin for /fapi/v1/premiumIndex and /futures/data/openInterestHist, global/top long-short, taker ratios. A local helper dynamically chooses Futures route: classify DYNAMIC_HTTP_UNKNOWN rather than claiming exact execution. Futures is a separate authorization/rate-weight contract, not a Spot budget.
- Two requests.post callsites in Signal Dev original entrypoint are Telegram sendMessage/editMessageText, NOT Binance Spot or account/order endpoints; never route them through S8 public market UDS or count them toward Binance Spot request weight.

**Endpoint-cost reference (official Spot docs, NOT measured consumption nor permits):** Spot klines weight 2, aggTrades weight 4, rolling ticker weight 4 per symbol capped 200, ticker/24hr no symbol weight 80 versus single symbol weight 2 (symbols tier depends on batch size), ticker/price symbol weight 2 versus omitted symbol weight 4; future depth requires independently gated limit-dependent weight 5/25/50/250. Spot docs https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market and https://developers.binance.com/en/docs/products/spot/rest-api#limits . Do NOT infer a fixed global limit from historical observations; request weights and intervals may change.

**Remaining owner and integration gates:** Gate A STATIC_SPOT_FUTURES_TELEGRAM_CLASSIFICATION=PASS_BOUNDED; dynamic executable child/import and all external same-egress-IP consumers=HOLD. Current S8 broker not deployed; its endpoint allowlist omits Spot ticker/price and it has no shared-IP quota reservation. G1B live per-owner weighted admission, retry reconciliation, trusted owner identity, original dual-owner immutable cutover and rollback=HOLD. G2=PASS_BRIEF_CONNECTIVITY_ONLY, G3–G6=NOT_STARTED, P2-A four-coin source pilot=NOT_AUTHORIZED, P2-B=NOT_STARTED. The single next integration step is to finish BOTH owners' executable network path inventory then place weighted admission at the actual sender within EXISTING Market Data capability #1. No added IP, market request, scanner, timer, or trading authority.

## 2026-10-19 WIB — Gate B source-only integration at EXISTING S8 public market sender (NOT DEPLOYED)

Continued the single Market Data & Intelligence #1 architecture, using the same VPS IP. New screener_v33/spot_v4/s8_market_only_weight_gate_v1.py computes documented Binance Spot endpoint weights for the current five existing S8 public paths. It supports exchangeInfo (20), klines (2), aggTrades (4), ticker rolling 4 per symbol capped 200, ticker/24hr 2 for up to 20 symbols, 40 for 21–100, and 80 when symbols are omitted. Current S8 allowlist was NOT expanded to ticker/price or depth. Spot, Futures, Telegram, signed/account and trading endpoints remain separate.

The existing S8 broker reserves weight before an upstream GET and the existing egress contract optionally forwards real HTTP status and headers to its in-process governor. The model checks the non-root peer UID, requires a fresh observed X-MBX-USED-WEIGHT-1M counter and a dynamic one-minute REQUEST_WEIGHT limit, refuses unknown cost and unobserved minute rollover, and denies subsequent discretionary requests when HTTP status, header, or request result cannot be reconciled. It is a bounded single-process lock model, NOT whole-IP accounting and NOT a quota for other VPS services or same-IP tenants.

**Activation HOLD:** Production S8 CLI intentionally cannot supply a trusted initial observed IP header, dynamic request-limit attestation or true owner/other-IP-tenant allocation; it therefore fails closed instead of starting. Offline fake sessions are permitted only in existing synthetic tests, while a genuine requests.Session without a governor is blocked. External retry-attempt cost, multi-window rollovers, 429/418 Retry-After scheduling, original Unified BS and Signal Dev unmediated HTTP routes, kernel no-bypass control, full service cutover and rollback are NOT proven. Do not treat this as an installed shared-IP governor, restart original timers or enable a four-coin pilot.

**Validation:** 18 new source-level guard tests cover symbol tiers, forbidden endpoints, atomic concurrent reservation, stale/invalid/regressing header, 429 stop, and explicit no-governor denial. Existing S8 contract/broker/concurrency plus new guard total 110 PASS as root. Existing S8 UDS client 21 PASS under non-root sentinelx because root is purposely disallowed. Aggregate 131/131 PASS; no upstream Binance requests. Official references: https://developers.binance.com/en/docs/products/spot/rest-api#limits and https://developers.binance.com/en/docs/catalog/core-trading-spot-trading/api/rest-api/market .

**Remaining architecture gates:** Gate A dynamic reachable original owner network graph HOLD, Gate B bounded in-process source hook PASS_OFFLINE and trustworthy IP-wide owner/tenant limiter HOLD, Gate C original service cutover/rollback HOLD, Gate D finite real cycle NOT_STARTED, Gate E G1B ACCEPTANCE HOLD. G2 brief WS only, G3–G6 NOT_STARTED, P2A four-coin pilot NOT_AUTHORIZED and P2B NOT_STARTED. No public IP purchase or source data/trading mutation.

## 2026-10-19 WIB — Gate B coordinated multi-process original-owner budget, OFFLINE/SYNTHETIC ONLY

This milestone **extends the existing S8 public-market source**, not a new collector, daemon or owner. New `screener_v33/spot_v4/s8_market_only_shared_ip_ledger_v1.py` implements a bounded single-host, multi-process atomic reservation prototype under POSIX flock and owner-private storage. Two separate non-root peer UID values must uniquely identify ORIGINAL_UNIFIED_BS and SIGNAL_DEV_PAPER. Cumulative reservations are persisted per owner and across both owners in one synthetic Binance minute window; out-of-order/stale/malformed IP counter, 429/other error, corrupt state, symlink, unknown owner and minute rollover all deny further discretionary reservations. It never decrements cost after a failed attempt.

**Critical root-service boundary:** Both original Unified BS and Signal Dev currently operate as root (UID 0); therefore kernel peer UID does NOT distinguish them. This prototype refuses root peer identities and duplicate/ambiguous original-owner mapping. Until the actual service execution and no-direct-HTTP-bypass control are safely isolated with rollback, **true per-owner allocation is NOT established**, even if synthetic concurrency tests succeed. Other users/processes sharing the egress IP are NOT measured by this local ledger.

**Offline boundary:** Model scope is hard-coded `SYNTHETIC_SINGLE_IP_ONLY`, not a live permit. Source S8 sender rejects use of this synthetic ledger with an actual `requests.Session`. Existing S8 broker CLI has no trusted real limit/header bootstrap and remains disabled; original client, scripts, timers, Web and trade flags remain unchanged. All test source is local and no Binance API request was issued.

**Evidence:** `tests/test_spot_v4_s8_shared_ip_ledger_v1.py` has 9 tests: two-owner UID separation, eight-process/120-attempt reservation under owner caps (40 synthetic accept, 80 deny), strict source/ledger permissions, invalid bootstrap, poison persistence, header advance, rollover and no real sender HTTP. Combined regression: 203/203 root-safe S8/G1B/P2-A tests PASS; 21/21 S8 UDS tests as non-root PASS; 224/224 total. Original G1B synthetic reservation experiment is historical background; this new source module is a composable S8-specific prototype, still not a quota agent or production deployment.

**Gate disposition:** G1B_MULTIPROCESS_SYNTHETIC_RESERVATION=PASS_BOUNDED; G1B_ACTUAL_TWO_OWNER_PEER_IDENTITIES=HOLD_ROOT_UID_COLLISION; G1B_IP_WIDE_EXTERNAL_TENANT_COVERAGE=HOLD; G1B_REAL_DYNAMIC_HEADER_AND_LIMIT_BOOTSTRAP=HOLD; G1B_CLIENT_DIRECT_EGRESS_CLOSURE=HOLD; G1B_RETRY_ATTEMPT_ATTRIBUTION=HOLD; G1B_CUTOVER_AND_ROLLBACK=HOLD; G1B_OVERALL=HOLD, G2 brief WS only, G3–G6 not started; P2A four-coin source pilot NOT AUTHORIZED and P2-B not started. Next step must resolve both original service identities and direct-egress bypass constraints as one architecture integration, not create further isolated Micro Sonar patches. Current single VPS IP retained.

**Additional current S8 socket constraint:** `PublicMarketServer` presently checks exactly ONE configured `allowed_peer_uid`; it has not been redesigned/approved to authenticate multiple distinct original owner UIDs. Consequently the two-owner synthetic map is **not** wired into an authorized live S8 broker peer policy. Changing original root service identities or broadening socket peer permissions would affect production security boundaries and is NOT included in this session. Gate B real multi-owner socket admission is HOLD in addition to the dynamic Binance header/quota bootstrap.

## 2026-10-20 WIB — G1B kernel peer owner mapping under existing S8 Market Data sector (OFFLINE, NOT DEPLOYED)

Architecture unchanged: one Market Data & Intelligence #1 and one Canonical READY, no added broker/collector, no new public IP or source/trading traffic. In existing scripts/ops/spot_v4_s8_public_market_unix_broker_v1.py, validated_two_owner_peer_map now enforces exactly two unique positive nonroot UIDs, each bound to ORIGINAL_UNIFIED_BS or SIGNAL_DEV_PAPER. A defensive immutable map is installed only when PublicMarketServer is explicitly created with allowed_peer_uid=None, trusted_owner_uids=..., and an OFFLINE fake session. Owner resolution comes exclusively from kernel SO_PEERCRED (not caller JSON). Unknown UID, UID0, boolean/string UID, duplicate owner, missing owner, conflicting single/multi policy and untrusted payload owner field fail closed. Original single-peer S8 contract is retained. No genuine requests.Session is permitted in the new multi-owner source path, and the normal S8 CLI run has no multi-owner bootstrap and remains default-OFF.

Original connected VPS root-only proof: /mnt/spot/research/ops_audit_receipts/root/p2a_g1b_s8_multi_uid_feasibility_20261019T220618Z.json, SHA256 f4f998d9804341120b28df890f905aea55cb363be534f157310affbcef6a89a2. Both real systemd services spot-v4-unified-bs-v1 and spot-v4-canonical-signal-dev-paper-v1 specify User=root (UID0), so peer UID by itself cannot attribute their requests. Production S8 Unix socket is absent. The Signal Dev recovery override is active; future UID migration must preserve original effective ExecStart, app-root, subprocess environment, Telegram recovery semantics, write paths and exact rollback before any cutover. No chmod/chown, UID changes or environment secrets read/written here.

Tests: original S8/G1B focused root-run suites 194 PASS / 1 expected kernel-nonroot skip; nonroot suites 37 PASS, including an actual local Unix SO_PEERCRED handshake and denial when JSON claims another owner. No Binance requests. Binance official Spot REST request weight and 429/418 Retry-After remain IP-scoped, not per user UID.

Gate decisions: kernel-based S8 two-owner policy PASS_SOURCE_ONLY; original distinct nonroot owner UID isolation HOLD; source and child write-access/permissions HOLD; root direct-HTTP bypass closure HOLD; other same-IP tenant quota HOLD; real exchangeInfo limit and response header bootstrap HOLD; retry attempt accounting HOLD; service cutover and rollback HOLD. Therefore full G1B HOLD, four-coin pilot NOT AUTHORIZED, G2 brief WS connectivity only, G3-G6 not started and P2-B not started. Next integrated task is a single reversible source/UID/UDS cutover feasibility plan for BOTH existing original services, not a new daemon or independent Micro Sonar audit.
