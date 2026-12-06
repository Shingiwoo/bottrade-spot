# BOTTRADE-SPOT — AI Architecture Handoff

> **Read this first. One file, ~10 minutes, enough to work safely in this repo.**
> Snapshot: **2026-12-06 08:10 CET** (read-only verification on production VPS `vmi3305168`).
> Counters under “Live state” move every ~5 minutes; re-read them, do not treat them as constants.
> This file is a navigation map, not the canonical rulebook. When it conflicts with
> `docs/canonical/`, the canonical files and the deployed runtime win.
> Long-form append-only history: `docs/ARCHITECTURE.md` (newest entry 8 Nov 2026;
> Nov–Dec native-ledger work lives in `/mnt/spot/research/ops_audit_receipts/` and
> `ops_scratch_20261125/doc/`).

## 0. TL;DR facts (verified at snapshot)

| Fact | Value |
|---|---|
| Product | BOTTRADE-SPOT (BS): Binance **Spot** signal / PAPER decision system |
| Repo | `Shingiwoo/bottrade-spot`; local checkout `/root/.gh-bottrade-spot` |
| Git `HEAD` | `7bb8d9f` (local, test-only commit, not deployed) |
| `origin/main` | `0ee0535` |
| Running BS release | `/opt/bottrade-spot/releases/eb93c4885e8cd2b136fc2916d23448a85446ea60` |
| Running PAPER release | `/opt/bottrade-spot/releases/e82dba912c4107e4db8b9bac3881c5035c913a5d` |
| Running Web release | `/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-s3-ui-recovery-a8af9d16-20261101` |
| Execution mode | `PAPER_ONLY`; `LIVE_TRADING=false`; `BLOCK_LIVE_ORDER=true` |
| BE (Bottrade-execute) | Disconnected (`be_consumer_connected=false`) |
| Canonical READY owner | `SPOT_V4_CANONICAL_BS_PLAN_READY_V1` (single owner) |
| READY feed | 1316 signals, authority `CANONICAL_ACTIVE`, cutover `2026-10-21T22:47:59Z` |
| PAPER summary | 1316 READY rows, 1205 closed positions, 5 active positions, 11 active signals |
| Native watch ledger | 72 sealed segments (`part-000001`…`part-000072`) + active JSONL |
| Active units | 19 loaded `spot-v4-*` units, 16 timers (17 active at sample) |
| Known failed unit | `spot-v4-macro-daily-0700-v1.service` (observation-only, no trading authority) |

**Three rules that prevent most mistakes**

1. **Git HEAD is not the running system.** Behavior is defined by the deployed immutable
   release SHA + deployment receipt + runtime parity. This checkout is intentionally ahead of
   the release (`7bb8d9f` local vs `eb93c48` deployed).
2. **One authority per sector.** Only M21 (`canonical_bs_plan_ready_v1`) may create canonical
   READY. Research, shadow, Web, Telegram and Macro outputs never gain READY/order authority.
3. **No new components.** The architecture is frozen: repair/complete/optimize existing
   components only. A new service, timer, feeder, gateway, pipeline, lane, strategy cell or
   independent READY owner is Class D and must be refused unless an explicit Unfreeze Ticket exists.
   See `docs/canonical/RULEBOOK_BEKUKAN_KAPABILITAS_V1_1_20261124.md`.

### 0.1 Copy-paste handoff prompt

Send this single file first, then paste:

```text
You are taking over BOTTRADE-SPOT (BS), a Binance Spot signal + PAPER decision
system. Read ARCHITECTURE.md fully before changing anything, then AGENTS.md (top
section) and docs/canonical/RULEBOOK_BEKUKAN_KAPABILITAS_V1_1_20261124.md.
Hard rules: PAPER only, LIVE hard-blocked; M21 is the sole canonical READY
owner; never join by symbol alone; never backfill outcomes into pre-entry
decisions; Class D (new capability/service/timer) is refused; Git HEAD is not
the deployed release. Reply first with: the authority chain, what you may
change, and what is forbidden. Do not modify code until you have stated that.
```

Minimum portable bundle, in this order (all repo-relative):

```text
ARCHITECTURE.md
AGENTS.md
docs/canonical/RULEBOOK_BEKUKAN_KAPABILITAS_V1_1_20261124.md
docs/canonical/SYSTEM_CONTRACT.md
docs/canonical/GLOBAL_INVARIANTS.md
docs/canonical/DATA_CONTRACTS.md
```

