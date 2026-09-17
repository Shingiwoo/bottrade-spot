#!/usr/bin/env bash
set -euo pipefail

R=/home/coin_screener_v4_0_0_rc1_1
APP="$R/app"
PY="$R/.venv/bin/python"
export PYTHONPATH="$APP"

# Planner Refresh V1.2 remains the planner authority and keeps immutable plans.
"$PY" "$R/research/spot_v4_planner_evidence_refresh_v1_2/observer.py"

# Exact P3-bound FAST/MEDIUM timing refresh; SWING remains delegated.
"$PY" "$R/research/spot_v4_p3_p4_timing_refresh_v1/observer_v1_1.py" \
  --p3-latest "$R/research/spot_v4_causal_provenance_gate_v1/latest.json" \
  --signal-root "$R/research/spot_v4_native_signal_union_v1" \
  --output-root "$R/research/spot_v4_p3_p4_timing_refresh_v1"

# P4 Bridge V1.2 remains the validator/intake authority.
"$PY" "$R/research/spot_v4_p3_p4_shadow_intake_v1/observer_v1_2.py" \
  --p3-latest "$R/research/spot_v4_causal_provenance_gate_v1/latest.json" \
  --planner-root "$R/research/spot_v4_entry_planner_persistent_episode_shadow_v1_1" \
  --planner-refresh-root "$R/research/spot_v4_p3_p4_shadow_intake_v1/planner_refresh_v1_2" \
  --timing-root "$R/research/spot_v4_p3_p4_timing_refresh_v1" \
  --swing-timing-latest "$R/research/spot_v4_swing_timing_adapter_v1/latest.json" \
  --output "$R/research/spot_v4_p3_p4_shadow_intake_v1/latest.json"

# Post-P4 causal blocker audit. A contradiction remains scheduler-fatal.
"$PY" "$R/research/spot_v4_planner_causal_geometry_audit_v1/observer.py" \
  --p3-latest "$R/research/spot_v4_causal_provenance_gate_v1/latest.json" \
  --signal-root "$R/research/spot_v4_native_signal_union_v1/signals" \
  --output-root "$R/research/spot_v4_planner_causal_geometry_audit_v1"

# Forward-only observational follow-up. The immutable deployment watermark
# prevents pre-cutover blockers from entering the official forward cohort.
WATERMARK_FILE="$R/research/spot_v4_fresh_generation_clearance_observer_v1/forward_not_before.txt"
if [[ ! -s "$WATERMARK_FILE" ]]; then
  echo "FRESH_GENERATION_CLEARANCE_WATERMARK_MISSING:$WATERMARK_FILE" >&2
  exit 3
fi
FORWARD_NOT_BEFORE="$(tr -d '[:space:]' < "$WATERMARK_FILE")"
if [[ -z "$FORWARD_NOT_BEFORE" ]]; then
  echo "FRESH_GENERATION_CLEARANCE_WATERMARK_EMPTY:$WATERMARK_FILE" >&2
  exit 3
fi

"$PY" "$R/research/spot_v4_fresh_generation_clearance_observer_v1/observer.py" \
  --audit "$R/research/spot_v4_planner_causal_geometry_audit_v1/latest.json" \
  --checkpoint-dir "$R/research/spot_v4_incremental_generation_paper_owner_canary_v1/checkpoints" \
  --output-root "$R/research/spot_v4_fresh_generation_clearance_observer_v1" \
  --forward-not-before "$FORWARD_NOT_BEFORE"


# Entry Plan Quality Audit V1 is observation-only. It cannot propose or backdate
# an entry, cannot mutate P4/READY/PAPER/LIVE, and keeps pre-cutover rows as
# reference-only via an immutable deployment watermark.
ENTRY_QUALITY_WATERMARK_FILE="$R/research/spot_v4_entry_plan_quality_audit_v1/forward_not_before.txt"
if [[ ! -s "$ENTRY_QUALITY_WATERMARK_FILE" ]]; then
  echo "ENTRY_PLAN_QUALITY_WATERMARK_MISSING:$ENTRY_QUALITY_WATERMARK_FILE" >&2
  exit 4
fi
ENTRY_QUALITY_FORWARD_NOT_BEFORE="$(tr -d '[:space:]' < "$ENTRY_QUALITY_WATERMARK_FILE")"
if [[ -z "$ENTRY_QUALITY_FORWARD_NOT_BEFORE" ]]; then
  echo "ENTRY_PLAN_QUALITY_WATERMARK_EMPTY:$ENTRY_QUALITY_WATERMARK_FILE" >&2
  exit 4
fi

exec "$PY" "$R/research/spot_v4_entry_plan_quality_audit_v1/observer.py" \
  --p4 "$R/research/spot_v4_p3_p4_shadow_intake_v1/latest.json" \
  --signal-dir "$R/research/spot_v4_native_signal_union_v1/signals" \
  --output-root "$R/research/spot_v4_entry_plan_quality_audit_v1" \
  --forward-not-before "$ENTRY_QUALITY_FORWARD_NOT_BEFORE"
