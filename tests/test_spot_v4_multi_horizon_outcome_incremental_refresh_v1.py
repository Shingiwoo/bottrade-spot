from __future__ import annotations

from datetime import UTC, datetime, timedelta
import importlib.util
import json
from pathlib import Path
import sys
import tempfile

ROOT=Path(__file__).resolve().parents[1]

def load(path,name):
    spec=importlib.util.spec_from_file_location(name,path)
    assert spec and spec.loader
    m=importlib.util.module_from_spec(spec); sys.modules[spec.name]=m; spec.loader.exec_module(m); return m

BASE=load(ROOT/"scripts"/"spot_v4_multi_horizon_outcome_dataset_v1.py","a2_base_f3_test")
MOD=load(ROOT/"scripts"/"spot_v4_multi_horizon_outcome_incremental_refresh_v1.py","a2_f3_test")

def raw(signal="BSP-A",symbol="AAAUSDT",ready="2026-09-01T00:00:05Z",lane="FAST",plan_hash="p1"):
    plan={"canonical_ready":True,"immutable":True,"ready_owner":BASE.EXPECTED_READY_OWNER,
          "symbol":symbol,"side":"LONG","lane":lane,"strategy":None,"profile":None,
          "entry_plan":{"entry_reference":100.0}}
    return {"signal_id":signal,"opportunity_id":"UO-"+signal,"generation_id":"UG-"+signal,
            "plan_hash":plan_hash,"symbol":symbol,"side":"LONG","ready_at":ready,
            "ready_owner":BASE.EXPECTED_READY_OWNER,"canonical_ready":True,"immutable":True,"plan":plan}

def feed(rows):
    return {"ready_owner":BASE.EXPECTED_READY_OWNER,"authority_mode":"CANONICAL_ACTIVE","signals":rows}

def bars(start,end):
    out=[]; cur=start
    while cur<end:
        close=cur+timedelta(minutes=1)-timedelta(milliseconds=1)
        idx=int((cur-start).total_seconds()//60)
        price=100.0*(1.0+min(idx,1000)*0.00001)
        out.append({"open_ms":int(cur.timestamp()*1000),"close_ms":int(close.timestamp()*1000),
                    "high":price*1.001,"low":price*0.999,"close":price})
        cur+=timedelta(minutes=1)
    return out

def test_warm_cache_fetches_only_missing_right_tail():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); cache=root/"AAAUSDT.jsonl"
        start=datetime(2026,9,1,0,0,tzinfo=UTC)
        BASE._write_bar_cache(cache,bars(start,start+timedelta(minutes=10)))
        calls=[]
        def fetcher(symbol,s,e,**kw):
            calls.append((symbol,s,e)); return bars(s,e)
        provider=BASE.cached_binance_1m_provider(root,fetcher=fetcher)
        got=provider("AAAUSDT",start,start+timedelta(minutes=15))
        assert len(got)==15
        assert len(calls)==1
        assert calls[0][1]==start+timedelta(minutes=10)
        assert calls[0][2]==start+timedelta(minutes=15)

def test_warm_cache_inside_window_does_zero_fetch():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); start=datetime(2026,9,1,0,0,tzinfo=UTC)
        BASE._write_bar_cache(root/"AAAUSDT.jsonl",bars(start,start+timedelta(minutes=20)))
        calls=[]
        def fetcher(*a,**kw): calls.append(a); return []
        provider=BASE.cached_binance_1m_provider(root,fetcher=fetcher)
        assert len(provider("AAAUSDT",start+timedelta(minutes=2),start+timedelta(minutes=18)))==16
        assert calls==[]