---

## 1. What BS is (and is not)

BS is one integrated Spot decision system. It answers:

```text
MARKET LAYAK? -> KAPAN WINDOW? -> COIN MANA? -> ENTRY NOW / WAIT / SKIP?
-> EXPECTED REMAINING MOVE? -> REALISTIC CAPTURE?
-> INVALIDATION / TARGET / EXIT PROFILE -> ONE IMMUTABLE PLAN
```

Boundary:

```text
MARKET INTELLIGENCE / SENSORS   observe facts        (no trading authority)
        |
BOTTRADE-SPOT (BS)              decide WHAT is tradable and the complete immutable plan
        |
BOTTRADE-EXECUTE (BE)           decide HOW an approved plan is executed at the exchange
        |
LIVE                            hard-blocked; not connected
```

BS is **not**: a multi-system lab, a collection of independent signal engines, a profitability
claim, or a live-trading bot. Signal count is not the KPI; earlier/better/safer/real capture is.

---

## 2. Authority model (who owns what)

| Domain | Owner | Authority |
|---|---|---|
| Market data / discovery | S8 governed Binance Spot public broker | evidence only |
| Opportunity episode registry | `SPOT_V4_UNIFIED_OPPORTUNITY_V1` | identity only |
| Market context (BTC / coin / RS) | M09 | context; missing required context fails closed |
| Lane / strategy / profile | M12, Strategy Matrix | per-sector promotion only; may be `null` |
| Causal structure / generation | M10/M11/M13/M14 | generation lifecycle |
| Entry / risk veto | M18 / QIN / M19 | entry validity + veto |
| Target / exit | M20 | structural targets, fee-aware |
| **Canonical READY** | **M21 `canonical_bs_plan_ready_v1`** | **sole immutable plan authority** |
| PAPER lifecycle | M22 `canonical_signal_dev_paper_v1` | PAPER only; no real orders |
| Telegram | M23 notifier / presentation | presentation only; never decides |
| BE handoff | M24 | disconnected at snapshot |
| Web / UI | M37 `spot_v4_web` | read-only (`decision_authority=NONE`) |
| Macro / Sonar / Rotation | M25–M27 | observational; no READY gate |
| Research / outcome | `research/`, observation planes | evidence only; no auto-promotion |

Invariants: `PAPER_TRADING=true`, `LIVE_TRADING=false`, `BLOCK_LIVE_ORDER=true`. Research output
cannot create or mutate READY. Future/outcome data cannot feed a point-in-time decision. See
`docs/canonical/GLOBAL_INVARIANTS.md`.

---

## 3. End-to-end pipeline (logical M-stages -> real code)

M-numbers are logical module IDs used throughout the docs; they are **not** one file per module.
The current Unified BS oneshot (`scripts/spot_v4_strategy_matrix_shadow_v1.py`, historical name)
orchestrates the existing stages via bounded child processes.

```text
S8 public-market acquisition
  screener_v33/engine.py, forward_high_mover.py, leader_rotation.py, admission.py
        |
Unified opportunity episode (identity: opportunity -> generation -> plan/signal)
  screener_v33/spot_v4/unified_opportunity_v1.py
        |
Market context  M09 (BTC + coin closed bar + relative strength; USDT.D telemetry-only)
  unified_market_context_v1.py
        |
Strategy Matrix / lane  M12 (FAST | MEDIUM | SWING; one selected lane)
  screener_v33/spot_v4/strategy_matrix_shadow.py
        |
Causal structure / generation  M10/M11/M13/M14
  smc.py, support_resistance.py, trigger_contracts.py, plan_lifecycle.py,
  unified_generation_requalification_v1.py
        |
Entry planner / QIN / risk veto  M18/M19
  production_path.py, strategies.py, trade_plan.py
        |
Target / exit  M20 (structural TP1 net >= 1% after fees; 60/20/20 runner for new plans)
  trade_plan.py, dynamic_target_ladder.py, multi_target_outcome.py
        |
Canonical READY  M21  — write /var/lib/bottrade-spot-s8/bs/research/spot_v4_canonical_bs_plan_ready_v1/ready_feed.json
        |
        +--> PAPER  M22   canonical_signal_dev_paper_v1.py  -> /var/lib/bottrade-spot-s8/paper
        +--> Telegram M23 telegram_notifier.py / telegram_presentation*.py
        +--> Web M37      spot_v4_web/app.py (read-only projection)
        |
Outcome / settlement / research feedback (no automatic promotion)
  early_setup_profile_outcome_settlement_v1.py, multi_target_outcome.py,
  research feeds under /mnt/spot/research/contracts
```

