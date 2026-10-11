# BOTTRADE-SPOT — Evidence Depth, Historical Data and Causal Replay Rule V1

Date: 2026-10-11
Status: OWNER-APPROVED REPOSITORY WORK RULE; DOCS ONLY; NO DEPLOY
Change ID: BOTTRADE_SPOT_EVIDENCE_DEPTH_CAUSAL_REPLAY_RULES_V1_20261011
Applies: Chat A/B/C, all project AI agents, and subsequent chats.

Normative precedence: current README GOAL LOCK, Final System Architecture Freeze 2026-10-09, Sector Registry, Change Control, exact deployed runtime SHA/receipts, SOP-ANALISIS-CRYPTO-v2.1.md. V2.2 entry-timing only after actual source is verified.

## 1. Read deeper autonomously — within the original goal

When source ownership, historical coverage, replay evidence, coin lifecycle, system behavior, as-of context, identity or negative controls are insufficient **for the task already requested**, proactively follow the next relevant authorized NON-SECRET READ-ONLY evidence source without waiting for a separate "audit deeper" instruction. Do not stop at the first missing field or one winning coin. Stop when sufficient evidence to finish the same task has been established, or a real access/time/data limitation is proven.

This expands evidence READING, not project SCOPE. Do not start unrelated architecture/security projects, new schedulers, collectors, paid data feeds, strategy cells, PR chains or perpetual research. Distinguish proven P0 blockers on the affected real code path from irrelevant risks; the latter are not blockers. Once a defect is sufficiently proven, prefer the smallest source fix and targeted tests over repeated audit. Existing max 20-minute implementation/review/debug/deploy sessions remain binding. Read-only historical exploration may be independently scoped without authorizing a second implementation goal.

## 2. Nonnegotiable private secret boundary

NEVER access, open, read, print, grep for values, upload, commit, summarize or expose private credentials: exchange API keys/secrets, bearer tokens, passwords, .env/EnvironmentFile contents, SSH private keys, signing keys, authentication cookies, /proc process environ, secret-bearing systemd Environment values, Telegram bot tokens/private chat routing values, private personal data or similar sensitive payloads.

Allowed for an already known sensitive path: safe metadata (existence, owner, mode, size, mtime) when needed, without following untrusted links; source code *variable names* without values; sanitized public/source test fixtures and permission/capability attestations. Never ask user to paste keys. Do not dump raw process command lines, full units or logs if they may contain secrets. If a question can only be answered by secret content, stop that step, offer a non-secret test/mock/attestation and report limitation without exposing the values. This also applies to scripts executed with root.

## 3. Sudo/root — provide operator command, do not make it a dead end

Prefer available least-privilege source tools; Frix Ops first on VPS when available, SentinelX/GitHub fallback. If exact protected non-secret state verification or necessary maintenance requires sudo/root, prepare a specific narrow command for the USER/OPERATOR to execute. Include goal, exact vetted/pinned SHA/script path, safe redacted output, prerequisites, expected exit, abort condition and rollback for a mutating operation. For root scripts require copied and SHA-verified files in a root-private protected directory; never execute UID994-writable staging as root. Never emit secret-bearing commands or unbounded dumps.

Root operator runs the command; the assistant does not access raw secrets. Explicit user approval remains required for an actual timer pause/writer freeze, state change, coherent backup/quarantine, S8 release, trading cutover or destructive action. These existing *real* gates must be observed, but do not create additional speculative authorization steps. Once a reviewed operation is approved, implement the smallest safe action instead of looping over redundant audits.

## 4. Evidence ladder and source-completeness rule

1. Verify exact latest Git main and deployed runtime SHA, canonical docs, source producer/reader/caller, owner, available PR/release receipts.
2. Review bounded non-sensitive native source history: Sonar/FAST/Micro, Unified Opportunity/episode, Phase2 Market Context, Phase3, Generation, Plan, PAPER, journal event timestamps and matching IDs. Existing Telegram delivery/dedup proof may use safe metadata/IDs already sanctioned; do not inspect private route payloads.
3. Search existing archived history/replay: immutable JSONL summaries, OHLCV/trade caches, confirmed SMC pivots, previous research fixtures, frozen cohorts, policy versions, outcomes and negative controls. Check retention windows and truncation. Avoid gigabyte-wide indiscriminate scans and Sonar temporary files.
4. Where needed, supplement with authorized public historical sources: Binance Spot closed klines/trades/volume, BTC/USDT.D, sector and dated catalyst; Futures funding/OI/taker is supplemental for a Spot analysis only if causally relevant. Respect rate limits, observation timestamps, provider constraints and zero-cost requirement. No new long-running collector.
5. Use existing offline replay tools with T0-frozen as-of inputs, temporal holdout, proper universe membership, realistic fills/SL/TP/fees and rejected/failed-breakout controls.
6. If blocked after the relevant sources were checked, explicitly mark DATA_UNAVAILABLE, PARTIAL, STALE or SOURCE_INSUFFICIENT with missing fields and attempted sources. For protected non-secret evidence, provide sudo/root command rather than a generic blocker.

