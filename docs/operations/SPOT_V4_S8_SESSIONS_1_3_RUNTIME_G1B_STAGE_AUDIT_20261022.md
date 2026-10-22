# S8 — Sessions 1–3 bounded audit and milestone admission (2026-10-22)

**Scope:** existing BOTTRADE-SPOT Market Data & Intelligence and Native WATCH/Stage read models only.  
**Governance:** `G0_CANONICAL_GOVERNANCE_V1`; `FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009`.  
**Git baseline at audit:** `cf96ee07553ccfea5365a16100396e9a82909425`.  
**VPS:** `vmi3305168` (SentinelX read-only root inspection, 2026-10-22 10:05–10:07 UTC).  
**Change classification:** **AUDIT RECEIPT ONLY**; no executable source, state, service, timer or traffic mutation.

## S1 — Bounded actual-runtime audit

**Result: PASS_BOUNDED_RUNTIME_INVENTORY / G1B_GATE_A_NOT_COMPLETE.**

Observed effective services:
- `spot-s8-public-market-bs.service`: active/running; `spotv4market:spotv4bs`; immutable `55d861b63c3543bae7fbc6488d8b8c77a886e318`; Python module `spot_v4_s8_public_market_bs_singleflight_v1`.
- `spot-s8-public-market-paper.service`: active/running; `spotv4market:spotv4paper`; immutable `3b433d6758c152d1a01166e0ae2fd08971e51303`; Python module `spot_v4_s8_public_market_unix_broker_v1`.
- `spot-v4-unified-bs-v1.service`: UID979 `spotv4bs`; immutable `aab7fe83e008083585316715104105d7198b1f0f`; `PrivateNetwork=yes`, `IPAddressDeny=0.0.0.0/0 ::/0`, `RestrictAddressFamilies=AF_UNIX`, `NoNewPrivileges=yes`, `WATCH_ONLY` set.
- `spot-v4-canonical-signal-dev-paper-v1.service`: UID978 `spotv4paper`; immutable `4f2a97f940bb42dc24d4f83a6035e23aaad0db2a`; corresponding IP/AF_UNIX kernel restrictions; timer active. This is a oneshot, and idle/inactive between runs is not an error.
- Both dedicated sockets listening: `/run/bottrade-spot-public-market/bs/market.sock` and `/run/bottrade-spot-public-market/paper/market.sock`; mode `0660`, owned by `spotv4market` with distinct reader groups.
- Both owner state roots under `/var/lib/bottrade-spot-s8/` are UID-private, mode `0700`.
- Original `/home/bottrade-spot-sync` is a historical checkout (`19428752c9bc23ba4de57a9330b7a57b1c46fa4e`), **not** current Git main or production runtime. Do not stage from it.

This establishes **running isolated UDS transports**, not shared-IP REQUEST_WEIGHT coverage. The BS singleflight implementation coalesces identical `exchangeInfo` reads with a bounded TTL and is **not** an IP-wide quota governor. The PAPER broker is a different immutable release. The current Git `s8_market_only_weight_gate_v1.py` and `s8_market_only_shared_ip_ledger_v1.py` explicitly remain inert/synthetic; current Git `spot_v4_s8_public_market_unix_broker_v1.py` explicitly blocks activation without an approved real governor. Static source presence must not be mistaken for deployed coverage.

Binance documentation (read 2026-10-22): https://developers.binance.com/en/docs/products/spot/rest-api#limits defines per-IP `REQUEST_WEIGHT`, header `X-MBX-USED-WEIGHT-*`, endpoint-specific weights, `429`/`418`, and `Retry-After`. A hypothetical 70–80% headroom is not an exchange-approved limit.

## S2 — G1B actual-sender integration decision

**Result: HOLD_NOT_ADMITTED_TO_REPAIR_OR_DEPLOY.**

