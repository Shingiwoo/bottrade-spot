# Unified BS: S8 External Shadow False FAIL_OPEN Repair — 22 October 2026

## Actual production defect (not research)
Real Unified BS systemd journal on active 4f2a97f940bb42dc24d4f83a6035e23aaad0db2a release reports EXTERNAL_INTELLIGENCE_SHADOW_SIDECAR=FAIL_OPEN with PermissionError creating /home/coin_screener_v4_0_0_rc1_1/research/spot_v4_external_intelligence_shadow_v1. Active producer runs as spotv4bs and its only writable state is /var/lib/bottrade-spot-s8/bs. Old shadow code still defaults to the previous root.
Further, external shadow consumes public HTTPS Telegram-channel pages; active service has PrivateNetwork=yes, IPAddressDeny=0.0.0.0/0 ::/0, RestrictAddressFamilies=AF_UNIX. Moving the output path alone cannot make network fetching work. Do not loosen BS network sandbox to disguise this.

## Repair
Existing Unified BS caller scripts/spot_v4_strategy_matrix_shadow_v1.py, _run_external_intelligence_shadow_sidecar(), now checks both SPOT_V4_S8_MUTABLE_RUNTIME_ROOT and SPOT_V4_S8_PUBLIC_MARKET_SOCKET. Under that known isolated S8 owner it avoids launching the doomed child and records SKIP_S8_EXTERNAL_INGRESS_NOT_AVAILABLE, reason PRIVATE_NETWORK_AND_LEGACY_WRITE_ROOT_INCOMPATIBLE, decision_authority NONE, execution_effect NONE, and all ready/paper/be/live change flags false. Legacy operation remains unchanged outside that mode.
This repairs recurring misleading production FAIL_OPEN traceback and avoids futile network/file attempts. It does not provide external intelligence, introduce a scanner, or change Canonical READY, PAPER, Telegram, BE, LIVE, or Binance. Actual network-ingress feature remains a separate future enhancement.

## Audit / Repair / Test / Deploy / Verify
- Audit: actual production journal and effective S8 service sandbox independently observed.
- Repair: only a guard and specific no-authority skip in an existing sidecar caller.
- Test: 40 adjacent external-intelligence, bridge, forward-validation tests PASS initially. Three new tests cover S8 no-spawn and no-authority contract plus legacy behavior. Broader release regressions are separate.
- Deploy: only after exact merged commit and scoped QA pass, use immutable full source release and original service. Preserve original release/drop-in for rollback; never modify PAPER or open external network.
- Verify: natural Unified BS cycle reports SKIP_S8_EXTERNAL_INGRESS_NOT_AVAILABLE, no external shadow PermissionError, timers and Web unchanged. Revert exact drop-in on failed acceptance.

CHANGE_CLASS=PRODUCTION_ERROR_HANDLING_BUG; NO_NEW_AUTHORITY; NO_S8_NETWORK_EXCEPTIONS; NO_RESEARCH_ONLY_RUNTIME_PROMOTION.

Current document tracks a single change; full 8 Stage × 14 Pattern × 3 Lane roadmap completion is not a prerequisite for release.