Lane contracts (canonical):

```text
FAST   15m structure / 5m execution / 1m OBS ONLY
MEDIUM 4H / 1H / 15m
SWING  1W bias / 1D confirmation / 4H trigger
```

Identity hierarchy (never join by symbol alone):

```text
opportunity_id  ->  generation_id  ->  plan_hash / signal_id
```

---

## 4. Runtime topology

### 4.1 Releases and code roots

```text
/opt/bottrade-spot/releases/eb93c48...        active BS (Unified BS cycle)
/opt/bottrade-spot/releases/e82dba91...        active PAPER consumer
/home/coin_screener_v4_0_0_rc1_1/presentation/releases/web-s3-ui-recovery-a8af9d16-20261101
                                               active Web release (symlink: presentation/current)
/root/.gh-bottrade-spot                        Git checkout / working source
/home/bottrade-spot-sync                       legacy/source checkout referenced by older docs
/mnt/spot/research/publisher                   BS-owned research feed publisher code/config
/mnt/spot/research/contracts                   stable cross-service research contracts
/mnt/spot/research/ops_audit_receipts          audit/deploy receipts (root + agent)
/mnt/spot/backup                               retained backups / rollback evidence
```

BS and PAPER intentionally run **different** immutable releases (S8 output/version separation).
Do not "align" them without an explicit reviewed deployment.

### 4.2 State roots

```text
/var/lib/bottrade-spot-s8/bs/       BS research/opportunity/ledger state
/var/lib/bottrade-spot-s8/paper/    PAPER signals, events, ready_feed.json, telegram state
/var/lib/bottrade-spot-s8/notifier/ Telegram delivery/broker state
/var/lib/bottrade-spot-s8/audit/
/var/lib/bottrade-spot-ledger-scrub/status.json   daily ledger scrub status
```

Key artifacts:

| Artifact | Path |
|---|---|
| Canonical READY feed | `/var/lib/bottrade-spot-s8/paper/ready_feed.json` (and BS copy under `.../bs/research/spot_v4_canonical_bs_plan_ready_v1/`) |
| PAPER cycle summary | `/var/lib/bottrade-spot-s8/paper/latest_summary.json` |
| Native watch ledger | `/var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1/native_pattern_lane_watch_receipts.part-NNNNNN.jsonl` |
| Stage provenance | `.../stage_provenance_receipts.jsonl`, `.../stage_provenance_cycle_diagnostics.json` |
| Research feed V2 | `/mnt/spot/research/contracts/spot_v4_research_signal_feed_v2.json` |
| Settlement feed V1 | `/mnt/spot/research/contracts/spot_v4_research_settlement_feed_v1.json` |
| Ledger scrub status | `/var/lib/bottrade-spot-ledger-scrub/status.json` |

### 4.3 systemd units (active at snapshot)

Core trading-adjacent:

```text
spot-v4-unified-bs-v1.timer / .service               BS cycle (oneshot, root)
spot-v4-canonical-signal-dev-paper-v1.timer / .service   PAPER consumer (oneshot)
fresh-rotation-web.service / .socket                 Web UI (loopback UDS, read-only)
shingiwoo-telegram.service                           Telegram ops adapter
spot-s8-telegram-notifier.service                    restricted S8 notifier
```

Observation / macro / ops:

```text
spot-v4-macro-daily-0700-v1.timer        weekly/daily macro snapshot  (currently FAILED, observation-only)
spot-v4-macro-m9e-official-v1.timer      macro official source overlay
spot-v4-fred-daily-v1.timer              FRED daily cache
spot-v4-etf-btc-holdings-v1.timer        ETF holdings context
spot-v4-etf-btc-reaction-v1.timer        ETF reaction context
spot-v4-etf-institutional-flow-v1.timer  ETF flow context
spot-v4-capital-rotation-rolling-health-v1.timer
spot-v4-btc-wallstreet-session-v1.timer
spot-v4-storage-housekeeping.timer       retention + 50% free-space floor
spot-v4-web-s4-resource-guard.timer      read-only disk/memory monitor
spot-v4-native-ledger-scrub-v1.timer     daily 03:17 (+jitter) ledger scrub
```

