## 2026-10-31 — Runner V2 distribution consumer contract CLOSED

M23 Telegram and M37 Web are read-only consumers of the M21/M22 Runner V2 lifecycle. They must not derive an alternate protection or deadline. Telegram material lifecycle signature includes producer fields `runner_activated_at`, `runner_invalidation_price`, `runner_invalidation_previous_price`, `runner_invalidation_source`, `runner_structure_timeframe`, `runner_higher_timeframe_guard`, `runner_max_hold_until`, `runner_closed_at`, `runner_exit_price`, `runner_exit_reason`, and `runner_exit_source_timeframe` so any material Runner change edits the existing card.

Web economic projection recognizes persisted `runner_closed_at` as `CLOSED_RUNNER`. Producer observation state `RUNNER_CLOSED` belongs to the existing terminal observation set and must not be included in active_signal_count. Exact current-data parity verified: signal files/status 278, Web projected 278, producer active16, Web active16, economically open positions6. The economic-capital-active set remains exactly `OPEN | PARTIAL_TP1_60 | RUNNER_ACTIVE_20`; CLOSED_RUNNER is terminal history.

Production presentation sources: BS/PAPER `e82dba912c4107e4db8b9bac3881c5035c913a5d`; Web adapter merge `2c9ca009bedc6c3f0dd83d71237c65e3f490ff41`. No READY/PAPER mutation authority is granted by these consumer fields.

---

## 2026-10-31 — Runner V2 M22 lifecycle fields

For a STANDARD_60_20_20 position after TP2, M22 may persist Runner-management fields without rewriting the immutable M21 plan/hash: `runner_management_policy_id`, `runner_activated_at`, `runner_invalidation_price`, `runner_invalidation_previous_price`, `runner_invalidation_source`, `runner_invalidation_source_available_at`, `runner_structure_timeframe`, `runner_higher_timeframe_guard`, `runner_structure_last_closed_at`, `runner_max_hold_mode`, `runner_max_hold_until`, `runner_closed_at`, `runner_exit_price`, `runner_exit_reason`, and `runner_exit_source_timeframe`. Terminal Runner position state is `CLOSED_RUNNER`; normalized accounting must report realized_fraction=1.0 and remaining_fraction=0.0 after close. Historical `invalid_below` remains audit data and is not overwritten when Runner authority changes after TP2.

Web/Telegram consumers must read these producer-owned fields; they must not independently calculate a different Runner invalidation/deadline. PR #1795 contains the minimal Web CLOSED_RUNNER projection but was not production-accepted in Session 1; detailed Telegram projection remains Session 2.

---

## 2026-10-30 — P6 Web consumer projection of P5-B PAPER states

For presentation/read-model purposes, `economic-capital-active` is the exact set:

`OPEN | PARTIAL_TP1_60 | RUNNER_ACTIVE_20`

The backward-compatible Web collection name `open_positions` contains all three states. `observation_monitoring` must exclude all three while exposure remains economically active.

Web must project producer-owned `paper_position_accounting` without recomputing allocations. P4 execution qualification is read from persisted PAPER execution geometry: `passed=true` and `acceptance_checks.TP1_NET_OK=true`. Web must not independently restore the superseded gross-4%/2R rule.

Historical terminal `FULL_TP1_V1` and other `CLOSED_*` states remain observation/history rows. This projection is presentation-only and cannot mutate M21 READY or M22 PAPER.

---

## 2026-10-30 — Active Target/Exit + PAPER allocation contract (P5-B)

For newly compiled plans:

```json
{
  "exit_policy_id": "STANDARD_60_20_20_REFERENCE_V1",
  "allocations": [
    {"target_level": 1, "fraction": 0.60},
    {"target_level": 2, "fraction": 0.20}
  ],
  "target_allocation_sum": 0.80,
  "runner_fraction": 0.20,
  "allocation_sum": 1.00,
  "runner_allowed": true,
  "runner_activation_after_target_level": 2,
  "runner_exit_policy_id": "STRUCTURAL_INVALIDATION_ONLY_V1",
  "trailing_allowed": false,
  "break_even_auto_move_allowed": false,
  "forbidden_auto_stop_widening": true
}
```

Allocation fractions are always relative to the **original filled quantity**, not to the remaining position. TP3+ structural targets are runner objectives/observations and carry no additional allocation.

PAPER `paper_position_accounting` is normalized to original quantity 1.0 and contains realized/remaining fractions, per-leg fee-aware net return, realized/economic net contribution to initial notional, and runner unrealized return/contribution. Historical immutable `FULL_TP1_V1` rows remain valid and retain their original 100%-TP1 semantics.

This section supersedes older default-target/FULL_TP1 contract text below for new plans only.

---

# Canonical Data Contracts

Status: **CANONICAL_ACTIVE**
Version: **2.6.11**

## Identity

Canonical decision artifacts must preserve, when applicable:

```text
symbol
opportunity_id
detection_id
lineage_id
generation_id
signal_id
plan_snapshot_id
decision_at
observed_at
```

Identity fields are not interchangeable. A fresh generation must not reuse a prior generation identity merely because symbol/lineage is the same.

### Opportunity episode lineage V1

Unified Opportunity schema 1.1.0 adds explicit episode lineage:

```text
opportunity_id
episode_index
opportunity_id_created_at
episode_anchor_at
pure_bs_first_seen_at
fresh_rotation_first_seen_at
last_seen_at
```

`first_seen_at` remains the backward-compatible episode anchor. It is not a
substitute for source-specific freshness.

Re-entry identity policy:

```text
continuous current-union membership
-> preserve opportunity_id

left current union, returns within 24h
AND no Pure-BS native episode change
-> preserve opportunity_id

returns after >24h
-> mint new opportunity episode

Pure-BS first_discovered_at changes
-> mint new opportunity episode immediately
```

The 24h boundary is identity-only and does not expire an active trade thesis,
entry plan, generation, READY plan, or order.

Migration is non-retroactive: current IDs at activation are adopted as-is and
older missing lineage is not reconstructed from future knowledge.

## Contract provenance

Every canonical READY/BS plan must be able to identify the active contract tuple:

```text
universe_contract
discovery_contract
opportunity_contract
market_context_contract
lane_strategy_contract
profile_contract
entry_contract
qualification_contract
target_exit_contract
ready_plan_contract
```

## Point-in-time rule

Decision inputs must satisfy:

```text
source_event_at <= decision_at
source_bar_close_time <= observed_at
outcome_fields NOT READ by decision path
```

Incomplete/stale provenance fails closed or waits according to the owning sector contract; it must not be silently reconstructed from future data.

## Global Taxonomy V2 exhaustive contract — 2026-10-07

Global Taxonomy V2 may advertise `taxonomy_exhaustive=true` only through the
T10 final gate artifact after every required upstream audit passes.

```text
T1 deterministic active universe
+ T4/T5 100% canonical resolution
+ T6 primary-only breadth / no double-count
+ T7 confidence + provenance PASS
+ T8 causal historical replay PASS
+ T9 negative controls PASS
→ T10 taxonomy_exhaustive = true
```

The exhaustive flag is a **taxonomy coverage/audit state**, not trading
authority.

```text
decision_authority = NONE
execution_effect   = NONE
runtime_mutation   = false
```

PRIMARY membership is the only breadth/leader-density denominator.
SECONDARY membership remains context-only. Explicit exclusions and external
anchors remain outside the primary denominator.

Exhaustive state is not permanent. A newly-active symbol absent from the final
audited registry must immediately produce:

```text
PENDING_CLASSIFICATION
taxonomy_exhaustive = false
pending breadth effect = NONE
```

The state returns to exhaustive only after the new active symbol receives
reviewed canonical PRIMARY membership or an explicit exclusion with
provenance.

## Capital Rotation T10 taxonomy-consumer contract — 2026-10-07

Capital Rotation shadow/UI must consume the final runtime T10 taxonomy:

```text
/home/coin_screener_v4_0_0_rc1_1/
  research/spot_v4_global_taxonomy_v2/
  t10/primary_breadth_taxonomy.json
```

The legacy static config
`config/spot_v4_capital_rotation_sector_taxonomy_v1.json` is not the default
runtime taxonomy after T10 promotion.

Consumer output must preserve:

```text
taxonomy_declared_exhaustive
taxonomy_exhaustive
taxonomy_exhaustive_invalidated_by_unclassified
taxonomy_coverage_state
taxonomy_coverage_pct
promotion_eligible
promotion_blocked_reason
```

Effective exhaustive status is fail-closed:

```text
declared exhaustive TRUE
+ active unclassified count = 0
→ effective exhaustive TRUE

declared exhaustive TRUE
+ any active unclassified symbol
→ effective exhaustive FALSE
→ promotion_eligible FALSE
```

This is still research/UI context only:

```text
decision_authority = NONE
execution_effect   = NONE
READY/PAPER/Telegram/BE/live-order mutation = NO
```

## Immutable BS plan minimum

```json
{
  "signal_id": "...",
  "opportunity_id": "...",
  "generation_id": "...",
  "symbol": "...",
  "side": "BUY",
  "lane": "FAST|MEDIUM|SWING",
  "strategy": null,
  "profile": null,
  "sector_authority": {},
  "entry_plan": {},
  "invalidation": {},
  "targets": [],
  "exit_profile": "...",
  "qualification": {},
  "market_context": {},
  "contract_versions": {},
  "decision_at": "...",
  "canonical_ready": true,
  "immutable": true
}
```

Lane is a required canonical value for newly-qualified Unified BS plans.
Strategy and Profile remain required keys but stay explicit `null` until their
own promotions.

```text
sector_authority.lane.authority = CANONICAL_ACTIVE
lane = FAST | MEDIUM | SWING

sector_authority.strategy.authority = UNPROMOTED
sector_authority.profile.authority = UNPROMOTED
research_fill_forbidden = true
```

A research/challenger value may not be copied into a canonical field merely to
make the field non-null. It may remain only under an explicitly non-authoritative
research annotation namespace.

BE may append execution facts; it may not rewrite these BS decision fields.

## READY authority cutover contract — 2026-09-22

Canonical READY authority is selected by the shared
`SPOT_V4_READY_AUTHORITY_CUTOVER_V1` state.

```text
authority state missing / invalid / before cutover
→ V4_RC1_PAPER_READY_OWNER remains READY owner

valid authority state AND decision_at >= cutover_at
→ SPOT_V4_CANONICAL_BS_PLAN_READY_V1 becomes READY owner
```

The cutover is generation/time scoped and non-retroactive.

```text
retroactive_ready = false
duplicate_ready_owner_allowed = false
```

Pre-cutover READY artifacts remain historical immutable records. Pre-cutover
Unified BS candidates are not retroactively promoted. A canonical READY emitted
after cutover is append-only in the canonical READY registry.

The Phase-8D READY feed is an isolated BS artifact at first activation:

```text
paper_consumer_connected = false
telegram_consumer_connected = false
be_consumer_connected = false
live_order_change = false
```

Those consumers require separately reviewed cutovers.

## Read-only analysis/export contracts

A consumer may export canonical BS facts for human or machine analysis without
becoming a decision authority.

The first registered contract is:

```text
SOP_ANALYSIS_PACKET_V1
```

Its authority is strictly:

```text
READ_ONLY_CONSUMER
READY_OWNER = false
ENTRY_OWNER = false
STRATEGY_OWNER = false
QUALIFICATION_OWNER = false
TARGET_OWNER = false
EXECUTION_EFFECT = NONE
```

Analysis exporters must separate causal decision data from post-decision
monitoring data.

```text
DECISION_PACKET
  source = point-in-time READY/frozen inputs only
  outcome source read = forbidden

UPDATE_PACKET
  source = post-decision monitoring/settlement
  feedback into DECISION_PACKET = forbidden
```

A presentation attribute such as `SOP_10PCT_CANDIDATE` may summarize a user's
analysis preference but cannot qualify, reject, promote or mutate a canonical BS
signal.

Missing optional telemetry must remain explicit `null/NOT_AVAILABLE`; an
exporter may not synthesize a zero value to imply evidence that does not exist.

Analysis exporters must not read, mutate or reset a frozen research cohort
unless that cohort is explicitly their versioned input contract.


## Multi-source authoritative READY normalization

SOP_ANALYSIS_PACKET_V1_1 may normalize more than one existing READY owner
without becoming a READY owner itself.

    canonical V4 READY:
      authoritative_ready = true
      canonical_ready = true
      ready_source = CANONICAL_V4_READY

    multi-strategy READY:
      authoritative_ready = true
      canonical_ready = null
      ready_source = MULTI_STRATEGY_PAPER
      ready_owner_contract = strategy_id

The normalized authoritative_ready flag means only that the source owner's
existing READY decision is being represented faithfully. It grants no decision
authority to the exporter.

For multi-strategy signals, a DECISION_PACKET may consume only a prospective
immutable pre-lifecycle decision snapshot. A later lifecycle file containing
fill, MFE/MAE, target-hit or invalidation outcome data is not a valid Decision
Packet source.

Target authority is explicit per target. Consumers must preserve kind/source
classification and must not infer authority from TP number.

Historical multi-strategy lifecycle files without a pre-lifecycle decision
snapshot fail closed rather than being reconstructed as immutable decisions.