def test_incremental_adds_new_and_preserves_final_rows():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); ready=root/"ready.json"; state=root/"state"; cache=root/"cache"
        def fake_provider(_cache_root,**kwargs):
            def provider(symbol,s,e): return bars(s,e)
            return provider
        old=MOD.BASE.cached_binance_1m_provider
        MOD.BASE.cached_binance_1m_provider=fake_provider
        try:
            ready.write_text(json.dumps(feed([raw()])))
            s1=MOD.run_incremental(ready_feed_path=ready,state_root=state,
                evaluated_at=datetime(2026,9,9,0,1,tzinfo=UTC),source_git_sha="x",
                api_base="x",request_timeout=1,sleep_seconds=0,cache_root=cache)
            first=[json.loads(x) for x in (state/"dataset.jsonl").read_text().splitlines()]
            assert len(first)==1 and first[0]["horizons"]["7d"]["state"]=="MATURE_COMPLETE"
            old_hash=first[0]["row_sha256"]

            ready.write_text(json.dumps(feed([
                raw(),
                raw(signal="BSP-B",symbol="BBBUSDT",ready="2026-09-08T00:00:05Z",plan_hash="p2")
            ])))
            s2=MOD.run_incremental(ready_feed_path=ready,state_root=state,
                evaluated_at=datetime(2026,9,9,1,1,tzinfo=UTC),source_git_sha="x",
                api_base="x",request_timeout=1,sleep_seconds=0,cache_root=cache)
            second=[json.loads(x) for x in (state/"dataset.jsonl").read_text().splitlines()]
            assert len(second)==2
            byid={r["identity"]["signal_id"]:r for r in second}
            assert byid["BSP-A"]["row_sha256"]==old_hash
            assert s2["incremental_refresh"]["preserved_final_7d_rows"]==1
            assert s2["incremental_refresh"]["new_anchor_rows"]==1
            assert s2["incremental_refresh"]["refreshed_existing_rows"]==0
        finally:
            MOD.BASE.cached_binance_1m_provider=old

def test_previous_only_row_is_not_dropped():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); ready=root/"ready.json"; state=root/"state"; cache=root/"cache"
        def fake_provider(_cache_root,**kwargs):
            return lambda symbol,s,e: bars(s,e)
        old=MOD.BASE.cached_binance_1m_provider; MOD.BASE.cached_binance_1m_provider=fake_provider
        try:
            ready.write_text(json.dumps(feed([raw()])))
            MOD.run_incremental(ready_feed_path=ready,state_root=state,
                evaluated_at=datetime(2026,9,2,tzinfo=UTC),source_git_sha="x",
                api_base="x",request_timeout=1,sleep_seconds=0,cache_root=cache)
            ready.write_text(json.dumps(feed([])))
            s=MOD.run_incremental(ready_feed_path=ready,state_root=state,
                evaluated_at=datetime(2026,9,3,tzinfo=UTC),source_git_sha="x",
                api_base="x",request_timeout=1,sleep_seconds=0,cache_root=cache)
            assert s["dataset_row_count"]==1
            assert s["incremental_refresh"]["previous_only_anchor_rows"]==1
        finally: MOD.BASE.cached_binance_1m_provider=old

def test_identity_drift_fails_closed_before_rewrite():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); ready=root/"ready.json"; state=root/"state"; cache=root/"cache"
        def fake_provider(_cache_root,**kwargs): return lambda symbol,s,e: bars(s,e)
        old=MOD.BASE.cached_binance_1m_provider; MOD.BASE.cached_binance_1m_provider=fake_provider
        try:
            ready.write_text(json.dumps(feed([raw(plan_hash="p1")])))
            MOD.run_incremental(ready_feed_path=ready,state_root=state,
                evaluated_at=datetime(2026,9,2,tzinfo=UTC),source_git_sha="x",
                api_base="x",request_timeout=1,sleep_seconds=0,cache_root=cache)
            before=(state/"dataset.jsonl").read_bytes()
            ready.write_text(json.dumps(feed([raw(plan_hash="CHANGED")])))
            try:
                MOD.run_incremental(ready_feed_path=ready,state_root=state,
                    evaluated_at=datetime(2026,9,3,tzinfo=UTC),source_git_sha="x",
                    api_base="x",request_timeout=1,sleep_seconds=0,cache_root=cache)
            except ValueError as exc:
                assert "IDENTITY_DRIFT" in str(exc)
            else: raise AssertionError("identity drift must fail")
            assert (state/"dataset.jsonl").read_bytes()==before
        finally: MOD.BASE.cached_binance_1m_provider=old