Other existing research/ops units live under `ops/systemd/` (account performance, research
feeds, taker flow, A2 refresh, micro sonar, etc.). Treat them as existing components.

### 4.4 Native watch ledger (important recent subsystem)

Purpose: durable, tamper-evident archive of native watch/pattern-lane receipts.

```text
screener_v33/spot_v4/native_watch_ledger_rotation_v1.py   append + seal + rotate
screener_v33/spot_v4/native_watch_ledger_limits_v1.py     single source of capacity constants
screener_v33/spot_v4/native_watch_rollback_v1.py          recovery path
scripts/ops/spot_v4_native_ledger_scrub_v1.py             full/compare scrub, --advance-anchor
scripts/ops/spot_v4_native_ledger_scrub_scheduled_v1.py   daily wrapper + System alert
```

Rules that matter:

- Append is in-place; manifest is sealed; index covers **sealed** segments only.
- Manifest may **grow** (tail-extend) but must never shrink; stat pins (`inode`/`mtime_ns`) mean a
  copied/restored ledger requires re-seal or `--init-manifest`.
- The scheduled scrub is **compare-only** and never advances the anchor. A legitimate rotation
  leaves the anchor stale (`WARN ANCHOR_STALE`) until a human runs `--advance-anchor` after a clean scrub.
- Capacity is 512 segments; alarm starts at 410 (exit 3 + System-topic alert). At snapshot:
  72 sealed segments (~14%).
- Scrub status file at snapshot: `PASS`, `level=OK`, 71 segments / 18,742 records (02:22 run);
  the ledger rotated to segment 72 at 04:37, so an anchor advance is expected.

---

## 5. Repository map

```text
coin_screener_v3_3.py              legacy V3.3 entry (historical evidence runtime)
screener_v33/                      core engine and domain modules
  engine.py                        S8 discovery/scanner pipeline
  smc.py, support_resistance.py    causal structure / S-R
  trigger_contracts.py             trigger + QIN contracts
  trade_plan.py, strategies.py     plans, targets, exit geometry
  telegram_notifier.py             delivery/broker
  spot_v4/                         ~205 V4 modules (pipeline, macro, ledger, research, web contracts)
spot_v4_web/                       FastAPI read-only Web/UI + read models
scripts/                           452 operational/entry/test helper scripts
scripts/ops/                       scrub, receipt store, native ledger, guard scripts
deploy/                            unit files, release scripts, staging dirs
ops/systemd/                       additional installed units
docs/                              380+ domain docs (append-only architecture log included)
docs/canonical/                    authoritative contracts, taxonomy, invariants, governance
tests/                             large mixed corpus; current gate is a focused subset
config/                            cohort/taxonomy fixture JSON
research/, research_inputs/        research inputs/artifacts
```

Entry points to know:

```text
scripts/spot_v4_strategy_matrix_shadow_v1.py   Unified BS cycle (orchestrator)
scripts/spot_v4_canonical_signal_dev_paper_v1.py   PAPER consumer
scripts/spot_v4_canonical_bs_plan_ready_v1.py      canonical READY producer
scripts/spot_v4_research_signal_feed_v2.py         pre-entry research feed publisher
scripts/spot_v4_research_settlement_feed_v1.py     post-entry settlement feed publisher
screener_v33/spot_v4/native_watch_ledger_rotation_v1.py
```

---

## 6. Data contracts (minimum an AI must respect)

1. **READY is immutable.** Once a plan is in the canonical feed, never rewrite its plan hash,
   identity, or historical targets. New evidence creates a new generation/plan.
2. **Causal point-in-time only.** No future candle, outcome, MFE/MAE, or settlement data in a
   pre-entry decision or in Research Feed V2. Outcome data belongs only to Settlement Feed V1.
3. **Exact joins.** Use `detection_id`, `signal_id`, `opportunity_id`, `generation_id`,
   `provenance_sha256`. Symbol-only joins are forbidden.
4. **Fail closed.** Missing/stale required context (BTC, coin, RS), unknown strategy cells,
   conflicting lanes/families, unreadable anchors, or integrity mismatch must block, not guess.
5. **Separate planes.** Pre-entry research (V2 feed) and post-entry settlement (V1 feed) are
   different contracts. Do not backfill outcome into V2.