## Source-neutral causal market context

Market context attached to an immutable decision must be keyed by the decision owner's native source identity rather than assuming one universal identifier.

```text
source_identity_type = detection_id | generation_id
source_identity      = exact owner identity
symbol
decision_at
```

Prospective MSP market context uses `SPOT_V4_CAUSAL_MARKET_CONTEXT_V1`.

For CONTINUATION_V4, the source identity is the immutable `generation_id`.
For MACRO_SCALP_V1, the existing native source identity remains `detection_id`.

The context capture contract requires:

```text
market_data_as_of = decision_at
closed_bar_cutoff <= decision_at
USDT.D sample_at <= decision_at
capture boundary = before immutable MSP decision snapshot freeze
retrospective_join = false
future_source_read = false
outcome_source_read = false
```

An MSP Decision Packet may consume market context only from its immutable decision snapshot. Missing historical context must remain unavailable; the exporter may not join later runtime registrations to reconstruct it.

Market-context capture is telemetry only. A capture failure must not mutate strategy, entry, qualification, READY, targets, Telegram delivery or execution.


## Analysis/reporting contracts — reviewed deployment candidate

Status: **ACTIVE_DEPLOYED_READ_ONLY_REPORTING**

### SOP_ANALYSIS_PACKET_V1_2

V1.2 is a backward-compatible source candidate over V1.1 plus A5.2 causal context.

Decision market identity is normalized as:

```text
market.source_identity_type = detection_id | generation_id
market.source_identity
market.context_model
market.context_schema_version
market.observed_at
market.availability =
  AVAILABLE_CAUSAL_SOURCE_JOIN |
  NOT_AVAILABLE_EXACT_CAUSAL_JOIN
```

Decision invariants remain:

```text
outcome_sources_read = false
lifecycle_source_read = false
p2_sources_read = false
retrospective_join = false
future_source_read = false
```

Update Packet is explicitly post-decision and cannot feed Decision Packet. It may normalize current/high/low/MFE/MAE, highest TP, target hit timestamps, invalidation and lifecycle state.

All packet timestamps remain UTC ISO-8601.

### SIGNAL_PERFORMANCE_REPORT_V1.1

Reporting authority only:

```text
REPORTING_ONLY = true
READY_OWNER = false
STRATEGY_OWNER = false
EXIT_OWNER = false
EXECUTION_EFFECT = NONE
```

Its one-signal-one-contribution metric uses the highest target reached, or invalidation loss before TP1. It is **NET SIGNAL PERFORMANCE**, not realized paper PnL.

Closed outcome buckets are explicit and mutually reconciling:

~~~text
TP outcome
SL before TP1
Closed after TP
Other closed
~~~

invalid_loss_pct counts only SL before TP1. A signal that reached one or more
targets and later invalidated contributes only its highest reached target.

V1.1 adds presentation/audit coverage metadata without changing report math:

- exact reporting period remains stored internally as UTC start/end;
- Telegram renders that period as an inclusive WIB calendar range;
- coverage records signal_count plus first/last Signal ID;
- first/last bounds are ordered by decision_at ascending with Signal ID as deterministic tie-breaker.

These contracts become running presentation/reporting behavior only after
exact-SHA deployment closeout. They never acquire READY, strategy, target,
exit, or execution authority.


## Evidence namespaces and cross-layer identity — 2026-09-20

Research and audit consumers must preserve the distinction between:

```text
CANONICAL_MSP_SIGNAL
STRATEGY_MATRIX_CELL
STRATEGY_MATRIX_P3P4_ROUTE
STRATEGY_MATRIX_FINAL_CONTRACT
```

The same opportunity/detection may appear in more than one downstream layer.
Therefore cross-layer row counts must not be summed as independent opportunities.

A full-plan research positive control requires same-plan coherence:

```text
entry
+ structural invalidation
+ risk
+ target ladder
+ owner identity
```

Aggregate Strategy Matrix movement hit-rate is not a substitute for row-level
full-plan evidence.

## P2 V3.1 causal dataset identity — 2026-09-20

Profile-research datasets must preserve an explicit independence cluster:

```text
DETECTION:<detection_id>
or
GENERATION:<generation_id>
```

Rows emitted by downstream observers for the same detection do not become new
independent observations.

For a feature snapshot anchored to a decision timestamp, post-decision
execution fields such as paper `fill_price` must not be used as causal inputs.
They may be joined only after the feature dataset has been frozen, as
execution/outcome evidence.

Missing historical context must remain missing. A current market-context value
must not be substituted for an unavailable exact historical join.

## Outcome-join identity contract — 2026-09-20

Research outcome joins must preserve the authority of the joined identity:

```text
signal_id    → signal lifecycle
detection_id → detection movement
entry_plan_id / plan_sha → plan lifecycle
```

A coarser identity may be attached as contextual evidence but may not be
promoted to a more specific authority.

Example:

```text
detection +4%
!=
pending EPLR plan TP1 hit
```

Feature rows frozen before outcome inspection must not be recomputed after an
outcome join.

## Minimum target normalization contract — 2026-09-20

When a canonical BS field represents a one-sided minimum price bound, its
exchange normalization must preserve that bound.

For LONG TP1:

```text
normalized_tp1 >= raw_minimum_tp1
normalized_tp1 lies on tickSize grid
```

A generic floor-to-tick transformation is not valid for this field.

Historical immutable plans retain the normalization policy under which they
were created; they are not rewritten after a contract correction.


## Public Signal ID V1 — presentation-only

```text
MODEL            = SPOT_V4_PUBLIC_SIGNAL_ID_V1
PREFIX           = BS#
INITIAL_SEQUENCE = 400001
MONOTONIC        = TRUE
IMMUTABLE        = TRUE
REUSE            = FORBIDDEN
```

The public ID is an additional presentation identity and never replaces
canonical `signal_id`.

Registry contract:

```text
canonical signal_id -> BS#NNNNNN
BS#NNNNNN -> canonical signal_id
```

Historical bootstrap orders assignments by `decision_at ASC` with canonical
`signal_id` as deterministic tie-breaker. Future allocations are persisted
atomically.

Public episode aliases inherit the public ID of the first-publication owner.

### Signal Performance Report V1.2 public coverage

Report JSON keeps canonical:

```text
first_signal_id
last_signal_id
```

and adds presentation-only:

```text
first_public_signal_id
last_public_signal_id
```

Telegram rendering prefers the short public values when present. Report math
and cohort membership do not change.


## Unified BS market-context completeness — 2026-09-23

`context_complete` represents completeness of the evidence required by the
active market-context contract, not completeness of every telemetry field.

While USDT.D declares:

```text
usdt_d_riskoff_policy = NOT_APPLIED_TELEMETRY_ONLY_V1
```

the required completeness tuple is:

```text
btc_context_complete
AND coin.closed_bar_cutoff_at present
AND relative_strength_complete
```

USDT.D remains visible under its own availability/completeness fields and does
not participate in the gate. If USDT.D is later promoted to an applied
canonical gate, that must be an explicit contract change.

Missing required BTC/coin/relative-strength evidence continues to fail closed.


## Phase-7 default lane target ladder V1 — 2026-09-23

Phase-7 target plans may expose:

```text
target_plan.lane_target_policy.requested_lane
target_plan.lane_target_policy.effective_lane
target_plan.lane_target_policy.fallback_applied
target_plan.lane_target_policy.max_targets
target_plan.default_ladder_policy
target_plan.default_lane_ladder_used
target_plan.targets[1..10]
```

Current capacity:

```text
null / unknown = effective FAST = 3
FAST           = 3
MEDIUM         = 5
SWING          = 10
```

The fallback is local to Target/Exit. The canonical Lane field remains null
until Lane has its own promotion.

Target construction:

```text
TP1 = max(4%, 2R), then tick CEIL
TPn = max(previous * 1.04, entry + (n+1)R), then tick CEIL
```

All target prices must be strictly ascending. Strategy/Profile are not required
for default target construction.

`exit_plan` remains unchanged in this release:

```text
FULL_TP1_V1
allocations=[{target_level:1, fraction:1.0}]
runner_allowed=false
trailing_allowed=false
```

The Phase-8 immutable READY registry prevents a newer Phase-7 target plan from
rewriting a previously emitted plan/hash for the same exact generation.


## Signal Dev PAPER observability V1.1 — 2026-09-23

Signal Dev PAPER schema advances from `1.0.0` to `1.1.0` for mutable
lifecycle observability only.

New fields:

```text
current_price
current_move_pct
```

Semantics:

```text
current_price    = latest closed 1m close already consumed by the paper lifecycle
current_move_pct = (current_price - fill_price) / fill_price * 100
```

These fields are not part of the immutable BS plan and cannot mutate:

```text
plan_hash
targets_sha256
entry_reference
structural invalidation
target ladder
exit policy
```

Existing terminal historical rows are not rewritten solely to upgrade schema.

Presentation consumers may also derive durations from persisted timestamps:

```text
active duration  = fill_at -> UI server time while non-terminal
terminal duration = fill_at -> invalid_at / terminal target hit / window_completed_at
target duration  = fill_at -> first_hit_at[TPn]
```

The presentation layer must not fetch market data independently.


## Unified USDT.D context V1 — Data Contracts 2.5

Unified Market Context schema advances:

```text
1.1.0 -> 1.2.0
```

USDT.D context may include:

```text
usdt_d_provider
usdt_d_source_mode
usdt_d_credential_mode
usdt_d_refresh_owner
usdt_d_freshness
usdt_d_frames.5m
usdt_d_frames.15m
usdt_d_frames.1h
usdt_d_frames.4h
usdt_d_frames.1d
usdt_d_ready_timeframes
usdt_d_maturity
usdt_d_transition_state
```

Each frame carries at least:

```text
ready
trend
change_pct
delta_pct_points
delta_ema_pct_points
actual_lookback_min
continuity_ok
```

Maturity cannot bridge a discontinuous history gap. Existing history is not
backfilled or rewritten.

Forward shadow evidence:

```text
SPOT_V4_USDTD_SHADOW_QUALITY_EVIDENCE_V1
schema_version = 1.0.0
decision_authority = NONE
automatic_promotion = false
minimum_terminal_sample = 30
```

Historical replay uses immutable Signal Dev BTC/relative-strength decision
context plus only USDT.D samples at-or-before the same decision timestamp.


## Discovery Market Mover Rotation V1 — 2026-09-24

Fresh Rotation snapshot schema `1.4.0` may include:

```text
market_movers.model = SPOT_V4_MARKET_MOVER_ROTATION_V1
market_movers.schema_version = 1.0.0
market_movers.captured_at_utc
market_movers.source = BINANCE_SPOT_PUBLIC_24H_TICKER
market_movers.window = 24H_ROLLING
market_movers.gainers[]
market_movers.losers[]
market_movers.rank_index{}
```

Each rank-index row may contain:

```text
symbol
price
change_24h_pct
quote_volume_24h

gainer_rank
loser_rank
prior_gainer_rank
prior_loser_rank
gainer_rank_delta
loser_rank_delta

gainer_state
loser_state
```

The rank comparison uses only the previous persisted Fresh Rotation snapshot.
No missing historical rank is reconstructed from future data.

```text
OLD_RANK - NEW_RANK > 0
=> rank strengthened
```

Unified Opportunity may copy these fields into the Fresh Rotation source
provenance payload with
`market_mover_observational_only=true`. The fields remain annotations and may
not affect source union membership, opportunity identity, canonical score, or
any downstream trading decision.

The first post-activation snapshot is a bootstrap baseline. Rank-velocity
classification becomes available only from subsequent snapshots.


## Discovery Market Mover Rotation V2 — 2026-09-24

Fresh Rotation snapshot schema advances:

```text
1.4.0 -> 1.5.0
```

The existing Fresh Rotation model identity remains
`FRESH_ROTATION_TOP10_V1_2` for compatibility.

The `market_movers` namespace advances to:

```text
model = SPOT_V4_MARKET_MOVER_ROTATION_V2
schema_version = 2.0.0
source = BINANCE_SPOT_PUBLIC_MULTI_WINDOW_TICKER
window = 1H_4H_24H_ROLLING
windows_supported = [1h, 4h, 24h]
```

Per-symbol telemetry may include:

```text
change_1h_pct
change_4h_pct
change_24h_pct

quote_volume_1h
quote_volume_4h
quote_volume_24h

gainer_rank_1h / 4h / 24h
loser_rank_1h / 4h / 24h
prior ranks
rank deltas
window-specific mover states
window_alignment
```

`rank_index` is observational. Unified Opportunity may preserve exact snapshot
fields in Fresh Rotation source provenance only when
`market_mover_observational_only=true`.

Backward-compatible V1 aliases remain 24h-derived:

```text
gainer_rank
loser_rank
prior_gainer_rank
prior_loser_rank
gainer_rank_delta
loser_rank_delta
gainer_state
loser_state
```

Missing 1h/4h data remains explicit; it must not be converted to zero and cannot
participate in candidate admission, score, opportunity identity, Lane, Strategy,
Profile, Entry, Qualification, Target/Exit, READY, Paper, Telegram, BE, or live
orders.

The Web presentation may display the mover namespace only when its persisted
authority flags remain `NONE/false`. An unsafe or malformed mover authority
payload is suppressed from the UI rather than promoted.


