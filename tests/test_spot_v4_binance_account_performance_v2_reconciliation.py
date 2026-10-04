from pathlib import Path
from screener_v33.spot_v4.binance_account_performance_v2_reconciliation import run_nightly_reconciliation
from screener_v33.spot_v4.binance_account_performance_v2_store import AccountPerformanceV2Store

def _trade(s,tid=1):
    s.persist_trade_and_cursor({
      "source":"BINANCE_SPOT_MY_TRADES","symbol":"AAAUSDT","trade_id":tid,
      "order_id":100+tid,"side":"BUY","price":"1","qty":"1","quote_qty":"1",
      "commission":"0","commission_asset":"USDT","event_time_ms":1000+tid,
      "event_time_wib":None
    },next_from_id=tid+1)
    with s.transaction() as c:
      c.execute("""INSERT INTO inventory_state(
       symbol,quantity,carrying_cost_usdt,average_cost_usdt,
       last_applied_trade_id,last_applied_event_time_ms,updated_at
      ) VALUES ('AAAUSDT','1','1','1',?,?, 'x')""",(tid,1000+tid))
      s._set_sync_state_locked(c,"accounting_cursor","AAAUSDT",str(tid),updated_at="x",monotonic_int=True)

def test_reconciliation_pass_and_never_auto_replays(tmp_path:Path):
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as s:
      _trade(s)
      with s.transaction() as c:
        c.execute("""INSERT INTO nav_snapshots(
          snapshot_at_ms,snapshot_at_wib,account_nav_usdt,available_cash_usdt,
          held_asset_value_usdt,source,ingested_at
        ) VALUES (?,?,?,?,?,?,?)""",(2_000_000,"x","1","1","0","TEST","x"))
      out=run_nightly_reconciliation(s,as_of_ms=2_000_100)
      assert out["status"]=="PASS_NIGHTLY_BOUNDED_RECONCILIATION"
      assert out["full_replay_required"] is False
      assert out["full_replay_executed"] is False

def test_reconciliation_escalates_but_does_not_replay(tmp_path:Path):
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as s:
      _trade(s)
      with s.transaction() as c:
        c.execute("DELETE FROM sync_state WHERE namespace='accounting_cursor'")
      out=run_nightly_reconciliation(s,as_of_ms=2_000_100)
      assert out["status"]=="ESCALATE_FULL_REPLAY_REQUIRED"
      assert out["full_replay_required"] is True
      assert out["full_replay_executed"] is False
      assert "ACCOUNTING_CURSOR_LAG" in out["escalation_reasons"]

def test_nightly_unit_is_bounded_and_no_full_replay_command():
    root=Path(__file__).resolve().parents[1]
    sh=(root/"ops/run_spot_v4_binance_account_performance_v2_reconcile.sh").read_text()
    timer=(root/"ops/systemd/spot-v4-account-performance-v2-reconcile.timer").read_text()
    assert "full replay" not in sh.lower()
    assert "29" not in sh
    assert "02:17:00 Asia/Jakarta" in timer
    assert "Persistent=false" in timer


def test_known_opening_basis_block_is_explained_not_full_replay(tmp_path:Path):
    from screener_v33.spot_v4.binance_account_performance_v2_accounting import PERSISTENT_OPENING_BASIS_REASON
    with AccountPerformanceV2Store(tmp_path/"a.sqlite3") as s:
      _trade(s)
      with s.transaction() as c:
        c.execute("INSERT INTO accounting_blocks(symbol,trade_id,reason,created_at) VALUES (?,?,?,?)",("AAAUSDT",1,PERSISTENT_OPENING_BASIS_REASON,"x"))
        c.execute("INSERT INTO nav_snapshots(snapshot_at_ms,snapshot_at_wib,account_nav_usdt,available_cash_usdt,held_asset_value_usdt,source,ingested_at) VALUES (?,?,?,?,?,?,?)",(2_000_000,"x","1","1","0","TEST","x"))
      out=run_nightly_reconciliation(s,as_of_ms=2_000_100)
      assert out["status"]=="PASS_NIGHTLY_BOUNDED_RECONCILIATION"
      assert out["full_replay_required"] is False
      assert out["known_opening_basis_block_count"]==1
      assert out["unexpected_accounting_block_count"]==0
