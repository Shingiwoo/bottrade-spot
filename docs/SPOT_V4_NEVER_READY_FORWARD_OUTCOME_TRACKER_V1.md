# Spot V4 Never-READY Forward Outcome Tracker V1

Status: research source only.

Opportunity identity is exactly symbol plus generation_id.
candidate_key is snapshot identity only.

Every opportunity remains registered even when complete geometry is not
yet available.

The first complete entry_reference, invalid_below and TP1 geometry is
frozen as the opportunity anchor.

An explicit cutover separates BOOTSTRAP_PRE_CUTOVER opportunities from
FORWARD_ELIGIBLE opportunities. Bootstrap observations must never be
presented as new forward calibration.

Observer runtime timestamps are excluded from immutable registration and
anchor records.

Only the existing local Spot V4 persistent frame cache may be read.

MARKET_FETCH=NO
FRAME_DELTA_FETCH=NO

The outcome evaluator uses Python datetime.timedelta for duration
arithmetic. pandas.Timedelta is intentionally not used because the
production pandas/NumPy environment treats generic Timedelta construction
as a DeprecationWarning under -W error.

First-touch ordering uses only closed 5-minute candles beginning from the
first complete five-minute candle at or after the anchor.

TP1 and invalid touched in one 5-minute candle is AMBIGUOUS.
Entry plus a terminal level in the same candle is also AMBIGUOUS.

First-touch terminal events are immutable.

Horizon outcome remains separate and measures MFE, MAE, +20%, +50% and
+100%.

Immutable finalized outcome is normalized exactly to horizon_end.
The moving current cache head is deliberately excluded from immutable
final evidence, preventing rerun collisions after the horizon has already
finished.

READY annotations use exact symbol plus generation_id identity from CQMI
V1.1 ready_links.

Never-READY outcome tracking does not reuse READY-only canonical
settlements.

PRODUCTION_MUTATION=NO
READY_MUTATION=NO
RANKING_MUTATION=NO
TELEGRAM_EFFECT=NONE
MI_MUTATION=NO
CANDIDATE_FREEZE_MUTATION=FORBIDDEN
OUTCOME_SELECTION_FEEDBACK=FORBIDDEN


## Late READY after horizon finalization

READY linkage is dynamic lifecycle metadata and is not embedded in the
immutable finalized market-outcome record.

The mutable current record may continue to expose:

ready_transition
ready_signal_id

from exact CQMI V1.1 symbol plus generation_id linkage.

The immutable finalized record instead contains the constant policy:

DYNAMIC_READY_LINK_EXCLUDED_FROM_IMMUTABLE_FINAL

This prevents a canonical READY transition that occurs after the horizon
has already finalized from changing finalized bytes or causing an
IMMUTABLE_COLLISION.

Finalized files therefore answer the fixed-horizon market-outcome
question only. READY lifecycle status remains independently observable
from CQMI ready_links and mutable current state.