## Market Mover Forward Evidence V1 — 2026-09-24

Model:

```text
SPOT_V4_MARKET_MOVER_FORWARD_EVIDENCE_V1
schema_version = 1.0.0
```

Prospective observation identity:

```text
observation_id
opportunity_id
symbol
observed_at
mover_model = SPOT_V4_MARKET_MOVER_ROTATION_V2
category_tags[]
features{}
classification_frozen_pre_outcome = true
selection_uses_outcome = false
```

Exact future READY binding:

```text
signal_id
opportunity_id
generation_id
ready_at
plan_hash
mover_observation_id
mover_observed_at <= ready_at
symbol_only_join = false
```

The observation used by a READY generation must be the latest stored Market
Mover observation for the same exact `opportunity_id` at-or-before
`ready_at`. A same-symbol observation from another opportunity episode is not
eligible.

Signal Dev outcome joins must additionally match exact
`signal_id + opportunity_id + generation_id`.

Outcome evidence may contain:

```text
TP1_FIRST | SL_FIRST | WAIT
highest_tp_hit
mfe_pct
mae_pct
fill_at
tp1_at
invalid_at
time_to_tp1_min
```

The first activation records all existing READY signal IDs as baseline and does
not backfill them into the forward cohort.

Category summaries may include:

```text
registered_ready
paper_signal_joined
decisive
tp1_first
sl_first
tp1_first_rate_pct
sl_first_rate_pct
tp1_first_uplift_vs_all_pp
sl_first_delta_vs_all_pp
median_mfe_pct
median_mae_pct
median_time_to_tp1_min
review_eligible
```

`review_eligible=true` requires at least 30 decisive samples for that category
and grants no automatic promotion or ranking authority.


## A2 Multi-Horizon Outcome Dataset research contract — 2026-09-25

Model:

```text
SPOT_V4_MULTI_HORIZON_OUTCOME_DATASET_V1
```

Authority:

```text
decision_authority = NONE
execution_effect   = NONE
automatic_promotion = false
ready_mutation      = false
paper_mutation      = false
telegram_mutation   = false
be_mutation         = false
live_order_change   = false
```

The A2 dataset is anchored only to an immutable Canonical READY identity:

```text
signal_id
opportunity_id
generation_id
plan_hash
symbol
ready_at / decision_at
canonical entry_reference
canonical lane
```

Historical rows whose canonical Lane is unavailable remain excluded. A later
realized move may not be used to reconstruct or guess a missing Lane.

Outcome market path is recomputed from Binance Spot public **closed 1m klines**.
The partial 1m candle containing a non-boundary READY timestamp is excluded.
PAPER fill, PAPER exit, TP lifecycle, pre-TP1 failure close, and current
`FULL_TP1_V1` behavior are not read as A2 outcome truth.

Required horizon fields:

```text
1h
3h
6h
12h
24h
48h
72h
5d
7d
```

Each horizon records at minimum:

```text
state = PARTIAL | MATURE_COMPLETE | MATURE_INCOMPLETE
mfe_pct
mae_pct
close_return_pct
max_high
min_low
last_close
expected_closed_bars
observed_closed_bars
coverage_ratio
data_complete
```

Threshold path fields are pre-registered at:

```text
+4%
+10%
+20%
+30%
+50%
+80%
+100%
+150%
+300%
+500%
```

with status:

```text
HIT
NOT_HIT_7D
PENDING_7D
UNRESOLVED_DATA_INCOMPLETE
```

and first-hit time measured at the close timestamp of the first 1m bar whose
high reaches the threshold. This is bounded candle precision; A2 does not claim
intrabar tick ordering.

OHLC storage may use a resumable local Binance cache or official Binance bulk
historical archives. Bulk history alone is never sufficient to create a causal
training row: an exact pre-outcome decision/observation anchor must also exist.

A2 outcomes are labels/research evidence only. They must not be read by the
decision path that created the same signal.


## F1 A3.0 Causal Feature Snapshot research contract — 2026-09-25

Model:

```text
SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_V1
```

F1 freezes decision-time mechanical evidence before A3 Expected Move is
allowed to inspect A2 labels.

Hard causality:

```text
market_bar.close_time <= decision_at
canonical_source_observed_at <= decision_at
feature_cutoff_at <= decision_at

future_data_read = false
outcome_source_read = false
paper_lifecycle_read = false
current_market_replacement_for_history = false
```

Required snapshot identity:

```text
signal_id
opportunity_id
generation_id
plan_hash
symbol
decision_at
feature_cutoff_at
feature_snapshot_sha256
```

Feature namespaces may include closed-bar multi-timeframe structure,
EMA/RSI/ATR, volume/rVol, BTC-relative strength, structural room, and immutable
Canonical READY context/provenance. A mechanical HH/HL/LH/LL/BOS/reclaim input
is not a final SMC verdict.

Missing historical evidence must remain explicit `UNAVAILABLE`; F1 must not
substitute a current order book, current breadth, current strategy/profile
research output, or any post-decision outcome.

SOP compatibility target:

```text
SOP_ANALYSIS_DATA_PACKET_V2@2.1.0
```

Compatibility means F1 fields can supplement causal packet requirements. It
does not grant F1 reasoning, READY, target, strategy, profile, exit, or
execution authority.

F1 authority is permanently research-only until an explicit promotion:

```text
decision_authority = NONE
execution_effect = NONE
automatic_promotion = false
ready_mutation = false
paper_mutation = false
telegram_mutation = false
be_mutation = false
live_order_change = false
```

A2 outcome labels may be joined only after the F1 snapshot is frozen and only
for evaluation/calibration. They may never become source features for their own
decision timestamp.


## F2 A3.1 Expected Move PRECALIBRATION research contract — 2026-09-25

Model:

```text
SPOT_V4_EXPECTED_MOVE_RESEARCH_V1
mode = PRECALIBRATION
```

Prediction input is restricted to one already-frozen
`SPOT_V4_CAUSAL_FEATURE_SNAPSHOT_V1` row. F2 must not read A2 outcomes,
PAPER lifecycle, Telegram state, current market data, or any source whose
timestamp is after the F1 decision boundary.

Lane supplies capture-window semantics only:

```text
FAST   -> 0-6H
MEDIUM -> ~1-2D
SWING  -> <=7D
```

Magnitude cases are not lane constants. In PRECALIBRATION they are row-local
hypotheses derived from causal structural-room and recent-range evidence.
`minimum_edge_pct=4` is the A1 analytical floor and does not replace the
canonical `max(4%,2R)` target rule.

F2 may emit:

```text
base_case_pct
primary_case_pct
stretch_case_pct
magnitude_candidates
structural_target_evidence
continuation_capacity
evidence_quality
```

but may not set canonical magnitude, target, exit, READY, or execution state.

A2 may be joined only after the F2 prediction dataset is frozen and only for
descriptive evaluation/calibration research. Same-cohort A2 results may not be
used to retune F2 and then be reported as validation.

Authority:

```text
decision_authority = NONE
execution_effect = NONE
automatic_promotion = false
ready_mutation = false
paper_mutation = false
telegram_mutation = false
be_mutation = false
live_order_change = false
```

Evidence quality is capped at MEDIUM until H7 temporal validation and A3.2.


## F3 A2.1 incremental refresh contract — 2026-09-25

`SPOT_V4_MULTI_HORIZON_OUTCOME_INCREMENTAL_REFRESH_V1` may update only A2 research artifacts. It must preserve the A2 identity/market-path schema and the no-trading-authority contract.

Hard rules:

```text
current READY anchors UNION previous A2 anchors
7d MATURE_COMPLETE rows -> immutable preserve
partial/incomplete rows -> refresh from raw market cache
new lane-valid READY -> append
identity drift -> fail closed
fetch/data error -> preserve previous published dataset
cache -> fetch missing tails only
single instance -> mandatory
minimum free disk -> 120 GiB by default
READY/PAPER/Telegram/BE/live mutation -> forbidden
```

The refresher is not a source of decision evidence for the same trade. A2 remains evaluation evidence only.


## F4 Analytical Research presentation contract — 2026-09-25

Model:

```text
SPOT_V4_ANALYTICAL_RESEARCH_PRESENTATION_V1
```

Routes:

```text
/research
/api/research/latest
```

The API is presentation-only and may read:

```text
A1 frozen horizon semantics
A2 persisted raw market-path outcomes
A3/F2 frozen PRECALIBRATION predictions
```

Hard boundary:

```text
A3 prediction evidence
        ↓ exact signal_id join
A2 outcome evidence
        ↓
presentation / observability only
```

For predicted-vs-actual:

```text
FAST   endpoint = 6h
MEDIUM endpoint = 48h
SWING  endpoint = 7d
```

Prediction error and case-hit fields are valid only when the lane endpoint is
`MATURE_COMPLETE`. Partial endpoints must expose those fields as null.

The presentation adapter must verify persisted source digests and trading
authority flags before displaying data. A failed A2 refresh may produce
`ui.status=STALE` while preserving the last valid A2 dataset; it must not
fabricate data or use legacy fallback.

Authority:

```text
decision_authority = NONE
execution_effect = NONE
market_fetch = false
presentation_only = true
legacy_fallback = false
READY/PAPER/Telegram/BE/live mutation = false
```


## S1 SOP V2 Analytical Adapter contract — 2026-09-25

Model:

```text
SOP_V2_ANALYTICAL_ADAPTER_V1
schema_version = 1.0.0
```

Parent packet remains:

```text
SOP_ANALYSIS_DATA_PACKET_V2
schema_version = 2.1.0
```

S1 may add optional `analytical_research` evidence only to:

```text
candidate_stage_inputs
magnitude_inputs
target_inputs
hyper_pump_inputs
invalidation_inputs
```

Hard rules:

```text
source A3 = SPOT_V4_EXPECTED_MOVE_RESEARCH_V1 / PRECALIBRATION
selection = latest exact symbol match by decision_at
A2 outcome read = false
future-data read = false
PAPER lifecycle read = false
decision authority = NONE
execution effect = NONE

existing section status/verdict fields = unchanged
final candidate stage = not set
final magnitude bucket = not set
canonical target = not overridden
hyper phase/status = not set
selected invalidation = not overridden

no exact A3 match
-> analytical_research.status = UNAVAILABLE
-> never fabricate evidence
```

The adapted packet must recompute its packet SHA256 after enrichment.

A3 PRECALIBRATION evidence is research context for assistant reasoning only. It
must not become a decision-feedback path from A2 outcomes into current SOP
analysis.

## FAST Strength-First Signal Dev provenance V1 — 2026-09-28

New FAST PAPER rows may persist two additive evidence objects:

~~~text
fast_strength_first:
  model
  schema_version
  mode
  symbol
  generation_id
  decision_id
  decision_action
  decision_lane
  decision_snapshot_age_seconds
  decision_episode_age_seconds
  episode_binding
  strength_discovery_authority
  strength_discovery_path
  immediate_flow_pass
  relative_strength_verdict
  reason_codes
  gate_admitted
  shadow_would_admit
  legacy_would_admit
  live_order_change=false

major_mover_fast:
  eligible
  badge="⚡ MAJOR MOVER FAST"
  subtype=FRESH_IGNITION|REACCELERATION|SECOND_LEG|SQUEEZE|CATALYST_BREAKOUT
  precursor_state
  provenance_only=true
  changes_decision_authority=false
  changes_chase_guard=false
~~~

episode_binding is the immutable READY generation id bound to the currently
fresh Sonar decision episode id. The binding is forensic provenance; it does
not mutate plan_hash, target geometry, structural invalidation, Lane, Strategy,
Profile, BE state, or exchange execution.

A missing/stale Sonar decision under PAPER_ENFORCE is represented as a
suppressed FAST admission and is not backfilled later as though the original
entry had occurred.


## FAST Strength Ingress provenance V1 — 2026-09-28

~~~text
SPOT_V4_FAST_STRENGTH_INGRESS_V1:
  evaluated_at
  source = FAST_STRENGTH
  counts.active
  source_freshness:
    sonar:
      status
      observed_at
      age_seconds
      max_age_seconds=600
    micro:
      status
      observed_at
      age_seconds
      max_age_seconds=180
    fresh_rotation:
      status
      observed_at
      age_seconds
      max_age_seconds=1800
  rows[]:
    symbol
    active=true
    episode_id
    episode_seq
    episode_started_at
    observed_at
    price
    reason_codes[]
    current_strength:
      micro_state
      sonar_state
      activity_state
      major_mover_state
      attention_score
      gainer_rank_1h
      gainer_rank_4h
      change_1h_pct
      change_4h_pct
      micro_persistent_up_5m
    decision_authority=NONE
    execution_effect=NONE
    live_order_change=false
~~~

Unified Opportunity V1 schema 1.4.0 may carry:

~~~text
fast_strength_active
fast_strength_episode_id
fast_strength_first_seen_at
fast_strength_evidence
source_class = FAST_STRENGTH_ONLY | MULTI_SOURCE | existing classes
~~~

A changed FAST-strength episode id is an explicit opportunity identity/rearm
event. It can trigger fresh downstream canonical recomputation, but cannot
itself create READY. Missing/stale FAST-strength input is fail-open for the
existing Pure-BS + Fresh-Rotation union and cannot be converted into fresh
strength evidence.

