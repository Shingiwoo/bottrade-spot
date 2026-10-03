from pathlib import Path
SCRIPT=Path('ops/run_spot_v4_binance_account_aligned_accounting_inputs_v1.sh')
def text(): return SCRIPT.read_text(encoding='utf-8')
def test_root_only_and_fixed_29_day_window():
    s=text(); assert '$EUID' in s; assert 'LOOKBACK_DAYS=29' in s; assert 'evaluated_at' in s; assert 'start_ms=end_ms-days*day_ms' in s
def test_refreshes_all_accounting_dependencies_in_order():
    s=text(); ordered=['STAGE=A2_CURRENT_SNAPSHOT','STAGE=A3_1_CASHFLOW_LEDGER','STAGE=A3_2_TRADE_FILL_LEDGER_INITIAL','STAGE=A4_0_RECONCILIATION_GATE','STAGE=A4_1_OPENING_BASIS_EVIDENCE']; offsets=[s.index(x) for x in ordered]; assert offsets==sorted(offsets)
def test_a32_resume_is_bounded_and_status_checked():
    s=text(); assert 'SPOT_V4_A32_MAX_RUNS:-5' in s; assert 'PARTIAL_A3_2_SYMBOL_BACKLOG' in s; assert 'PASS_A3_2_ACCOUNT_TRADE_FILL_LEDGER' in s
def test_fail_closed_before_a41_if_a40_fails():
    s=text(); assert 'PASS_A4_0_ACCOUNTING_RECONCILIATION_GATE' in s; assert 'exit 6' in s
def test_no_service_or_scheduler_mutation_commands():
    s=text(); forbidden=['systemctl restart','systemctl stop','crontab','docker restart']; assert all(x not in s for x in forbidden)