def test_new_anchors_only_preserves_nonfinal_and_appends_new():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); ready=root/"ready.json"; state=root/"state"; cache=root/"cache"
        calls=[]
        def fake_provider(_cache_root,**kwargs):
            def provider(symbol,s,e):
                calls.append(symbol)
                return bars(s,e)
            return provider
        old=MOD.BASE.cached_binance_1m_provider
        MOD.BASE.cached_binance_1m_provider=fake_provider
        try:
            ready.write_text(json.dumps(feed([raw()])))
            first=MOD.run_incremental(
                ready_feed_path=ready,state_root=state,
                evaluated_at=datetime(2026,9,1,6,0,tzinfo=UTC),
                source_git_sha="x",api_base="x",request_timeout=1,
                sleep_seconds=0,cache_root=cache,
            )
            before_rows=[
                json.loads(x) for x in (state/"dataset.jsonl").read_text().splitlines()
                if x.strip()
            ]
            assert len(before_rows)==1
            assert before_rows[0]["horizons"]["7d"]["state"]=="PARTIAL"
            before_hash=before_rows[0]["row_sha256"]

            calls.clear()
            ready.write_text(json.dumps(feed([
                raw(),
                raw(
                    signal="BSP-B",
                    symbol="BBBUSDT",
                    ready="2026-09-01T05:30:05Z",
                    plan_hash="p2",
                ),
            ])))
            second=MOD.run_incremental(
                ready_feed_path=ready,state_root=state,
                evaluated_at=datetime(2026,9,1,7,0,tzinfo=UTC),
                source_git_sha="x",api_base="x",request_timeout=1,
                sleep_seconds=0,cache_root=cache,
                new_anchors_only=True,
            )
            rows=[
                json.loads(x) for x in (state/"dataset.jsonl").read_text().splitlines()
                if x.strip()
            ]
            byid={row["identity"]["signal_id"]:row for row in rows}
            assert len(rows)==2
            assert byid["BSP-A"]["row_sha256"]==before_hash
            assert byid["BSP-B"]["identity"]["symbol"]=="BBBUSDT"
            assert calls==["BBBUSDT"]
            inc=second["incremental_refresh"]
            assert inc["schema_version"]=="1.2.0"
            assert inc["refresh_mode"]=="NEW_ANCHORS_ONLY"
            assert inc["new_anchor_rows"]==1
            assert inc["refreshed_existing_rows"]==0
            assert inc["preserved_existing_nonfinal_rows"]==1
            assert inc["selected_refresh_rows"]==1
        finally:
            MOD.BASE.cached_binance_1m_provider=old


def test_chunked_nonfinal_rotates_persistent_cursor():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); ready=root/"ready.json"; state=root/"state"; cache=root/"cache"
        calls=[]
        def fake_provider(_cache_root,**kwargs):
            def provider(symbol,s,e):
                calls.append(symbol)
                return bars(s,e)
            return provider
        old=MOD.BASE.cached_binance_1m_provider
        MOD.BASE.cached_binance_1m_provider=fake_provider
        try:
            rows=[
                raw(signal=f"BSP-{i}",symbol=f"C{i}USDT",
                    ready=f"2026-09-01T0{i}:00:05Z",plan_hash=f"p{i}")
                for i in range(5)
            ]
            ready.write_text(json.dumps(feed(rows)))
            MOD.run_incremental(
                ready_feed_path=ready,state_root=state,
                evaluated_at=datetime(2026,9,1,6,0,tzinfo=UTC),
                source_git_sha="x",api_base="x",request_timeout=1,
                sleep_seconds=0,cache_root=cache,max_existing_refresh_rows=0,
            )
            calls.clear()

            s2=MOD.run_incremental(
                ready_feed_path=ready,state_root=state,
                evaluated_at=datetime(2026,9,1,7,0,tzinfo=UTC),
                source_git_sha="x",api_base="x",request_timeout=1,
                sleep_seconds=0,cache_root=cache,max_existing_refresh_rows=2,
            )
            first_calls=list(calls)
            calls.clear()
            s3=MOD.run_incremental(
                ready_feed_path=ready,state_root=state,
                evaluated_at=datetime(2026,9,1,8,0,tzinfo=UTC),
                source_git_sha="x",api_base="x",request_timeout=1,
                sleep_seconds=0,cache_root=cache,max_existing_refresh_rows=2,
            )
            second_calls=list(calls)

            assert len(first_calls)==2
            assert len(second_calls)==2
            assert set(first_calls).isdisjoint(set(second_calls))
            assert s2["incremental_refresh"]["refresh_mode"]=="CHUNKED_NONFINAL"
            assert s2["incremental_refresh"]["selected_existing_refresh_rows"]==2
            assert s2["incremental_refresh"]["preserved_existing_nonfinal_rows"]==3
            assert s3["incremental_refresh"]["cursor_before"]==s2["incremental_refresh"]["cursor_after"]
            cursor=json.loads((state/"incremental_refresh_cursor.json").read_text())
            assert cursor["schema_version"]=="1.0.0"
            assert cursor["selected_existing_rows"]==2
            assert cursor["max_existing_refresh_rows"]==2
        finally:
            MOD.BASE.cached_binance_1m_provider=old