Sonar Fast Qualification may persist:

~~~text
support_resistance.fast_resistance_authority:
  state
  gate_pass
  fresh_breakout_zone
  breakout_evidence
  hard_block
  zone_timeframe
  zone_method
  duration_bars
  touch_episodes
  accepted_retest
  strength_score

support_resistance.fast_resistance_gate_pass
~~~


### FAST Strength ingress_path hardening — 2026-09-28

`current_strength.ingress_path` is one of:

~~~text
MAJOR_MOVER_PRECURSOR
MARKET_MOVER_CONFIRMED
MICRO_SONAR_CONFIRMED
~~~

Rows with `ingress_path=null` are not emitted as active FAST-strength ingress
rows. Individual reason codes remain observable even when their combination is
insufficient for canonical ingress.


## SOP Analysis Data Packet V2.2 Sonar Handoff — 2026-09-30

Current preferred analysis packet:

    SOP_ANALYSIS_DATA_PACKET_V2
    schema_version = 2.2.0
    packet_class   = SOP_V2_1_DATA_REQUIREMENTS_PACKET
    requirements  = SOP-ANALISIS-CRYPTO-v2.1.md

V2.2 is additive over historical V2.1. It introduces two top-level
read-only evidence blocks: sonar_context and sonar_transition.

The blocks project already-persisted evidence from Micro Sonar, Unified
Attention Sonar, FAST Strength Ingress, Major-Mover Precursor, Sonar FAST
Qualification and Sonar Entry Decision. The packet does not re-run detector
logic and does not promote Sonar into READY or execution authority.

Hard boundary: Sonar detected is not entry; packet transports evidence;
assistant keeps reasoning authority; raw Binance evidence remains required for
cross-check.

sonar_transition may use only persisted causal state/event sequences.
Historical events may explain an earlier ignition/reacceleration/second-leg
transition, but stale evidence must not be presented as current flow/RS/
execution confirmation.

Authority remains decision_authority=NONE and execution_effect=NONE. No
READY/PAPER/Telegram/BE/live mutation is introduced.

Schema 2.1.0 remains historical/backward-readable. Frozen F1/A3 research
artifacts that explicitly declare SOP_ANALYSIS_DATA_PACKET_V2@2.1.0
compatibility are not rewritten by this upgrade.


## External Intelligence Shadow V1 — 2026-10-01

SPOT_V4_EXTERNAL_INTELLIGENCE_SHADOW_V1 is a non-authoritative research observer for public external market-intelligence events.

Primary artifact:
research/spot_v4_external_intelligence_shadow_v1/latest.json

State/event ledger:
state.json
events.jsonl

The model may normalize public source events and compare their timestamps with persisted Sonar / FAST-strength events. It cannot create or mutate canonical opportunity, READY, Signal Dev, PAPER lifecycle, Telegram, BE, or LIVE orders.

Hard authority contract:
decision_authority = NONE
execution_effect = NONE
automatic_promotion = false

External-before-internal timing is observational lead/lag evidence only and is not a causality claim or an entry predicate.


## External Intelligence Shadow V1.1 — CoinSonar V2 and stable Telegram identity — 2026-10-01

Schema:

    model = SPOT_V4_EXTERNAL_INTELLIGENCE_SHADOW_V1
    schema_version = 1.1.0

V1.1 adds public source COINSONAR_V2 with family MICRO_ACCELERATION.

Additional optional event evidence:

    micro_window_seconds
    micro_price_change_pct
    micro_volume_usdt
    buy_volume_usdt
    sell_volume_usdt
    dominant_side
    dominant_pct
    alerts_this_hour
    observed_at_source

When a Telegram post id is available, event identity is stable across collection
cycles and is derived from source_key + post_id. Telegram published time is
preferred over collector fetch time. Prior duplicate state rows for the same
public message identity are collapsed before persistence.

The presentation API SPOT_V4_WEB_EXTERNAL_INTELLIGENCE_V1 is version 1.1.0 and
is exposed on /api/v2/external-intel. Primary page route is /sonar-v2;
the historical /live-v2 route remains an alias.

Authority is unchanged:

    decision_authority = NONE
    execution_effect = NONE
    automatic_promotion = false

MICRO_ACCELERATION and alerts_this_hour are evidence/persistence context only.
They cannot directly create ENTRY, READY, PAPER, Telegram, BE, or LIVE actions.


## Early Evidence Bridge V1 — SEB-1 source contract — 2026-10-01

`SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1` is a bounded, non-authoritative
research/read-model ledger for early mover evidence.

Primary runtime artifacts when activated:

    research/spot_v4_early_evidence_bridge_v1/latest.json
    research/spot_v4_early_evidence_bridge_v1/state.json

The ledger does not own discovery, Strategy/Profile selection, canonical
opportunity identity, entry qualification, READY, PAPER, Telegram, BE, or
LIVE orders.

Hard authority contract:

    decision_authority = NONE
    execution_effect = NONE
    automatic_promotion = false
    changes_admission = false
    changes_score = false
    ready_mutation = false
    paper_mutation = false
    telegram_mutation = false
    be_mutation = false
    live_order_change = false

SEB-1 external scope is limited to stable CoinSonar V2 Binance Spot
`MICRO_ACCELERATION` events already persisted by External Intelligence
Shadow V1.1. Source messages are de-duplicated by their stable `event_id`.

Episode identity is not symbol-only. Before SEB-2 canonical identity linking,
the bridge uses:

    symbol
    + bounded episode
    + stable source-event anchor

A later-arriving earlier source event may correct
`external_first_seen_at`, but it must not rebind the already established
bridge `episode_id` or its identity anchor.

The three clocks are intentionally distinct:

    external_first_seen_at / external_last_seen_at
        = source-observed event time

    external_runtime_first_ingested_at /
    external_runtime_last_ingested_at
        = External Intelligence fetched_at

    bridge_first_seen_at / bridge_last_seen_at
        = time the bounded bridge first/currently observed the episode

Freshness is fail-closed: both source-event recency and runtime-ingestion
recency must satisfy the bridge freshness window. A recently fetched old
source event cannot become fresh merely because it was ingested recently.

Internal evidence is current/bridge-observed evidence only in SEB-1.
`internal_first_seen_at` remains null with
`internal_first_seen_status=NOT_AVAILABLE_CAUSALLY` unless a future stage
can reconstruct exact episode-first timing from causal source events.
Current internal state and bridge-observed internal peak state are retained
separately so later NORMAL/DECAY/EXTENDED state cannot silently erase a
stronger state previously observed by the bridge.

Current BS linkage is deliberately deferred:

    current_opportunity_id = null
    current_generation_id = null
    current_bs_status = DEFERRED_TO_SEB2

The ledger is bounded:

    retention_hours = 72
    episode_gap_seconds = 1800
    max_episodes = 500
    max_events_per_episode = 64

No unbounded bridge event log is part of the SEB-1 contract. No new scheduler
is introduced; source integration is fail-open from the existing External
Intelligence sidecar. Decision Board and Candidate Detail integration remain
out of scope until SEB-3 and SEB-4.


## Early Evidence Bridge V1.1 — SEB-2 current BS causal join — 2026-10-01

Schema:

    model = SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1
    schema_version = 1.1.0

SEB-2 adds a read-only current-BS identity join to the bounded early-evidence
ledger. It does not create, mutate, or replace canonical BS identity.

Authoritative current-BS source models:

    SPOT_V4_UNIFIED_OPPORTUNITY_V1
    SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1
    SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1
    SPOT_V4_CANONICAL_BS_PLAN_READY_V1

Each source must be model-valid, non-future, and no older than 15 minutes at
the bridge observation time. Missing, stale, invalid, or future source
provenance fails closed.

### Opportunity join

A bridge episode may link to the one current Unified Opportunity row for the
same symbol only when the canonical opportunity episode relationship is
causally supportable.

Allowed relations:

    external episode overlaps/follows current opportunity episode anchor
    -> EVIDENCE_WITHIN_CURRENT_OPPORTUNITY_EPISODE

    external episode ends before current opportunity episode anchor
    AND lead <= 6 hours
    -> EARLY_EVIDENCE_PRECEDES_CURRENT_OPPORTUNITY

Otherwise the bridge may report that a current BS symbol exists, but it must
not expose that opportunity_id as joined evidence:

    current_bs_present = true
    current_opportunity_id = null
    current_bs_status = CURRENT_OPPORTUNITY_CAUSAL_RELATION_NOT_PROVEN

No retrospective nearest-event join is allowed.

### Generation-instance join

generation_id alone is not sufficient because the same deterministic
generation_id value may reappear across lifecycle resets. The bridge uses:

    generation_instance_id =
      hash(opportunity_id + generation_id + generation_started_at)

For the first proven generation instance, an early evidence episode may precede
generation start by at most six hours or overlap/follow the generation.

After a bridge episode has already been bound to one generation instance, a
different generation instance under the same opportunity is not allowed to
inherit the old evidence merely because opportunity_id or generation_id looks
compatible. The new generation binds only after the same evidence episode has
a causal source event at-or-after the new generation started_at.

This produces:

    NEW_GENERATION_REQUIRES_POST_START_EVIDENCE

until fresh post-start evidence exists.

### Qualification and plan join

Qualification and Canonical BS plan rows are joined only by the exact tuple:

    opportunity_id
    + generation_id (nullable only when the canonical current row is nullable)
    + symbol

Symbol-only plan/READY lookup is forbidden.

The bridge may expose current BS facts such as:

    current_bs_status
    current_blocker
    current_blockers
    current_plan_available
    current_ready

but these are read-only mirrors of current canonical sources. External or
internal Sonar evidence cannot manufacture entry geometry, a plan, READY,
PAPER, Telegram, BE, or LIVE state.

### Identity changes

If the current canonical opportunity identity changes, the old bridge binding
is not silently reused. A bounded binding-history record preserves the prior
relationship, with a maximum of four historical bindings per early-evidence
episode.

A new opportunity_id is exposed only if the new relationship independently
passes the current causal join rules.

### Point-in-time safety

SEB-2 additionally enforces:

    external observed_at <= bridge observed_at
    external fetched_at  <= bridge observed_at
    current source evaluated_at <= bridge observed_at

and declares:

    symbol_only_join = false
    future_source_read = false
    outcome_source_read = false

No TP, MFE/MAE, later lifecycle result, or outcome label participates in the
join.

Authority remains unchanged:

    decision_authority = NONE
    execution_effect = NONE
    automatic_promotion = false
    changes_admission = false
    changes_score = false
    ready_mutation = false
    paper_mutation = false
    telegram_mutation = false
    be_mutation = false
    live_order_change = false

SEB-2 does not yet admit early evidence into the Trade Decision Board and does
not modify Candidate Detail. Those remain SEB-3 and SEB-4.


## Trade Decision Board Early Evidence Bridge — SEB-3 — 2026-10-01

SEB-3 adds `early_evidence_candidates` to the existing web presentation
snapshot as a **non-authoritative attention source**.

The source is optional and fail-open. Canonical BS, Rotation Candidates,
Canonical READY, PAPER and OPEN-position presentation must continue when the
Early Evidence source is missing, stale, malformed, or violates its authority
contract.

Source:

```text
SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1
schema_version = 1.1.0
```

Required source authority:

```text
decision_authority = NONE
execution_effect = NONE
automatic_promotion = false
changes_admission = false
changes_score = false
ready_mutation = false
paper_mutation = false
telegram_mutation = false
be_mutation = false
live_order_change = false
```

The adapter must not infer missing authority flags.

### SEB-3 compact attention row

The presentation adapter may expose a bounded compact row containing:

```text
symbol
episode_id

external_first_seen_at
external_last_seen_at
external_peak_at
external_event_count
external_persistence
external_peak_*
external_current_state

internal_peak_state
freshness_state
evidence_age_sec

current_opportunity_id
current_generation_id
current_generation_instance_id
current_bs_present
current_bs_joined
current_bs_status
current_blocker
current_blockers
current_plan_available
current_ready
join_relation
generation_binding_status

attention_scope
standalone_attention_eligible
attention_only
early_evidence_rank
```

The adapter may retain at most one compact Early Evidence row per symbol for the
Trade Decision Board source.

Selection semantics:

```text
if exactly one current canonical opportunity identity is causally joined:
    choose earliest retained external episode for that current opportunity
    so first detection/persistence remains visible

else:
    only a FRESH external-only episode may be selected
    choose latest fresh episode

if current opportunity identities are ambiguous:
    do not collapse them by symbol into one canonical identity
```

### Historical early evidence with current BS

A retained external episode may be stale as an external alert and still be
presented as **historical early evidence context** when SEB-2 proves that it is
causally joined to the current canonical opportunity.

This is expressed as:

```text
attention_scope = CURRENT_BS_CONTEXT
standalone_attention_eligible = true
```

This does not make the historical event fresh and does not change the current
BS gate.

A stale external-only row without a causal current-BS join is not eligible for
standalone Board admission.

### External-only Board contract

A valid fresh external-only row may originate a Trade Decision Board attention
row with:

```text
kind = EARLY_EVIDENCE
mode = FAST
potential = EARLY EVIDENCE
expected_start = WAIT BS

persistent episode:
    status = WATCH

single non-persistent episode:
    status = DETECTED

action filter = WATCH
next = WAIT CURRENT BS QUALIFICATION
```