The documented 2026-10-19 blueprint `SPOT_V4_P2A_G1B_SINGLE_IP_ARCHITECTURE_INTEGRATION_BLUEPRINT_20261019.md` remains binding. The following acceptance prerequisites were **not** established by this audit:
1. Exhaustive service-to-child reachable Binance Spot public REST edges from both original BS and PAPER owners, including external Micro Sonar, actual retry senders, direct HTTP fallbacks, and other same-IP tenants.
2. One real, durable, concurrent, per-IP weighted reserve/observe ledger at the **actual** sender across BOTH brokers, including dynamic minute limit, endpoint/parameter costs, retries, header reconciliation, `429/418/403` fail-close and known/unknown consumer headroom.
3. One reviewed, immutable source/venv and rollback pair that preserves distinct effective UIDs, SO_PEERCRED, AF_UNIX-only consumer isolation, generation/READY/PAPER continuity, and no new public endpoint.
4. Natural full-cycle original-owner observation and rollback rehearsal using verified current source SHAs and unchanged traffic.

**Operator decision:** no discretionary P2-A market requests, no G1B runtime flag, no broker pointer switch, no new service/scheduler, and no fabricated request-weight acceptance. This HOLD does not suspend existing approved BS/PAPER natural operation. Next bounded change is to complete Gate A graph/tenant census on the *actual currently deployed* roots, then implement and test one isolated Gate B correction. When an independent correction passes its own Audit→Repair→Test→Deploy→Verify, deploy **that scoped fix only**; never wait for the entire P0–P5 or Stage×Pattern×Lane roadmap.

## S3 — Stage → Native WATCH Pattern identity baseline

**Result: BASELINE_CAPTURED / REPAIR_NOT_ADMITTED YET.**

Current S8 BS owner Stage cycle at `2026-10-22T10:01:43.068438+00:00` returned `PASS_RESEARCH_STAGE_RECEIPT_CYCLE`, `checked=5`, `native_watch_enabled=true`, `native_watch_checked=5`, `native_watch_appended=3`, `CURRENT_GENERATION_MISSING=2`. This is successful WATCH-only emission, not entry timing/READY.

At read-only sample:
- Active Native WATCH ledger: 158 signed observation rows for 37 distinct Opportunity IDs (may contain repeats, **not** independent outcomes).
- Active Stage provenance ledger: 3 `PASS_CAUSAL_STAGE_RECEIPT_WATCH_ONLY` transitions, all `PRE_GAINER` / `BASE_CONFIRMED`; only 2 had non-null Generation IDs.
- A **coarse** opportunity+episode+generation identity match found 22 WATCH *rows* attributable to 2 Stage Generations; this is **not** a four-packet same-current-source join, not a current-timeframe validity check, and not proof of a trade/entry outcome.
- Native WATCH receipt schema 1.1.0 carries `opportunity_id`, `generation_id`, `episode_index`, `source_packet_sha256`, pattern/timeframe evidence and explicitly no READY authority. It does **not** carry a canonical `movement_stage` field.
- Current Stage ledger contains a Generation-null `PRE_GAINER` receipt while `generation_alive=false`: do **not** insert the stage into any current WATCH or READY generation by symbol-only matching.

**Next S3 repair gate:** identify current Stage source receipt and exact generation/market-context/closed-bar hashes for the *same valid episode*; implement only an existing Stage/Web read-model causal join with an explicit `NOT_JOINED`/stale reason for absent evidence. The resulting state remains observational; do not fill a WATCH receipt from historical context or promote V2.2 RECHECK or READY. Freeze positive+negative fixtures and run isolated Web/owner regression before a separately accepted WATCH-only release. Recent/historical six-bar recency is an observation heuristic, not a BUY rule.

## Per-milestone process control

`Audit → Repair → Test → Deploy → Verify` **for each independently acceptable change**. Advance only after each step PASS. If any gate fails, stop that milestone at HOLD and preserve the running owner. A documentation-only audit does not require (and must not pretend to have) an application deployment. A scoped PASS may deploy immediately after tests without waiting for the whole roadmap, but deployment is never substituted for runtime verification. Keep implementation sessions bounded to 20–30 minutes, document exact tested release, rollback, checks and DONE/PENDING. SOP v2.1 remains primary; v2.2 is entry-timing SHADOW only.

## Effects

`SOURCE_MUTATION=NO`; `SERVICE_RESTART=NO`; `TIMER_MUTATION=NO`; `MARKET_PROBE=NO`; `READY_MUTATION=NO`; `PAPER_MUTATION=NO`; `BE_MUTATION=NO`; `LIVE_ORDER_CHANGE=NO`.