6. **PAPER != READY != BE != LIVE.** A READY row is not a fill. A PAPER position is not an order.
7. **Telegram is presentation.** One editable canonical message per coin/topic/episode; delivery
   timestamps are not market facts; no synthetic CHoCH/BOS when provenance is absent.

Canonical detail: `docs/canonical/SYSTEM_CONTRACT.md`, `docs/canonical/DATA_CONTRACTS.md`,
`docs/canonical/SECTOR_REGISTRY.md`.

---

## 7. Governance and change control (non-negotiable)

From `AGENTS.md` + `docs/canonical/RULEBOOK_BEKUKAN_KAPABILITAS_V1_1_20261124.md`:

```text
Class A  Repair          same behavior, bug fix                    allowed
Class B  Simplify        net lines <= 0, consolidation             encouraged
Class C  Bounded Change  behavior change inside existing contract   needs delta + 1-step rollback
Class D  New Capability  new module/service/timer/feeder/gateway    REFUSED unless Unfreeze Ticket
```

Session rules:

- 1 session = 1 module, 1 hypothesis, 1 delta proof, 1 rollback point, 20–30 minutes.
- Delta evidence goes to `/mnt/spot/research/ops_audit_receipts/YYYY-MM-DD_M##_<class>.md`
  **before** deploy. Tested SHA must equal deployed executable SHA.
- Git merge ≠ deployment. Deployment requires exact reviewed SHA, parity check, receipt, and
  post-deploy functional/safety verification.
- Documentation is part of the change: `CHANGELOG.md` always; `README.md` / `RELEASE_MANIFEST.md`
  / relevant domain doc when current state changes. Checker:
  `scripts/check_documentation_sync_v1.py`.
- Local VPS pytest/CI only. **No paid GitHub Actions**; hosted workflows are parked.
- **Never read or print secrets**: `.env`, `EnvironmentFile`, API keys, Telegram tokens/chat IDs,
  SSH keys, `/proc/*/environ` — not even for audit.
- Root-required operations are handed to the operator as exact commands; do not self-escalate.
- Acceptance labels: `PASS_DEPLOY_VERIFIED` (evidence exists) vs `NATURAL_PENDING` (future market
  event not yet observed). Never present tests as proof of edge or profitability.

---

## 8. Live state at snapshot (2026-12-06 08:10 CET)

Verified read-only:

```text
BS last cycle     Result=success, ExecMainStatus=0 (cycle running at sample)
PAPER last cycle  Result=success, ExecMainStatus=0
READY feed        1316 rows, authority CANONICAL_ACTIVE, cutover 2026-10-21T22:47:59Z
PAPER summary     evaluated 07:08Z, 5 active positions, 11 active signals,
                  1205 closed, duplicate open symbols 0, live_order_change=false
BE                be_consumer_connected=false, be_consumer_owner=null
Ledger            72 sealed segments (~14% of 512), scrub PASS/OK
Failed units      spot-v4-macro-daily-0700-v1.service (exit 1),
                  systemd-networkd-wait-online.service
```

Interpretation guardrails:

- 1316 READY is **cumulative history**, not 1316 live trades.
- 5 active PAPER positions are **not** exchange positions.
- Missing macro snapshot does **not** block READY; macro carries `decision_authority=NONE`.
- A `FAIL_OPEN` research block (e.g. read-only filesystem errors in `latest_summary.json`) is an
  observation-plane degradation, not a trading-plane failure.

---

## 9. Known traps / stale areas

1. **Two architecture documents.** This root file is the fast map; `docs/ARCHITECTURE.md` is the
   append-only operational log. Its newest entry is 8 Nov 2026 and it predates the Nov–Dec native
   ledger repairs. Prefer receipts under `/mnt/spot/research/ops_audit_receipts/` and the
   `ops_scratch_20261125/doc/` reports for ledger state.
2. **Repo `deploy/*.service` files are historical.** Installed units point at
   `/opt/bottrade-spot/releases/<exact-sha>`, not at the `/home/coin_screener_v4_0_0_rc1_1` paths
   still present in some repo copies. Always read `systemctl show <unit> -p ExecStart`.
3. **Release names ≠ Git branches.** `eb93c48` / `e82dba91` / `web-s3-...` are immutable release
   identities, not branches. `HEAD=7bb8d9f`, `origin/main=0ee0535`, deployed BS=`eb93c48`.