External-only evidence is prohibited from producing:

```text
NEAR ENTRY
ENTRY NOW
READY
PAPER
Telegram signal
BE
LIVE order
```

Even if an Early Evidence payload contains mirrored
`current_plan_available/current_ready` fields, those fields are not entry
authority for a standalone Early Evidence Board row.

### Current candidate annotation

If a symbol already exists in the canonical Rotation/BS candidate source, Early
Evidence does not create a duplicate Board row.

It may annotate the existing current candidate with compact tokens such as:

```text
EXT↑
PERSIST✓
```

The existing candidate continues to use the existing current-BS presentation
rules for WATCH / NEAR / WAIT / EXTENDED / INVALID.

### ENTRY NOW authority

`ENTRY NOW` remains unchanged:

```text
current real row from ready_pending_positions
AND
position_state = READY
AND
planHasValidGeometry(plan) = true
```

Early Evidence is not consulted by `decisionActionForReady`.

### OPEN / Rotation boundary

Current OPEN positions remain rotation context only.

An Early Evidence row for a symbol already OPEN does not originate a standalone
Board row.

### Ranking boundary

Within the same action bucket, current canonical candidate evidence ranks ahead
of an Early Evidence-only row.

Early Evidence does not change canonical candidate score, Rotation source order,
admission, lane, strategy/profile, or plan geometry.

### Candidate Detail boundary

SEB-3 does not join Early Evidence into Candidate Detail.

Early Evidence-only rows are deliberately non-clickable into Candidate Detail
until SEB-4 implements that explanation surface.

### Root UI boundary

SEB-3 reuses the existing Trade Decision Board. It does not add another root
table.

The compact root payload may include:

```text
early_evidence_candidates
```

but must not restore `active_signals` as Trade Decision Board entry authority.

### Failure behavior

```text
Early Evidence missing/stale/unsafe
-> early_evidence_candidates = []
-> explicit source error in presentation metadata
-> canonical Board sources continue

external-only stale
-> suppressed from standalone Board admission

current-BS causal historical evidence
-> may remain visible as historical attention context
-> freshness label remains unchanged

unsafe authority flags
-> source suppressed
-> canonical Board continues
```

No trading threshold, anti-chase rule, canonical gate, READY authority, PAPER
lifecycle, Telegram delivery, BE behavior, or LIVE order behavior changes in
SEB-3.


## Candidate Detail Early Evidence Explainability — SEB-4 — 2026-10-01

SEB-4 extends Candidate Detail with the bounded Early Evidence source selected
by the SEB-3 presentation adapter.

This stage is **explanation-only**. It does not add a decision engine and does
not change canonical BS, READY, PAPER, Telegram, BE or LIVE authority.

### Source and identity

Candidate Detail consumes only the already-bounded:

```text
early_evidence_candidates
```

selected from:

```text
SPOT_V4_EARLY_EVIDENCE_BRIDGE_V1@1.1.0
```

The Candidate Detail selection identity is extended with:

```text
episode_id
```

in addition to any available:

```text
opportunity_id
generation_id
signal_id
plan_hash
```

An Early Evidence-only row must not be reselected or deep-loaded by symbol
alone when an episode identity is available.

### Required Candidate Detail answers

When Early Evidence exists, the basic Candidate Detail must be able to expose:

```text
External Detected
External First Seen
External Peak
External Persistence
External Freshness

Internal Detected
Internal First Seen
Internal Peak
Internal Current

Current BS Candidate
Current Gate

Entry Now
Status
Main Reason
Next Condition
```

The lazy Detection Evidence view may additionally expose:

```text
external source-observed first / last
external runtime first-ingested
external peak metrics
event count / multi-hit state
internal bridge-first-seen
current BS causal join
current blocker
current plan / READY mirror state
```

No raw external event history is added to the Live root.

### Internal first-seen causality rule

The bridge may expose:

```text
internal_first_seen_at = null
internal_first_seen_status = NOT_AVAILABLE_CAUSALLY
```

Candidate Detail must preserve that exact meaning.

It must display the timestamp only when `internal_first_seen_at` exists.
Otherwise it must display the explicit unavailable status. It must not infer,
backfill, estimate, or substitute:

- bridge first-seen;
- latest internal snapshot time;
- peak time;
- current Sonar time;
- current BS time.

`internal_bridge_first_seen_at` remains a distinct bridge-observation clock.

### Early-only Board row click behavior

A valid SEB-3 `EARLY_EVIDENCE` Board row may now open Candidate Detail.

The row remains:

```text
attention_only = true
decision_authority = NONE
execution_effect = NONE
```

Clickability changes explanation access only. It does not upgrade the row's
action bucket.

### Actionability authority

Candidate Detail may display `ENTRY NOW` only when the existing presentation
source contains an exact current real canonical plan satisfying:

```text
position_state = READY
AND
current identity exists
AND
entry_reference > 0
AND
invalid_below > 0
AND
at least one valid target
```

A mirrored bridge state such as:

```text
current_bs_status = CANONICAL_READY
current_plan_available = true
current_ready = true
```

is not sufficient by itself.

If Early Evidence mirrors READY/plan availability but
`ready_pending_positions` does not contain the exact current plan geometry,
Candidate Detail must remain:

```text
Entry Now = NO
Status = READY MIRROR · PLAN GEOMETRY NOT AVAILABLE
```

and explain that exact current real READY geometry is required.

This prevents a read-only evidence mirror from becoming execution authority.

### External-only behavior

For Early Evidence without current BS:

```text
Entry Now = NO
Main Reason = WAIT CURRENT BS QUALIFICATION
```

For a causally joined current BS row with a blocker:

```text
Entry Now = NO
Main Reason = Current BS blocker · <blocker>
Next Condition = resolve/revalidate current BS blocker
```

External evidence cannot create:

```text
NEAR ENTRY
ENTRY NOW
READY
PAPER
Telegram signal
BE
LIVE order
entry geometry
invalidation geometry
target geometry
```

### Peak/current separation

Candidate Detail must keep Early Evidence peak and current state separate.

A current `EXTENDED`, `WATCH`, `NORMAL` or other later state must not erase
an earlier retained external or internal peak state.

Conversely, an earlier strong peak must not be displayed as if it were the
current state.

### Lazy deep-detail boundary

The existing `/api/v2/candidate-detail/{symbol}` endpoint remains lazy.

Candidate selection itself does not automatically fetch deep Detection /
Structure / Extended Target payloads. A deep request occurs only when the
operator explicitly chooses one of the existing deep-detail actions.

The endpoint may reuse the bounded selected Early Evidence row but must not
re-read raw Telegram history or add browser external-source connections.

### Failure behavior

If Early Evidence is missing:

```text
Candidate Detail continues from existing Rotation / Sonar / READY sources
Early Evidence fields are absent / NO
canonical actionability remains unchanged
```

If an Early Evidence episode disappears or its identity changes after
selection, the selected external row fails identity reconciliation rather than
silently rebinding by symbol.

No threshold, score, lane, strategy/profile, anti-chase, qualification,
canonical READY, PAPER lifecycle, Telegram delivery, BE or LIVE-order semantics
change in SEB-4.


---

## Canonical READY vs consumer-active READY terminology — SEB-5 clarification — 2026-10-02

The following states are distinct and must not be collapsed by presentation or
research adapters.

### Canonical BS READY

```text
SPOT_V4_CANONICAL_BS_PLAN_READY_V1
plan_status=CANONICAL_READY
canonical_ready=true
```

Meaning: BS has produced an immutable canonical plan for the exact current
opportunity/generation identity.

This state alone is not execution or presentation entry authority.

### PAPER-active READY

```text
persisted canonical Signal Dev PAPER row
position_state=READY
```

Meaning: the downstream PAPER consumer has admitted and persisted the exact
plan and its economic lifecycle is currently READY.

The Live presentation's `ready_pending_positions` is derived from this
consumer-active state, not directly from the canonical READY feed.

Therefore:

```text
canonical_ready=true
does not imply
ready_pending_positions contains the symbol
```

A canonical READY plan may be absent from `ready_pending_positions` because:

```text
PAPER admission was suppressed
PAPER lifecycle is already OPEN
PAPER lifecycle is terminal
exact consumer identity is absent/stale
```

Candidate Detail must never turn a canonical READY mirror into `ENTRY NOW`
without the existing exact current real PAPER-active READY row and valid
geometry.

For explainability, future presentation work may expose exact downstream
consumer status/reason codes, but such fields remain read-only and have:

```text
decision_authority=NONE
execution_effect=NONE
```


---

## Consumer-State Explanation Contract V1 — SEB-5R — 2026-10-02

Presentation-only model:

```text
SPOT_V4_CONSUMER_STATE_EXPLANATION_V1@1.0.0
```

### Exact identity

A PAPER admission/lifecycle/pending row may describe a current canonical
opportunity only when all fields match:

```text
signal_id
opportunity_id
generation_id
symbol
```

Symbol-only, signal-only, or mixed-generation joins are forbidden.

### Source snapshot parity

Consumer explanation reads:

```text
SPOT_V4_FAST_ADMISSION_LIFECYCLE_V1
SPOT_V4_FAST_READY_PENDING_DECISION_V1
```

only when their `evaluated_at` equals the canonical PAPER
`latest_status.json.evaluated_at` used by the presentation snapshot.

A missing/mismatched optional explanation source is fail-open for presentation
explanation only. It cannot modify BS or PAPER.

### Canonical geometry availability

```text
canonical_plan_geometry_available
```

is an informational boolean proving that canonical BS owns positive entry,
structural invalidation and target geometry.

It is explicitly **not** an actionable plan path.

```text
canonical_plan_geometry_available=true
!=
ENTRY NOW
```

ENTRY authority remains:

```text
exact current real ready_pending_positions row
+ position_state=READY
+ valid active geometry
```

### Consumer states

Supported explanation states include:

```text
NOT_APPLICABLE_CURRENT_BS_NOT_READY
SUPPRESSED
PENDING_DECISION
ADMITTED
NOT_PAPER_ACTIVE
```

and actionability classifications include:

```text
CURRENT_BS_NOT_CANONICAL_READY
PAPER_ADMISSION_SUPPRESSED
PAPER_PENDING_DECISION
PAPER_READY
PAPER_OPEN
PAPER_TERMINAL
PAPER_ACTIVE_OBSERVATION
CANONICAL_READY_NOT_PAPER_ACTIVE
```

All fields are read-only:

```text
decision_authority=NONE
execution_effect=NONE
presentation_only=true
```

No canonical READY, PAPER, Telegram, BE, or LIVE semantics change.


---

## Early Evidence Forward Validation Contract V1 — SEB-6 — 2026-10-02

Model:

```text
SPOT_V4_EARLY_EVIDENCE_FORWARD_VALIDATION_V1@1.0.0
```

Authority:

```text
decision_authority=NONE
execution_effect=NONE
automatic_promotion=false
changes_admission=false
changes_score=false
ready_mutation=false
paper_mutation=false
telegram_mutation=false
be_mutation=false
live_order_change=false
```

### Cohort registration

The first production run creates an immutable:

```text
activation_watermark
```

Only episodes satisfying:

```text
external_first_seen_at >= activation_watermark
```

may enter the forward cohort.

Historical pre-watermark episodes are not reconstructed as forward evidence.

### Identity

Forward registration identity:

```text
episode_id + symbol
```

Same-symbol later episodes remain distinct.

### Anchor

Outcome geometry uses:

```text
episode_identity.anchor_source_event_id
→ exact persisted external event
→ event.price
```

No current-price or later-price anchor synthesis is allowed.

### Outcome observation

Forward price observation source:

```text
SPOT_V4_MICRO_SONAR_OBSERVER_V1
```

The current frozen reporting horizons are:

```text
+4% within 2h
+4% within 6h
+8% within 6h
```

False attention for this cohort is:

```text
resolved_6h=true
AND
detected_then_plus4_6h=false
```

### Review governance

```text
MIN_REVIEW_RESOLVED_6H=30
no_threshold_tuning_same_cohort=true
automatic_promotion=false
```

Before sample sufficiency:

```text
KEEP_SHADOW / WAIT_FORWARD_SAMPLE
```

At sample sufficiency the software still does not promote. It changes only to a
manual review-ready state.

Potential manual verdicts remain:

```text
KEEP_SHADOW
REPAIR
PROMOTE_PRESENTATION_ONLY
RETIRE
```

### Runtime ownership

No dedicated scheduler is introduced.

After production activation, the existing external-intelligence cycle invokes:

```text
Early Evidence bridge
→ only on PASS
→ Early Evidence forward validator
```

An upstream bridge failure causes:

```text
SKIP_UPSTREAM_BRIDGE_NOT_PASS
```

and cannot affect BS/PAPER execution.

---

## Sonar→BS Conversion Attribution Contract V1 — P1.5 — 2026-10-02

Model:

```text
SPOT_V4_SONAR_BS_CONVERSION_ATTRIBUTION_V1@1.0.0
```

Authority:

