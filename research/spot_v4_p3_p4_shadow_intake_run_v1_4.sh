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

# Post-P4 observability only. It cannot change the P4 decision that was just
# persisted. A contradiction returns non-zero so scheduler health exposes it.
exec "$PY" "$R/research/spot_v4_planner_causal_geometry_audit_v1/observer.py" \
  --p3-latest "$R/research/spot_v4_causal_provenance_gate_v1/latest.json" \
  --signal-root "$R/research/spot_v4_native_signal_union_v1/signals" \
  --output-root "$R/research/spot_v4_planner_causal_geometry_audit_v1"