def test_chunk_failure_preserves_dataset_and_cursor():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td); ready=root/"ready.json"; state=root/"state"; cache=root/"cache"
        def good_provider(_cache_root,**kwargs):
            return lambda symbol,s,e: bars(s,e)
        old=MOD.BASE.cached_binance_1m_provider
        MOD.BASE.cached_binance_1m_provider=good_provider
        try:
            rows=[
                raw(signal=f"BSP-{i}",symbol=f"C{i}USDT",
                    ready=f"2026-09-01T0{i}:00:05Z",plan_hash=f"p{i}")
                for i in range(3)
            ]
            ready.write_text(json.dumps(feed(rows)))
            MOD.run_incremental(
                ready_feed_path=ready,state_root=state,
                evaluated_at=datetime(2026,9,1,5,0,tzinfo=UTC),
                source_git_sha="x",api_base="x",request_timeout=1,
                sleep_seconds=0,cache_root=cache,max_existing_refresh_rows=1,
            )
            before_dataset=(state/"dataset.jsonl").read_bytes()
            before_cursor=(state/"incremental_refresh_cursor.json").read_bytes()

            def bad_provider(_cache_root,**kwargs):
                def provider(symbol,s,e):
                    raise RuntimeError("synthetic network failure")
                return provider
            MOD.BASE.cached_binance_1m_provider=bad_provider
            try:
                MOD.run_incremental(
                    ready_feed_path=ready,state_root=state,
                    evaluated_at=datetime(2026,9,1,6,0,tzinfo=UTC),
                    source_git_sha="x",api_base="x",request_timeout=1,
                    sleep_seconds=0,cache_root=cache,max_existing_refresh_rows=1,
                )
            except RuntimeError as exc:
                assert "FETCH_ERRORS" in str(exc)
            else:
                raise AssertionError("chunk failure must fail closed")

            assert (state/"dataset.jsonl").read_bytes()==before_dataset
            assert (state/"incremental_refresh_cursor.json").read_bytes()==before_cursor
        finally:
            MOD.BASE.cached_binance_1m_provider=old

def test_warm_cache_heals_only_bounded_internal_gap_and_persists():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        start=datetime(2026,10,5,15,0,tzinfo=UTC)
        full=bars(start,start+timedelta(minutes=20))
        gap={r["open_ms"] for r in full[5:9]}
        BASE._write_bar_cache(root/"AAAUSDT.jsonl",[
            r for r in full if r["open_ms"] not in gap
        ])
        calls=[]
        def fetcher(symbol,s,e,**kw):
            calls.append((symbol,s,e))
            return bars(s,e)
        provider=BASE.cached_binance_1m_provider(root,fetcher=fetcher)
        recovered=provider("AAAUSDT",start,start+timedelta(minutes=20))
        assert len(recovered)==20
        assert calls==[("AAAUSDT",start+timedelta(minutes=5),start+timedelta(minutes=9))]
        assert len(BASE._read_bar_cache(root/"AAAUSDT.jsonl"))==20
        assert len(provider("AAAUSDT",start,start+timedelta(minutes=20)))==20
        assert len(calls)==1