```text
decision_authority=NONE
execution_effect=NONE
automatic_promotion=false
market_request=false
changes_sonar_threshold=false
changes_admission=false
changes_strategy=false
changes_entry=false
changes_qualification=false
ready_mutation=false
paper_mutation=false
telegram_mutation=false
be_mutation=false
live_order_change=false
```

### Forward-only bounded cohort

The first production run freezes a P1.5 activation watermark. Historical episodes are not backfilled.

Registration requires:

```text
bridge_first_seen_at >= activation_watermark
AND
causal internal Sonar stage in {BUILDING, ARMED, IGNITION, EARLY_ARMED}
```

V1 cohort bounds:

```text
MAX_COHORT_SIZE=60
MIN_REVIEW_RESOLVED_6H=30
```

At the review gate the model becomes manual-review ready only. It cannot promote or mutate canonical behavior.

### Identity contract

Episode registration identity:

```text
episode_id + symbol
```

Every downstream BS chain is attributed only through:

```text
symbol + opportunity_id + generation_id
```

Opportunity-only states may be observed before a generation exists, but Entry / Qualification / READY attribution requires the exact generation identity. Symbol-only downstream joins are forbidden.

### Outcome contract

P1.5 does not create a price collector.

It copies outcome fields only from the exact existing:

```text
SPOT_V4_EARLY_EVIDENCE_FORWARD_VALIDATION_V1 registration
```

using the same `episode_id + symbol` identity.

Outcome reference remains:

```text
SEB_EXTERNAL_EPISODE_ANCHOR
```

so +4/+8/MFE/MAE attribution cannot be silently relabeled as a Sonar-stage price anchor.

### Consumer attribution

Canonical READY is bound by exact symbol/opportunity/generation. Signal Dev PAPER admission or suppression is then joined by canonical `signal_id`; admitted PAPER rows must also match exact identity fields when they are present.

Canonical READY and PAPER-active READY remain distinct states.

### Resolution semantics

`resolved_6h_attribution_state` freezes the furthest exact conversion stage observed when the existing SEB row first resolves 6h. Later conversion may advance current observability but cannot rewrite that frozen 6h attribution.

### Runtime ownership

No dedicated scheduler is introduced.

The existing External Intelligence sidecar chain becomes:

```text
Early Evidence bridge
→ PASS
Early Evidence forward validation
→ PASS
Sonar→BS conversion attribution
```

Any P1.5 failure is fail-open to the parent research sidecar and has no BS/PAPER execution effect.


---

## Account Intelligence Current NAV Contract V1.1 — P6 A2 — 2026-10-02

Canonical model:

```text
SPOT_V4_BINANCE_ACCOUNT_CURRENT_SNAPSHOT_V1@1.1.0
```

Authority:

```text
decision_authority = NONE
execution_effect = NONE
ORDER_CREATE = FORBIDDEN
ORDER_CANCEL = FORBIDDEN
TRANSFER = FORBIDDEN
WITHDRAW = FORBIDDEN
history_ingestion_enabled = false
```

### Read-only source order

Each live A2 snapshot must:

```text
1. re-check strict API-key permissions
2. read current Spot account balances
3. read current Simple Earn Flexible positions
4. read public Spot market prices
5. reconcile and value current economic holdings
```

The authoritative current-balance sources are:

```text
GET /api/v3/account
GET /sapi/v1/simple-earn/flexible/position
GET /api/v3/ticker/price
```

No subscribe, redeem, order, cancel, transfer, withdrawal or historical-ledger
mutation is part of A2.

### LD receipt reconciliation

An `LD*` account row must never be valued by blindly removing the `LD`
prefix.

It may be classified as:

```text
SIMPLE_EARN_FLEXIBLE_RECEIPT
```

only when all are true:

```text
the LD row has no actual Spot USDT/BTC market mark
AND
underlying = asset without the leading LD prefix
AND
that underlying asset exists in the current official Simple Earn Flexible
Position response
```

When classified as a receipt:

```text
receipt quantity is retained for reconciliation
receipt is excluded from Spot economic NAV
the Simple Earn underlying totalAmount is the economic quantity valued
```

This prevents double-counting.

If the underlying official Simple Earn position is absent, the LD row remains
unvalued and the snapshot remains PARTIAL. Prefix shape alone is insufficient.

A real Spot asset whose ticker happens to begin with `LD` remains a normal
Spot asset when a valid market mark exists.

### Current value scopes

The following values are distinct:

```text
available_cash_usdt
= free tradeable Spot USDT only

spot_nav_usdt
= current economic Spot balances
  excluding reconciled Simple Earn receipt rows

flexible_earn_nav_usdt
= current marked Simple Earn Flexible underlying positions

account_nav_usdt
= spot_nav_usdt + flexible_earn_nav_usdt
```

Simple Earn holdings are not tradeable Spot cash merely because they contribute
to account NAV.

### Completeness

```text
PASS
only when every economic Spot balance and every Flexible Earn underlying
position has a valid valuation path

otherwise
PARTIAL
```

An incomplete snapshot must never be presented as complete account NAV.

No Account Intelligence result may alter BS qualification, READY, PAPER,
Telegram, BE, or LIVE execution.


---

## Account Intelligence Cashflow Ledger Contract V1 — P6 A3.1 — 2026-10-03

Model:

SPOT_V4_BINANCE_ACCOUNT_CASHFLOW_LEDGER_V1@1.0.0

Authority:

decision_authority = NONE
execution_effect = NONE
ORDER_CREATE = FORBIDDEN
ORDER_CANCEL = FORBIDDEN
TRANSFER_CREATE = FORBIDDEN
WITHDRAW_CREATE = FORBIDDEN
trade_history_ingestion_enabled = false

A3.1 sources are signed read-only Binance USER_DATA GET endpoints:

GET /sapi/v1/capital/deposit/hisrec
GET /sapi/v1/capital/withdraw/history
GET /sapi/v1/asset/transfer

Every run must first re-check:

GET /sapi/v1/account/apiRestrictions

and fail before history reads if strict read-only permission no longer passes.

Event identity:

DEPOSIT:<deposit id>
WITHDRAWAL:<withdrawal id>
INTERNAL_TRANSFER:<tranId>:<transfer type>

Same-id same-content events dedupe idempotently.
Same-id conflicting content fails closed.

Accounting classification:

deposit/withdrawal = EXTERNAL flow
Spot-adjacent wallet transfer = INTERNAL flow

Internal transfers must never be counted as external deposits/withdrawals or
trading PnL.

Timestamp policy:

- Binance epoch-ms source time may be normalized to UTC and WIB.
- withdrawal string time must remain timezone-unresolved until a verified
  source timezone rule is frozen.
- no inferred timezone is permitted.

Privacy:

account event amounts/assets/ids remain in protected runtime artifacts and are
not Git documentation content.

A3.1 does not authorize trade/fill history backfill. Binance Spot fills remain
A3.2 and require a bounded per-symbol discovery strategy.


## Weekly Macro M9B source packet — Data Contracts 2.6.5

Model:

~~~text
SPOT_V4_MACRO_WEEKLY_SOURCE_PACKET_V1@1.0.0
~~~

Role: source evidence only, not Weekly Macro reasoning output and not M1.

Contracts:
- exact seven-day WIB target week;
- causal UTC source cutoff;
- future source timestamps rejected;
- calendar consensus requires provider provenance and consensus_as_of;
- calendar actual fields forbidden;
- cross-market available rows require value/as_of/fetched_at/reference;
- delayed data stays delayed;
- stale data stays stale;
- source errors remain visible;
- reasoning-only outputs stay null / REQUIRES_REASONING;
- BTC source is SOP_ANALYSIS_DATA_PACKET_V2;
- no second Binance full-market collector.

Persistence under automation/source_packets is immutable evidence only and has
no M1-M8 or trading authority.


## Weekly Macro M9C reasoning bridge — Data Contracts 2.6.6

Models:

~~~text
SPOT_V4_MACRO_REASONING_REQUEST_V1@1.0.0
SPOT_V4_MACRO_REASONING_RESULT_V1@1.0.0
SPOT_V4_MACRO_BASELINE_CANDIDATE_V1@1.0.0
~~~

Request/result contracts bind exact M9B input-packet hash, source-manifest
hash, source cutoff, target week and required output schema.

Results also bind provider/provider-run identity, timing, output-payload hash
and reasoning provenance.

M9C rejects future/late evidence and fabricated source/event provenance before
running existing M1 deterministic validation.

Provider retries use distinct immutable result identities. Baseline candidates
remain immutable and NOT_PUBLISHED.

No M1 active pointer is part of this contract.


## Weekly Macro M9D activation contracts — Data Contracts 2.6.7

M9D adds:
- SPOT_V4_MACRO_M9D_CANARY_AUTHORIZATION_V1;
- SPOT_V4_MACRO_ACTIVATION_RECEIPT_V1;
- SPOT_V4_MACRO_ACTIVATION_VERIFICATION_V1;
- SPOT_V4_MACRO_M9D_CANARY_VERIFIED_V1;
- SPOT_V4_MACRO_ACTIVATION_ROLLBACK_V1.

Activation receipts bind candidate_id, baseline_id and exact baseline hash.
Verification binds the post-activation natural UMC snapshot and M4 macro
context identity.

Canary authorization is immutable per candidate. Broad auto-publish remains
locked until a verified canary marker exists.

Rollback mutates only the active/latest pointers required to restore the prior
state; immutable historical baseline/audit artifacts are retained.


## M9E automatic M2 dispatcher contract — v2.6.8

Internal automation adds SPOT_V4_MACRO_M9E_EVENT_DISPATCH_V1. Due jobs bind
frozen baseline week/event identity, checkpoint T0, exact UTC due time and an
OFFICIAL_ACTUAL source requirement. M9E output remains the existing
SPOT_V4_MACRO_EVENT_STATE_V1; no M2 schema fork is introduced.


## 2026-10-06 — S2 lane-aware invalidation data contract

Behavioral contract versions for the P0 S2 repair are: Entry Policy `SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1@1.1.0`; Qualification `SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1@1.3.0`; Target/Exit `SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1@1.3.0`; Canonical READY assembler `SPOT_V4_CANONICAL_BS_PLAN_READY_V1@2.2.0`.

Phase 5 exposes `invalidation_candidates[]` with scope, timeframe, anchor, provenance, causal-boundary verification and stop-widening prohibition. Phase 6 adds `selected_structural_risk_pct` plus `invalidation_selection` fields for policy id, Lane, execution timeframe, legal structural timeframes, available candidates, selected timeframe/scope/provenance, fallback state, fail-closed state and selection authority.

The structural stop may not be reconstructed from symbol-only data, future outcomes, execution fill, research Strategy/Profile, or a lower timeframe that is illegal for the Canonical Lane.


## 2026-10-06 — S3 support-safe stop data contract

Schema changes: `SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1@1.1.0`, `SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1@1.1.0`, `SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1@1.2.0`, and `SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1@1.4.0`.

Generation-birth S/R evidence includes `policy`, `market_data_as_of`, `causal_boundary_verified`, `nearest_support`, `nearest_resistance`, `structural_invalid_long`, `structural_invalid_short`, and the corresponding ATR-derived invalidation buffers.

Qualification extends `invalidation_selection` with `support_safety_policy`, `support_geometry_available`, `support_geometry_causal`, `support_safe_reselection`, `support_safe_status`, `structural_zone`, `required_structural_price`, and `original_selected_price` when applicable.


## 2026-10-06 — S4 active-resistance data contract

Schema changes: `SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1@1.2.0`, `SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1@1.2.0`, `SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1@1.3.0`, and `SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1@1.5.0`.

Phase 3 S/R geometry now exposes `inside_active_resistance`, `nearest_resistance_room_pct`, and `resistance_entry_gate`. The gate records state, pass/fail, nearest resistance, role-reversal status, accepted-breakout/reclaim status, acceptance mode, and causal room.

Phase 4 carries the latest current S/R snapshot independently from the generation-birth frozen stop geometry. Phase 5 exports it as `entry_support_resistance_geometry`. Phase 6 exposes the final `active_resistance_gate` used for admission.


## 2026-10-06 — S5 execution-readiness data contract

Module schema versions: `SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1@1.3.0`, `SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1@1.3.0`, `SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1@1.4.0`, `SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1@1.6.0`, and `SPOT_V4_CANONICAL_BS_PLAN_READY_V1@2.3.0`.

Phase 3 exposes `execution_readiness` with causal status, state, mode, 15M/5M latest structure labels, last structure-event directions, EMA13 acceptance fields, micro-high reclaim state, resistance-breakout acceptance, and explicit `uses_flow_or_momentum_inputs=false`.

Phase 4 carries this as current execution evidence; Phase 5 exports `entry_execution_readiness`; Phase 6 writes `execution_readiness_gate`; Phase 8 stores the accepted gate and execution mode in the immutable READY plan.


## 2026-10-06 — S6 momentum/flow data contract

Schema versions: `SPOT_V4_CAUSAL_MARKET_CONTEXT_V1@1.2.0`, `SPOT_V4_UNIFIED_MARKET_CONTEXT_V1@1.6.0`, `SPOT_V4_UNIFIED_INVALIDATION_RESEARCH_V1@1.4.0`, `SPOT_V4_UNIFIED_GENERATION_REQUALIFICATION_V1@1.4.0`, `SPOT_V4_FINAL_ENTRY_POLICY_RESEARCH_V1@1.5.0`, `SPOT_V4_FINAL_QUALIFICATION_RESEARCH_V1@1.7.0`, and `SPOT_V4_CANONICAL_BS_PLAN_READY_V1@2.4.0`.

