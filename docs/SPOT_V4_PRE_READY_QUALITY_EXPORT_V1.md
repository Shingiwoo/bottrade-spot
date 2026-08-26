# Spot V4 Pre-READY Quality Export V1

Status: SOURCE CANDIDATE / RESEARCH OBSERVABILITY ONLY.

Purpose:
Persist safe ex-ante quality evidence that the existing V4 full owner has
already computed for pre-READY generations.

Discovery evidence on 2026-08-26:
PRE_READY_WITH_GENERATION=4922
PRE_READY_EXANTE_NODES=0
PRE_READY_QUALITY_NODES=0

Exported states:
- V4_ARMED
- V4_BLOCKED_CURRENT_GENERATION
- V4_READY_STALE_NOT_FROZEN

V4_WATCH is excluded because persistent acceptance/evaluation is not yet
available.

V4_SHADOW_READY is excluded because canonical READY quality is already handled
by Candidate Quality + MI Forward Shadow V1.

The exporter:
- performs no market fetch;
- performs no indicator recomputation;
- does not alter strategy qualification;
- does not alter room, risk, SMC, freshness or anti-chase policy;
- does not alter READY, ranking, Telegram or execution;
- does not persist retrospective TP1/STOP/MFE/MAE evidence;
- writes immutable first-observation research snapshots;
- treats export failures as non-authoritative.

Research output location:
/home/coin_screener_v4_0_0_rc1_1/research/spot_v4_pre_ready_quality_export_v1/records/

The next gate after source qualification is isolated owner parity acceptance.
Production deployment is explicitly outside this gate.