def test_internal_gap_backfill_is_capped_and_does_not_fabricate_missing_bars():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        start=datetime(2026,10,5,0,0,tzinfo=UTC)
        full=bars(start,start+timedelta(minutes=1100))
        # A gap longer than a maximum Binance response.
        BASE._write_bar_cache(root/"AAAUSDT.jsonl",[full[0],full[-1]])
        calls=[]
        def fetcher(symbol,s,e,**kw):
            calls.append((symbol,s,e))
            return bars(s,e)
        provider=BASE.cached_binance_1m_provider(root,fetcher=fetcher)
        got=provider("AAAUSDT",start,start+timedelta(minutes=1100))
        assert len(calls)==1
        assert calls[0][1]==start+timedelta(minutes=1)
        assert calls[0][2]==start+timedelta(minutes=1001)
        assert len(got)==1002  # Still incomplete: 98 minutes never fetched.
        assert len(BASE._read_bar_cache(root/"AAAUSDT.jsonl"))==1002

        # A fresh provider can resume the still-bounded remaining gap.
        nxt=BASE.cached_binance_1m_provider(root,fetcher=fetcher)
        assert len(nxt("AAAUSDT",start,start+timedelta(minutes=1100)))==1100
        assert len(calls)==2


def test_unavailable_internal_gap_remains_incomplete_with_bounded_attempt():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        start=datetime(2026,10,5,0,0,tzinfo=UTC)
        full=bars(start,start+timedelta(minutes=10))
        BASE._write_bar_cache(root/"AAAUSDT.jsonl",full[:3]+full[5:])
        calls=[]
        def empty_fetch(symbol,s,e,**kw):
            calls.append((s,e))
            return []
        provider=BASE.cached_binance_1m_provider(root,fetcher=empty_fetch)
        got=provider("AAAUSDT",start,start+timedelta(minutes=10))
        assert len(got)==8
        assert len(calls)==1
        assert len(BASE._read_bar_cache(root/"AAAUSDT.jsonl"))==8


def test_interior_gap_shared_request_budget_across_symbols():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        start=datetime(2026,10,5,0,0,tzinfo=UTC)
        full=bars(start,start+timedelta(minutes=10))
        for symbol in ("AAAUSDT","BBBUSDT"):
            BASE._write_bar_cache(root/f"{symbol}.jsonl",full[:3]+full[5:])
        old_limit=BASE.MAX_INTERIOR_GAP_REQUESTS_PER_PROVIDER
        BASE.MAX_INTERIOR_GAP_REQUESTS_PER_PROVIDER=1
        calls=[]
        try:
            def fetcher(symbol,s,e,**kw):
                calls.append(symbol)
                return bars(s,e)
            provider=BASE.cached_binance_1m_provider(root,fetcher=fetcher)
            assert len(provider("AAAUSDT",start,start+timedelta(minutes=10)))==10
            assert len(provider("BBBUSDT",start,start+timedelta(minutes=10)))==8
            assert calls==["AAAUSDT"]
        finally:
            BASE.MAX_INTERIOR_GAP_REQUESTS_PER_PROVIDER=old_limit

def test_internal_gap_healing_respects_existing_a2_completeness_gate():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)
        start=datetime(2026,10,5,0,0,tzinfo=UTC)
        rows=bars(start,start+timedelta(hours=1))
        BASE._write_bar_cache(root/"AAAUSDT.jsonl",rows[:10]+rows[15:])
        anchor={
            "signal_id":"BSP-TEST","opportunity_id":"UO-TEST",
            "generation_id":"UG-TEST","plan_hash":"p",
            "symbol":"AAAUSDT","side":"LONG","lane":"FAST",
            "strategy":None,"profile":None,
            "ready_at":start.isoformat().replace("+00:00","Z"),
            "first_full_bar_at":start.isoformat().replace("+00:00","Z"),
            "entry_reference":100.0,"anchor_policy":"CANONICAL_READY_ENTRY_REFERENCE"
        }
        absent=BASE.cached_binance_1m_provider(
            root,fetcher=lambda *args,**kwargs: []
        )("AAAUSDT",start,start+timedelta(hours=1))
        incomplete=BASE.compute_outcome_row(
            anchor,absent,evaluated_at=start+timedelta(hours=1)
        )
        assert incomplete["horizons"]["1h"]["state"]=="MATURE_INCOMPLETE"
        complete_bars=BASE.cached_binance_1m_provider(
            root,fetcher=lambda symbol,s,e,**kw: bars(s,e)
        )("AAAUSDT",start,start+timedelta(hours=1))
        complete=BASE.compute_outcome_row(
            anchor,complete_bars,evaluated_at=start+timedelta(hours=1)
        )
        assert complete["horizons"]["1h"]["state"]=="MATURE_COMPLETE"
        assert complete["horizons"]["1h"]["observed_closed_bars"]==60