Phase 2 relative-strength evidence adds current/prior coin-minus-BTC 15M/1H values and `rs_slope_15m_pp` / `rs_slope_1h_pp` using already-fetched candles.

Phase 3 `momentum_flow_guard` contains closed-candle 5M/15M RSI/MACD telemetry, spot-flow evidence (`rvol_1h_vs_prior3h`, `taker_buy_ratio_1h`, last-three-bar taker persistence), RS slope inputs, classification flags, state, and an explicit `uses_oi_or_funding_as_hard_gate=false` marker.

Phase 4 carries it as current evidence, Phase 5 exports `entry_momentum_flow_guard`, Phase 6 writes `momentum_flow_gate`, and Phase 8 stores the accepted gate in the immutable plan.


## MEDIUM/SWING canonical admission identity — PR #916 S4

The Phase-7/Phase-8 MEDIUM/SWING admission join is exact and may not fall back
to symbol-only matching.

Required identity:

~~~text
opportunity_id
generation_id
market_context_id
lane
parent_thesis_id
lane_entry_timing_id
~~~

Producer contracts:

~~~text
Parent Thesis:
  decision_authority = CANONICAL_MEDIUM_SWING_PARENT_THESIS
  canonical_dependency = MEDIUM_SWING_PARENT_THESIS
  canonical_consumer_gate = PHASE7_PHASE8_CANONICAL_ADMISSION
  shadow_only = false

Lane Entry Timing:
  decision_authority = CANONICAL_MEDIUM_SWING_LANE_ENTRY_TIMING
  canonical_dependency = MEDIUM_SWING_LANE_ENTRY_TIMING
  canonical_consumer_gate = PHASE7_PHASE8_CANONICAL_ADMISSION
  shadow_only = false
~~~

Missing, stale, future, duplicate, mismatched, or noncanonical producer state
cannot authorize MEDIUM/SWING plan admission. FAST does not consume this
dependency.


## PR #916 S5 re-entry negative-control semantics

The MEDIUM/SWING admission contract applies independent defensive checks on
re-entry lineage.

Rejected parent/admission states include:

generation_id == execution_failed_generation_id
-> STALE_EXECUTION_GENERATION_REUSE_FORBIDDEN

fresh_generation_required = true
-> FRESH_GENERATION_REQUIRED_FOR_REENTRY

thesis_state = INVALID
or new_thesis_required = true
-> PARENT_THESIS_TERMINAL_NEW_THESIS_REQUIRED

A prior failed generation does not permanently block the surviving thesis. A
different exact fresh generation may be admitted when the Parent Thesis and Lane
Timing producers both revalidate it.

When Lane Timing is not open, the admission artifact preserves dependency_state
and dependency_reason_codes so controls such as WAIT_15M_RESET and
WAIT_5M_MICRO_EXECUTION remain auditable at the Phase-7/Phase-8 boundary instead
of collapsing into an unattributed generic wait.

## 2026-10-08 — Capital Rotation A3 multi-horizon RS telemetry

Schema versions: SPOT_V4_CAUSAL_MARKET_CONTEXT_V1@1.3.0,
SPOT_V4_UNIFIED_MARKET_CONTEXT_V1@1.7.0, and
SPOT_V4_CAPITAL_ROTATION_LIVE_CONTEXT_V1@1.2.0.

The existing causal market-context collector extends relative-strength
telemetry with 24H coin-minus-BTC RS and 4H RS slope. Existing RS 15M/1H/4H
and slope 15M/1H semantics are preserved.

The same Binance Spot kline collector is reused. The 15M request window is
widened from 60 to 120 closed bars; there is no additional endpoint or
per-symbol request family. Capital Rotation projects RS
15M/1H/4H/24H and slope 15M/1H/4H as research telemetry.

Existing Capital Rotation live_rs_score remains based on 1H RS only.
Missing values remain explicit null. No score-weight, threshold, state-gate,
READY, Paper, Telegram, BE, or live-order authority change is introduced.

## 2026-10-08 — Capital Rotation B1 research structure adapter

Research-only schema:
SPOT_V4_CAPITAL_ROTATION_STRUCTURE_ADAPTER_V1@1.0.0.

The adapter projects existing Fast Qualification and Unified Sonar evidence
into a stable Capital Rotation structure contract without becoming a new
structure owner.

Fields:

~~~text
trigger_type
trigger_price
trigger_distance_pct
breakout_detected
breakout_close_accepted
reclaim_detected
retest_detected
retest_held
failed_breakout
failed_reclaim
trigger_accepted
~~~

Source semantics remain explicit:

- 1H/15M/5M structure, breakout, reclaim and resistance evidence come from
  SPOT_V4_SONAR_FAST_QUALIFICATION_V1.
- failed_breakout comes only from explicit Unified Sonar FAILED_BREAKOUT decay
  evidence.
- S/R retest telemetry uses existing accepted-retest zone semantics.
- Exact trigger price/distance are not synthesized from current/decision
  price; absent source fields remain null.
- Trigger acceptance is fail-closed when required structure/failure evidence
  is unknown.

B1 has DECISION_AUTHORITY=NONE and is not consumed by Capital Rotation
scoring/state. B2 owns any later research activation.

## 2026-10-08 — Capital Rotation B2 structure activation

Schema versions:

~~~text
SPOT_V4_CAPITAL_ROTATION_STRUCTURE_ADAPTER_V1@1.0.0
SPOT_V4_CAPITAL_ROTATION_LIVE_CONTEXT_V1@1.3.0
SPOT_V4_CAPITAL_ROTATION_SCORING_V1@1.1.0
~~~

Capital Rotation research structure evidence is now sourced from the B1
structure adapter. The adapter is built from existing Fast Qualification and
explicit Unified Sonar failure evidence.

Live-context structure contract:

~~~text
structure_trigger_evidence
structure_source_status
structure_source_age_seconds
structure_trigger_score
trigger_accepted
~~~

Source-status semantics:

~~~text
AVAILABLE
MISSING
TIMESTAMP_INVALID
FUTURE_REJECTED
STALE_REJECTED
~~~

Score semantics are fail-closed:

~~~text
accepted structure      -> 100
failed breakout/reclaim -> 0 + penalty
not accepted            -> null
missing/stale/future    -> null
~~~

The previous Capital Rotation local heuristic based on Sonar breakout-hold,
Major-Mover state, or trigger proximity is not used as a fallback when the B1
adapter is active.

trigger_accepted is tri-state and null remains null through the scoring
snapshot. It is never promoted to true by coercion.

This research activation does not alter READY, Paper, Telegram, BE, or live
order authority.

## 2026-10-08 — Capital Rotation B3 room / resistance evidence

Schemas:

~~~text
SPOT_V4_CAPITAL_ROTATION_ROOM_ADAPTER_V1@1.0.0
SPOT_V4_CAPITAL_ROTATION_LIVE_CONTEXT_V1@1.4.0
SPOT_V4_CAPITAL_ROTATION_SCORING_V1@1.2.0
~~~

Capital Rotation room evidence is sourced from existing Spot Fast Qualification
and SNR output.

Room adapter contract:

~~~text
nearest_supply
major_htf_supply
room_pct
inside_active_resistance
resistance_gate_pass
resistance_authority_state
hard_block
open_room_no_active_resistance
target_feasibility_status
target_edge_pct
tp1_floor_pct
structural_risk_pct
room_distance_hard_gate
~~~

nearest_supply preserves the exact upstream nearest-resistance zone.
major_htf_supply may be populated only when that same zone is 4H-or-higher.
Missing HTF evidence remains null.

Live-context room source states:

~~~text
AVAILABLE
MISSING
TIMESTAMP_INVALID
FUTURE_REJECTED
STALE_REJECTED
~~~

The existing 900-second stale-live boundary is reused.

Capital Rotation does not fall back to Major-Mover room telemetry when B3 room
evidence is absent. The prior Major-Mover room path currently has no usable
room_pct coverage on the observed VPS snapshot and is explicitly marked not
used for room scoring.

Room remains context, not universal BUY authority. Mature active resistance can
lower the research score and emit the existing INSIDE_MAJOR_SUPPLY penalty, but
does not grant execution authority.

move_consumed_pct is not a room measurement. It remains owned by
SPOT_V4_CAPITAL_ROTATION_SECTOR_MAP_V1 and is exposed separately in the scored
candidate contract.

## 2026-10-08 — Capital Rotation B4 base / re-accumulation evidence

Schemas:

~~~text
SPOT_V4_CAPITAL_ROTATION_BASE_ADAPTER_V1@1.0.0
SPOT_V4_CAPITAL_ROTATION_LIVE_CONTEXT_V1@1.5.0
SPOT_V4_CAPITAL_ROTATION_SCORING_V1@1.3.0
~~~

Capital Rotation base evidence is sourced from existing Fast Qualification
support/retest and current structure evidence, with Unified Sonar providing
reacceleration/second-leg context.

Required output:

~~~text
base_type
base_timestamp
base_valid
reaccumulation_state
~~~

base_valid is tri-state:

~~~text
true  = accepted active/unmitigated support retest + 15M acceptance + micro HL
false = accepted retest exists but current structure explicitly fails
null  = no accepted retest / insufficient confirmation
~~~

base_timestamp is the upstream accepted-retest last_touch_at only. Missing
confirmation time remains null.

Source states:

~~~text
AVAILABLE
MISSING
TIMESTAMP_INVALID
FUTURE_REJECTED
STALE_REJECTED
~~~

The existing 900-second stale-live boundary is reused.

Reacceleration and second-leg evidence may classify reaccumulation_state but
cannot set base_valid=true without the structural base evidence.

Breakout origin is not promoted to a base by this contract.

The prior Major-Mover base field is not used as a fallback because current VPS
coverage is empty. Missing evidence stays explicit null.

Base/reaccumulation remains research context and cannot write READY, Paper,
Telegram, BE, or live orders.

## 2026-10-08 — PR #942 S5 Sonar-to-PAPER exact-lineage data contract

Schema versions introduced by the S5 candidate:

~~~text
SPOT_V4_FINAL_TARGET_EXIT_PLAN_RESEARCH_V1@1.5.0
SPOT_V4_CANONICAL_BS_PLAN_READY_V1@2.7.0
SPOT_V4_FAST_STRENGTH_FIRST_ADMISSION_V1@1.4.0
~~~

For a generation whose source is `SONAR_ACTIONABLE_CANONICAL_BRIDGE`, the
immutable Canonical READY plan adds `sonar_lineage`:

~~~text
generation_source
opportunity_id
generation_id
sonar_request_id
sonar_decision_id
fast_strength_episode_id
sonar_action
sonar_decision_at
sonar_evaluated_at
decision_authority = NONE
used_for_ready_decision = false
ready_binding_policy = EXACT_OPPORTUNITY_GENERATION_FAST_EPISODE_SONAR_DECISION_V1
~~~

FAST Strength-First admission exposes:

~~~text
source_generation_id
opportunity_id
canonical_ready_signal_id
canonical_plan_hash
admission_evaluated_at
lineage_source_decision_id
lineage_fast_strength_episode_id
lineage_match_mode
decision_lookup_mode
exact_lineage_binding
~~~

For Sonar-derived READY, symbol-only acceptance is forbidden. The current
symbol row is only a lookup candidate and must be validated against the frozen
episode lineage before PAPER can be admitted.

Valid match modes are:

~~~text
EXACT_DECISION
SAME_EPISODE_SUPERSEDING_DECISION
~~~

A strength-episode transition requires a fresh canonical generation/plan.
Missing current-strength evidence remains a current-evidence WAIT and is not
misclassified as proof that a new episode exists.

No realized outcome data participates in this binding. MEDIUM/SWING identity
contracts and Binance execution/filter authority are unchanged.

## 2026-10-08 — Major-Mover Context C1 derivatives admission

Schema:

~~~text
SPOT_V4_MAJOR_MOVER_CONTEXT_V1 1.0.0 -> 1.1.0
~~~

New admission metadata:

~~~text
selected_symbol_sources
derivatives_admission
  policy
  max_symbols
  capital_rotation_reserved_slots
  native_symbols
  capital_rotation_source_path
  capital_rotation_status
  capital_rotation_source_model
  capital_rotation_source_schema_version
  capital_rotation_source_evaluated_at
  capital_rotation_source_age_seconds
  capital_rotation_source_max_age_seconds
  capital_rotation_eligible_states
  capital_rotation_promoted_symbols
  full_universe_derivatives_scan
  prior_cycle_semantics
~~~

Capital Rotation input is research-only and prior-cycle by scheduler order.
Freshness states are AVAILABLE, MISSING, TIMESTAMP_INVALID, FUTURE_REJECTED,
and STALE_REJECTED.

The collector remains bounded to 6 symbols. Capital Rotation may reserve at most
3 slots; native Sonar/Micro selection retains the remaining budget. This
contract changes admission only, not OI scoring, funding/taker interpretation,
READY authority, BE, or execution.

## 2026-10-08 — Capital Rotation C2 OI evidence

