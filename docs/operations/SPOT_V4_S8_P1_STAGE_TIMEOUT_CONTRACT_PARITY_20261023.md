# S8 P1 Native Stage child timeout: production-to-test parity, 2026-10-23

An S8 Gate A/B and Stage-Pattern scoped audit discovered that two existing unit tests still expected the Stage receipt research child subprocess timeout 55 seconds. Both **current Git source** scripts/spot_v4_strategy_matrix_shadow_v1.py and the original production S8 BS immutable release /opt/bottrade-spot/releases/31262d57403dc3b0c34b75dfceecbe7d5494fa63/app/scripts/spot_v4_strategy_matrix_shadow_v1.py use **70 seconds**, with check=False and fail-closed status FAIL_CLOSED_STAGE_RESEARCH_ONLY on exception. Historical 55-second expectations were stale and caused two red tests in a 90-case P1 contract suite.

This correction changes ONLY the test expectations for timeout 70s and TimeoutExpired(...,70) and one descriptive test name. **There is NO production runtime source change, no timeout relaxation, no timing reset, no market request, no Stage promotion and no READY/PAPER/BE/LIVE authority.** Existing worker timeout remains bounded to 70s. Preserve S8 Native WATCH only until actual 8 Movement Stage / 14 Pattern and Generation causal join receipt coverage is independently proven.

Production evidence at audit (2026-10-23): stage_provenance_receipts.jsonl had 8 real receipts across PRE_GAINER 7 and EARLY_IGNITION 1; the 14 Pattern labels were present in the Native WATCH matrix of 590 receipts, not all the naturally confirmed Stage transitions. The source/test contract alignment is a QA correction only; **G1B Gate B and full P1 natural causal join remain HOLD**.

Reference: https://github.com/Shingiwoo/bottrade-spot/pull/1507 (original read-only Stage receipt audit).