4. **Tests are a mixed corpus.** Hundreds of historical tests encode superseded contracts. Use
   the current focused gate, not a blind `pytest tests/`.
5. **Registry/state may be `null` by design.** Unpromoted strategy/profile fields are explicit
   `null` authority declarations, not missing data to "fill in".
6. **Ledger anchor is manual.** Rotation makes the anchor stale by design; do not auto-advance it.
7. **Do not add a timer to "fix" freshness.** Repair the existing owner; new schedulers are Class D.

---

## 10. Read-only diagnostic commands

```bash
# what is actually running
systemctl show spot-v4-unified-bs-v1.service -p ExecStart -p Result -p ExecMainStatus
systemctl show spot-v4-canonical-signal-dev-paper-v1.service -p ExecStart -p Result
systemctl list-timers 'spot-v4-*' --no-pager
systemctl --failed --no-pager

# canonical feed / PAPER state (no secrets)
python3 -c "import json;d=json.load(open('/var/lib/bottrade-spot-s8/paper/ready_feed.json'));print(d['signal_count'],d['authority_mode'],d['cutover_at'])"
python3 -c "import json;d=json.load(open('/var/lib/bottrade-spot-s8/paper/latest_summary.json'));print({k:d[k] for k in ('active_position_count','canonical_ready_feed_count','be_mutation','live_order_change')})"

# ledger + scrub
ls /var/lib/bottrade-spot-s8/bs/research/spot_v4_unified_opportunity_v1/ | tail
cat /var/lib/bottrade-spot-ledger-scrub/status.json

# git truth
git -C /root/.gh-bottrade-spot log --oneline -5
git -C /root/.gh-bottrade-spot status --porcelain
```

---

## 11. Reading order for another AI

1. This file.
2. `AGENTS.md` (top section = current rulebook v1.1).
3. `docs/canonical/RULEBOOK_BEKUKAN_KAPABILITAS_V1_1_20261124.md`
4. `docs/canonical/FINAL_SYSTEM_ARCHITECTURE_FREEZE_V1_20261009.md`
5. `docs/canonical/SYSTEM_CONTRACT.md` (+ `SECTOR_REGISTRY.md`, `GLOBAL_INVARIANTS.md`)
6. `docs/canonical/CHANGE_CONTROL.md`
7. `README.md` (objective, operating mode, navigation)
8. `RELEASE_MANIFEST.md` (operational ownership snapshot)
9. `docs/ARCHITECTURE.md` (history; read newest 1–3 sections only)
10. Domain docs under `docs/` only for the specific issue being worked.

Deep references:

```text
docs/operations/BOTTRADE_SPOT_MODULE_ACCESS_RUNBOOK_20261024.md   M01–M40 routing
docs/canonical/DATA_CONTRACTS.md                                  schemas/identities
docs/canonical/DEPLOYMENT_POLICY_PAPER_EPOCH_AND_LIVE_V1_20261012.md
docs/operations/SPOT_V4_FAST_DEPLOYMENT_PATH_RUNBOOK_20261012.md  R0/R1/R2 deploy
docs/canonical/SINGLE_OPERATOR_QA_RELEASE_POLICY_V1_20261015.md
CHANGELOG.md                                                       chronology
```

---

## 12. Glossary

| Term | Meaning |
|---|---|
| BS / BE | BOTTRADE-SPOT decision system / BOTTRADE-EXECUTE execution system |
| S8 | governed Binance Spot public-market acquisition/scanner stage |
| M01–M40 | logical module/sector IDs used across ops docs (not files) |
| READY | canonical, immutable BS trade plan emitted by M21 |
| PAPER | simulated admission/management of READY plans; no exchange orders |
| BE handoff | contract that would let BE execute; disconnected at snapshot |
| Native watch ledger | tamper-evident receipt archive for native watch/pattern lanes |
| Anchor | scrub reference for the ledger, advanced manually after verified rotation |
| Cohort / watermark | frozen evidence boundary; never reset to manufacture throughput |
| Research feed V2 | pre-entry, causal, SIMULATE-only cross-service contract |
| Settlement feed V1 | post-entry, finalized outcomes only; non-canonical |
| Class A/B/C/D | repair / simplify / bounded change / forbidden new capability |
| PASS_DEPLOY_VERIFIED | tested + exact-SHA deployed + runtime parity verified |
| NATURAL_PENDING | implementation proven; a future natural market event is still awaited |