Schemas:

~~~text
SPOT_V4_CAPITAL_ROTATION_OI_ADAPTER_V1@1.0.0
SPOT_V4_CAPITAL_ROTATION_LIVE_CONTEXT_V1@1.6.0
SPOT_V4_CAPITAL_ROTATION_SCORING_V1@1.3.0 unchanged
~~~

OI adapter input owner:

~~~text
SPOT_V4_MAJOR_MOVER_CONTEXT_V1
~~~

Required output:

~~~text
derivatives_availability
oi_delta_1h_pct
oi_delta_8h_pct
oi_delta_24h_pct
oi_since_base_pct
open_interest_value
oi_reservoir_raw
oi_impulse_raw
source_status
source_provenance
~~~

Semantic invariant:

~~~text
OI_RESERVOIR != OI_IMPULSE

oi_reservoir_raw
= weighted available OI 1H / 8H / 24H / since-base context

oi_impulse_raw
= OI 1H only
~~~

Futures-unavailable is explicit:

~~~text
source_status = UNAVAILABLE_FUTURES
OI values      = null
symbol remains eligible
~~~

No zero substitution is allowed.

Live-context freshness reuses the 900-second stale-live boundary. Missing,
invalid timestamp, future and stale sources remain null.

The active C2 path has no fallback to Major-Mover Precursor reservoir_flow,
which prevents duplicate OI source ownership.

## 2026-10-08 — Capital Rotation C3 flow persistence

Schemas:

~~~text
SPOT_V4_MAJOR_MOVER_CONTEXT_V1       1.1.0 -> 1.2.0
SPOT_V4_CAPITAL_ROTATION_FLOW_ADAPTER_V1@1.0.0
SPOT_V4_CAPITAL_ROTATION_LIVE_CONTEXT_V1 1.6.0 -> 1.7.0
SPOT_V4_CAPITAL_ROTATION_SCORING_V1  1.3.0 unchanged
~~~

Flow adapter contract:

~~~text
taker_ratio_latest
taker_ratio_previous
taker_ratio_persistence
taker_sequence_status
buy_flow_state
persistent_buy_confirmed

funding_rate_pct
funding_context

global_long_short_ratio
global_long_short_ratio_previous
global_long_short_ratio_delta

top_account_long_short_ratio
top_account_long_short_ratio_previous
top_account_long_short_ratio_delta

top_position_long_short_ratio
top_position_long_short_ratio_previous
top_position_long_short_ratio_delta
~~~

Persistent buy confirmation requires two consecutive valid 1H taker ratios above
1.0. A single latest buy-dominant print is not confirmation.

Source states:

~~~text
AVAILABLE
PARTIAL
UNAVAILABLE_FUTURES
MISSING
TIMESTAMP_INVALID
FUTURE_REJECTED
STALE_REJECTED
~~~

Capital Rotation immediate_buy_flow_score has one source owner in C3: the flow
adapter. Major-Mover Precursor and Unified Sonar are not score fallbacks.

Funding and long/short ratios are context-only in C3 and cannot write READY,
PAPER, Telegram, BE or live orders.

## 2026-10-08 — Capital Rotation D1 evidence coverage contract

Schemas:

~~~text
SPOT_V4_CAPITAL_ROTATION_SCORING_V1 1.3.0 -> 1.4.0
SPOT_V4_CAPITAL_ROTATION_SHADOW_V1  1.0.0 -> 1.1.0
~~~

Candidate fields:

~~~text
rotation_evidence_coverage
ignition_evidence_coverage
critical_evidence_flags

evidence_coverage_contract
  coverage_semantics
  state_gate_applied
~~~

Coverage semantics are canonical weighted availability:

~~~text
available component weight / total component weight
~~~

The values reuse the scoring engine's existing component_coverage and must equal:

~~~text
rotation_evidence_coverage
== rotation_components.component_coverage

ignition_evidence_coverage
== ignition_components.component_coverage
~~~

D1 does not change state classification:

~~~text
state_gate_applied = false
~~~

Critical flags are evidence observability. They do not themselves mutate
rotation_state in D1.

Missing evidence remains distinct from explicit negative evidence:

~~~text
STRUCTURE_TRIGGER_MISSING
!= STRUCTURE_TRIGGER_NOT_ACCEPTED

TRIGGER_ACCEPTANCE_UNKNOWN
!= trigger_accepted=false
~~~

D2/D3 may consume these fields as gate inputs in later bounded sessions, but
D1 itself has no READY, PAPER, Telegram, BE or live-order authority.

## 2026-10-08 — Capital Rotation D2 IGNITION_READY gate

Schemas:

~~~text
SPOT_V4_CAPITAL_ROTATION_SCORING_V1 1.4.0 -> 1.5.0
SPOT_V4_CAPITAL_ROTATION_SHADOW_V1  1.1.0 -> 1.2.0
~~~

New candidate contract:

~~~text
ignition_ready_gate
  passed: boolean
  reason: enum
  required_trigger_accepted: true
~~~

Allowed reasons:

~~~text
STRUCTURE_ACCEPTED
STRUCTURE_TRIGGER_NOT_ACCEPTED
STRUCTURE_TRIGGER_UNKNOWN
FAILED_BREAKOUT
FAILED_RECLAIM
~~~

Hard invariant:

~~~text
rotation_state == IGNITION_READY
→ trigger_accepted is True
→ ignition_ready_gate.passed is True
→ ignition_ready_gate.reason == STRUCTURE_ACCEPTED
~~~

False, unknown, or non-boolean trigger acceptance cannot satisfy the gate.

FAILED_BREAKOUT and FAILED_RECLAIM override an otherwise accepted trigger and
force:

~~~text
ROTATION_WATCH
WAIT_RECLAIM
~~~

D2 changes no score weight or score threshold. It hardens the already-existing
structure requirement and makes the gate reason observable.

## 2026-10-08 — Capital Rotation D3 HYPER_ARMED evidence gate

Schemas:

~~~text
SPOT_V4_CAPITAL_ROTATION_SCORING_V1 1.5.0 -> 1.6.0
SPOT_V4_CAPITAL_ROTATION_SHADOW_V1  1.2.0 -> 1.3.0
~~~

HYPER_ARMED invariant:

~~~text
rotation_state == HYPER_ARMED
→ ignition_evidence_coverage >= 0.60
→ LIVE_RS_MISSING not in critical_evidence_flags
~~~

If the raw score classifier produces HYPER_ARMED but this invariant fails:

~~~text
state_before_evidence_gate = HYPER_ARMED
rotation_state             = PRE_HYPER_WATCH
~~~

Candidate contract:

~~~text
hyper_armed_evidence_gate
  applied: boolean
  passed: boolean|null
  reasons: list[string]
  min_ignition_evidence_coverage: 0.60
  live_rs_required: true
  state_before_gate
  state_after_gate
  cap_state: PRE_HYPER_WATCH

state_before_evidence_gate
~~~

Allowed D3 gate reasons:

~~~text
IGNITION_EVIDENCE_COVERAGE_BELOW_MINIMUM
LIVE_RS_MISSING
~~~

The D1 marker now reflects active use:

~~~text
evidence_coverage_contract.state_gate_applied = true
~~~

D3 does not modify the D2 IGNITION_READY gate.

Score weights and numeric score thresholds remain unchanged. The gate controls
the confidence state assigned to an already-computed score, not the score
formula itself.

## 2026-10-08 — Capital Rotation E1 sector breadth 1H / 4H

Schemas:

~~~text
SPOT_V4_CAPITAL_ROTATION_SECTOR_MAP_V1 1.0.0 -> 1.1.0
SPOT_V4_CAPITAL_ROTATION_SHADOW_V1     1.3.0 -> 1.4.0
~~~

Short-horizon source contract:

~~~text
source = SPOT_V4_UNIFIED_MARKET_CONTEXT_V1
required:
  causal_boundary_verified == true
  future_source_read != true

values:
  coin_context.ret_1h_pct
  coin_context.ret_4h_pct
~~~

Sector output:

~~~text
breadth_positive_1h
breadth_positive_4h
sector_median_return_1h
sector_median_return_4h
observed_member_count_1h
observed_member_count_4h
short_horizon_coverage_1h
short_horizon_coverage_4h
short_horizon_used_for_sector_strength = false
~~~

Missing short-horizon evidence remains null / absent from the denominator; it is
never zero-filled.

E1 does not change sector_strength_score, state thresholds, D1-D3 gates, READY,
PAPER, Telegram, BE, or live-order authority.

## 2026-10-08 — Capital Rotation E2 24H/7D sector breadth

Schemas:
SPOT_V4_CAPITAL_ROTATION_SECTOR_MAP_V1 1.1.0 -> 1.2.0
SPOT_V4_CAPITAL_ROTATION_SHADOW_V1 1.4.0 -> 1.5.0
SPOT_V4_CAPITAL_ROTATION_DAILY_RETURN_CACHE_V1 new 1.0.0

Output: breadth_positive_24h/7d, sector_median_return_24h/7d,
observed_member_count_24h/7d, short_horizon_coverage_24h/7d.

24H: Unified Sonar rolling 24h ticker return; last_seen <= evaluation;
age <=900 seconds.
7D: archived normalized Spot D1 close-to-close seven-calendar-day return;
eight consecutive completed bars; latest close age <=36 hours.

Missing/stale/invalid/future evidence is null, not zero.
Horizon denominator includes only valid observed active PRIMARY members.
short_horizon_used_for_sector_strength=false. Research only, no BS/BE
authority, no order, READY/PAPER/Telegram, or live-order mutations.

## 2026-10-08 — Capital Rotation E3 sector excess vs BTC

Schemas:
SPOT_V4_CAPITAL_ROTATION_SECTOR_MAP_V1 1.2.0 -> 1.3.0
SPOT_V4_CAPITAL_ROTATION_SHADOW_V1 1.5.0 -> 1.6.0

Fields (percentage points):
sector_excess_vs_btc_1h
sector_excess_vs_btc_4h
sector_excess_vs_btc_24h
sector_excess_vs_btc_7d

Provenance:
excess_matched_member_count_1h/4h/24h/7d
excess_vs_btc_source_semantics
btc_anchor_24h_status / btc_anchor_7d_status
excess_used_for_sector_strength=false

1H/4H: median of paired UMC RS for causal same-cutoff coin/BTC
closed Spot candles; observed/market-data timestamps <= evaluation,
age <=900 seconds.
24H: observed rolling-24H Sonar coin returns minus BTC ticker return
from identical 24H source.
7D: observed 7D D1 cached return minus BTC closed-D1 cached return.
No BTC source => null. Stale BTC source => null.
Missing is not zero. No changed sector-strength score or state authority.

## 2026-10-08 — Capital Rotation E4 Alt-Universe/Breadth Velocity

SPOT_V4_CAPITAL_ROTATION_SECTOR_MAP_V1 schema 1.3.0 -> 1.4.0
SPOT_V4_CAPITAL_ROTATION_SHADOW_V1 schema 1.6.0 -> 1.7.0

Sector contract:
sector_excess_vs_alt_universe = {1h,4h,24h,7d}: number|null
alt_universe_matched_member_counts = {1h,4h,24h,7d}: int
breadth_velocity: number|null (percentage points)
breadth_velocity_member_count: int

Snapshot/UI provenance:
alt_universe_benchmark:
  eligible_active_primary_members: int
  self_inclusive: true
  per_horizon:
    1h/4h/24h/7d:
      median: number|null
      observed_member_count: int
      matching_cutoff_at: ISO8601|null
      coverage: ratio|null

breadth_velocity_semantics =
  PAIRED_MEMBER_POSITIVE_BREADTH_1H_MINUS_4H_PERCENTAGE_POINTS_NOT_TIME_DERIVATIVE
alt_universe_excess_used_for_sector_strength = false

1H/4H reuse paired UMC causal RS at same BTC closed-candle cutoff,
<=900s. 24H uses same-Sonar rolling ticker returns; 7D uses
same completed daily cache. Universe includes unique active PRIMARY
members excluding BTC and excluded/anchor-only symbols.

Unknown or stale remains null. No new scoring/trading authority.

## 2026-10-08 — Capital Rotation E5B small-N diagnostics

Sector Map 1.5.0, Shadow 1.8.0 (formerly 1.4.0 / 1.7.0).
Per-sector diagnostic fields: effective_observed_n (valid current 30D returns),
sample_coverage (valid / active configured, null when no active members),
small_n_confidence (NO_SAMPLE, LOW_N, PARTIAL_N, REFERENCE_MET),
shrinkage_reference (reference 8, current coverage factor, penalty exponents
breadth=2 and other=1, additional_shrinkage_applied=false), and
normalization_mode (E4_LEGACY_SCORE_UNCHANGED_E5B_OBSERVABILITY_ONLY).
These fields propagate through Shadow sector, UI sector_map, UI top_sectors,
and candidate sector metadata. sample_coverage differs from legacy
sector_coverage=min(N/8,1), and neither is source availability for 1H/4H/24H/7D.
Existing score formula, ranking/state, downstream and decision authority
remain unchanged. Full semantics and tests: docs/plans/SPOT_V4_CAPITAL_ROTATION_V2_E5B_SMALL_N_OBSERVABILITY_20261008.md.
