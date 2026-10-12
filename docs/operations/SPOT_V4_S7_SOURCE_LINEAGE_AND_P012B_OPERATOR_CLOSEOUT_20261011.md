# BOTTRADE-SPOT — Exact S7 Source-Lineage and P0.12B Operator Checkpoint

Date: 2026-10-11 UTC. Scoped source/test release evidence only.
Integration PR #1131, base main 3a13951063f18d2e63dd6c13df3d8dd08aec0ae8.
NO trading/source production deployment.

## Operator P0.12B checkpoint result (sanitized)

Operator ran pinned original root script from source Git main
3a13951063f18d2e63dd6c13df3d8dd08aec0ae8,
SHA256 9d031b33871e47402bb14c9ce3cbe0d483cffda9c45598ee62eac20e31d2296c.
User-supplied output:
RESULT=CHECKPOINT_AND_ISOLATED_RESTORE_PASS__S8_NO_GO
FILES=2715
RESTORE=True
TIMERS=True
FAILSAFE_ARMED=True
S8_CUTOVER=False
LIVE_ORDER_SENT=False
OPERATOR_EXIT=0

Read-only connected SentinelX verified staged script hash and all
three scoped original Spot timers ACTIVE afterward. Root-private
manifest and backup bytes were not accessed in chat. The root script
sets full_writer_graph_closed=false, cron_indirection_resolved=false,
s8_paper_cutover_authorized=false by design, even after successful
scoped checkpoint and isolated restore. Backup/restore are on the
SAME device and not disaster/device independent. Thus S8_CUTOVER
must stay false and NO production deployment is permitted.

## Exact S7 release-lineage correction

Initial exact main and initial integration S7 test: 17 PASS / 1
SOURCE_MANIFEST FAIL. All 11 required replay outcomes and the entire
non-source-manifest frozen comparison already matched EXACTLY.
Historical S7 fixture SHA256 remains unchanged:
006cbe74d09d723aaa8d5ea7c6e356d0aaa84cd5a64f13baed577337cc949cdb.

Three candidate files were revised AFTER the old strict S8 attestation.
Actual original historical SHA256, current SHA256 and Git provenance:

| Source | Historical SHA256 | Current SHA256 | Reviewed history |
|---|---|---|---|
| lane_entry_timing_v1.py | 755641523b4104b7e9cb174133b32dea5fd04ac96c3ea6eee5aef55b79ff2ad3 | bdc6bec5ccec0fb375a025be19b2b18619ade168ee38aa17031a9a38e8e14fa1 | ef5d5d72, +267/-10 vs reviewed S8 |
| final_qualification_evidence_v1.py | c23097729ab63c77ffbc73c5f9114d38ec55a3ded30cccac62fe1bfbe94449b0 | f135c4db1d4997ee2a78380e342e3c9756eb4d94d48982affeffc1a8bc1060ff | ef5d5d72 + 7ebbd23c + aa234cf7, +70/-4 |
| final_qualification_research_v1.py | df64eefb73f930effe89cccf63758d4e5ee95079e150795c194c71484b36275e | 61f363e05155c958bf5ae020eedc3e0b936236a03eeaff620e6754af5f2420f5 | ef5d5d72, +39/0 |

Source lineage from Git historical SHA d6e0a4f2 and merged S8
candidate be283fa was independently checked. All current SHA256 bytes
also equal HEAD checkout and exact provenance commits. Strict S7 test
now adds these THREE exact old/new pairs, in addition to the prior
THREE explicitly reviewed merged S8 revisions. Unknown future drift
remains a hard failure. Negative tests individually corrupt each new
file hash and require rejection; no allow-all, xfail or fixture rewrite.

Only the existing S7 source-manifest test code is modified by this
follow-up; no canonical trading source, fixture, target, entry geometry,
READY/PAPER, Stage carryover or runner code is changed. Exact full
frozen non-manifest replay payload remains verified equal to
the immutable historical S7 report. Entry timing / final qualification
and related S7/S8 tests: 143/143 PASS, including adversarial controls.
Expanded relevant strict S7 + 14P/L3/S8 regression: 906/906 PASS
with 5,270 warnings (not the full repository suite).

This test-only source lineage PASS is NOT a general
forward-strategy proof and is NOT S8 release authorization.
Additional exact PAPER forward natural-cycle and scoped writer
ownership evidence remains required.

## Next minimum gate

No second full VPS audit and no second P0.12B checkpoint needed.
Next is the EXISTING S8 owner proof for actual scoped root-cron
writer indirection and affected-writer graph intersection. Do not
flip the root checkpoint script's NO_GO flags or circumvent safety.
Then exact Git SHA PAPER-only controlled release can be considered
under existing safe release procedure. LIVE stays BLOCKED.

P012B_OPERATOR_CHECKPOINT=PASS_2715
P012B_ISOLATED_RESTORE=PASS
P012B_TIMERS_RESTORED=TRUE
P012B_S8_CUTOVER=FALSE
S7_REVIEWED_LINEAGE=PASS_BRANCH
RELEVANT_REGRESSION=906_OF_906_PASS
S7_FROZEN_FIXTURE_MODIFIED=NO
TRADING_SOURCE_CHANGED=NO
STAGE_CARRYOVER_AUTHORIZED=FALSE
PRODUCTION_DEPLOYMENT=NONE