## 5. Replay and multi-coin policy

Keep three evidence planes separate: T0_KNOWN (closed candle and source evidence available then), LATER_OBSERVED (future price and outcomes ONLY for evaluation), SYNTHETIC (unit fixtures, never real-market acceptance). Do not use candle not yet closed at T0, future maxima as entry evidence, price-only data as proof of historical volume/taker, or a later +X% MFE as realized profit.

Require symbol, opportunity_id+episode_index, changing Phase2 market_context_id, exact current Phase2→Phase3→Generation join, source cutoff and pivot confirmation, stage provenance, invalidation and active authority. Never join by symbol/time proximity. L3.5 snapshot identity PASS does not authorize stage carryover: stage_carryover_authorized=false until independently validated. No stale READY/generation reuse.

An overall lifecycle/pattern/replay conclusion must use multi-coin and negative controls rather than LUMIA alone: MBL (breakout vs WAIT_RETEST), STRK (FAST/Generation/Plan PENDING), CHIP (shadow DIRECT_ENTRY/WAIT_RETEST), LSK (terminal Generation vs persistent thesis), BANK/CVC/BIGTIME and other relevant archived positives and failures IF source exists. List natural T0 availability COMPLETE/PARTIAL/UNAVAILABLE for each, and avoid claiming generalization if only one complete coin exists. A narrowly scoped S8 security/recovery task needs writer/ledger coverage instead of irrelevant coin replay.

For economic validation, keep denominator and time-based comparison correct (discovery, WATCH, Generation, QUALIFIED, READY, PAPER, TP1-first/STOP-first, realized after fees). Historical event journals without authenticated event price or cross-source IDs remain source-local read-model evidence; never fill missing price/link with hindsight.

## 6. Avoid audit paralysis and preserve safety

Read/verify deeper to RESOLVE the requested problem, not to invent extra gates. A clear actual defect should proceed to minimal tested repair and documentation. The GOAL LOCK, no-new-component freeze (12 logical components, 3 lanes, 14 Strategy Matrix cells), one canonical READY authority, S7/S8 real cutover protections and root operator safety remain intact. No paid GitHub Actions, no silent runtime/ledger/scheduler/BE/LIVE changes. Scope expansion or materially different strategy promotion requires explicit operator consent.

Every material result: OBJECTIVE, SOURCE + GIT SHA, ACTUAL DEPLOY SHA, NON-SECRET DATA CHECKED, T0 COMPLETENESS BY COIN, VERIFIED/INFERRED/UNAVAILABLE, NEGATIVE TESTS, ACTUAL FIX OR PROVEN BLOCKER, TESTS, DONE/PENDING, DEPLOYMENT and NEXT MINIMUM ACTION. This policy is document-only; no production mutation.

## 2026-10-11 — Independent executor, no Chat B/Chat C handoff as a release gate

Change ID: `SELF_SERVICE_RELEASE_OWNER_CHAT_INDEPENDENCE_20261011`. **Chat labels identify workstreams, not security principals, release authority or extra approvals.** When the user has authorized a task, a single agent/session (including Chat C) may independently fetch Git/runtime facts, exercise read-only QA, perform offline replay, verify code provenance, reconcile its source change with latest main, evaluate relevant S7/S8 gates and prepare the smallest release within the existing canonical owner. **Never stop solely because "Chat B approval" is absent.** The repository's actual owner/sector contract remains; an AI chat is not a separate owner.

For a legitimately narrow observation-only Web/static/non-trading release, apply the **exact isolated deployment-scope** rules already documented in this Change Control; do not inherit unrelated S8 cutover blockers without a proven transitive dependency. For changes affecting active Unified BS, Stage producer/writer, Phase2/3/Generation, READY, Signal Dev PAPER or shared storage, apply their true release gates: trusted exact SHA, relevant S7/source QA, non-secret OS order isolation, limited affected-writer drain, **coherent backup of the actually shared mutable state, independently tested restore, dedup/ledger compatibility, rollback and controlled natural-cycle acceptance**. Check these in one bounded preflight; if genuinely PASS and the operator has authorized that exact production change, execute the minimum controlled PAPER-only deployment without requiring an inter-chat signoff. If FAIL, name the single real blocking step and prepare the exact safe root operator command; do not create a new speculative audit program or pause unrelated Web/A2 services.

P0.12A writer evidence: 46 candidate directory names are NOT 46 active writers; A2 / Focused Positions do not automatically block the S8 recovery snapshot absent a proven writer/dependency intersection. Existing root audit had one proc-scan error and cron indirection. As of the 2026-10-11 report, coherent S8 backup and isolated restore are still NOT DONE and S8 PAPER cutover remains NO-GO. DO NOT treat this rule as retroactive cutover authorization or as permission to run sudo, read secrets, freeze timers, delete Sonar temps or relax Stage carryover. Resume operations at the minimum remaining P0.12B transactional backup/restore gate; approved, reviewed operator command for privileged steps. Per-session engineering limit remains 20 minutes.

