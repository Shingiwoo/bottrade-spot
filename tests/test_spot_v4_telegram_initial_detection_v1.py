from datetime import UTC, datetime
from screener_v33.spot_v4 import telegram_initial_detection_v1 as d


def obs(at="2026-09-11T10:01:00+00:00", price=0.1753):
    return {"symbol":"THETAUSDT","checkpoint_price":price,"checkpoint_change_24h_pct":2.8,"first_discovered_at":at,"last_price":0.1871}


def runtime(tmp_path):
    root=tmp_path/"runtime"; (root/"paper").mkdir(parents=True); (root/"state").mkdir(); return root


def env(monkeypatch):
    monkeypatch.setenv("SPOT_V4_INITIAL_DETECTION_TELEGRAM_ENABLED","true")
    monkeypatch.setenv("TELEGRAM_BOT_TOKEN","token")
    monkeypatch.setenv("TELEGRAM_CHAT_ID","-100123")
    monkeypatch.setenv("TELEGRAM_THREAD_HM_INITIAL_DETECTION","777")
    monkeypatch.setattr(d.hm,"load_env_file",lambda *a,**k:None)


def test_format_keeps_detection_fact_not_current_price():
    text=d.format_initial_detection(obs("2026-09-11T00:17:00+00:00"))
    assert "Harga : 0.1753" in text
    assert "Waktu : 11-09-2026 07:17:00 WIB" in text
    assert "0.1871" not in text


def test_format_micro_prices_never_uses_scientific_notation():
    pepe=d.format_initial_detection({**obs(price=3.34e-06),"symbol":"PEPEUSDT"})
    shib=d.format_initial_detection({**obs(price=5.1e-06),"symbol":"SHIBUSDT"})
    assert "Harga : 0.00000334" in pepe
    assert "Harga : 0.0000051" in shib
    assert "e-" not in pepe.lower()
    assert "e-" not in shib.lower()


def test_number_preserves_plain_decimal_inputs_without_exponent():
    assert d._number("0.00000001") == "0.00000001"
    assert d._number("1E-8") == "0.00000001"
    assert d._number("0.71400000") == "0.714"
    assert d._number(0) == "0"


def test_bootstrap_has_no_backfill(tmp_path,monkeypatch):
    root=runtime(tmp_path); env(monkeypatch)
    monkeypatch.setattr(d,"load_observations",lambda r:{"THETAUSDT":obs("2026-09-11T09:00:00+00:00")})
    monkeypatch.setattr(d.hm,"send_message",lambda *a,**k:(_ for _ in ()).throw(AssertionError()))
    result=d.deliver_from_tracker(runtime_root=root,now=datetime(2026,9,11,10,0,tzinfo=UTC))
    assert result["reason"]=="BOOTSTRAP_NO_BACKFILL" and result["sent"]==0


def test_same_episode_is_sent_once(tmp_path,monkeypatch):
    root=runtime(tmp_path); env(monkeypatch)
    monkeypatch.setattr(d,"load_observations",lambda r:{})
    d.deliver_from_tracker(runtime_root=root,now=datetime(2026,9,11,10,0,tzinfo=UTC))
    monkeypatch.setattr(d,"load_observations",lambda r:{"THETAUSDT":obs()})
    calls=[]
    monkeypatch.setattr(d.hm,"send_message",lambda *a,**k:(calls.append(a) or (True,"DELIVERED",123)))
    first=d.deliver_from_tracker(runtime_root=root,now=datetime(2026,9,11,10,2,tzinfo=UTC))
    second=d.deliver_from_tracker(runtime_root=root,now=datetime(2026,9,11,10,3,tzinfo=UTC))
    assert first["sent"]==1 and second["deduplicated"]==1 and len(calls)==1


def test_provider_failure_is_not_auto_retried(tmp_path,monkeypatch):
    root=runtime(tmp_path); env(monkeypatch)
    monkeypatch.setattr(d,"load_observations",lambda r:{})
    d.deliver_from_tracker(runtime_root=root,now=datetime(2026,9,11,10,0,tzinfo=UTC))
    monkeypatch.setattr(d,"load_observations",lambda r:{"THETAUSDT":obs()})
    calls=[]
    monkeypatch.setattr(d.hm,"send_message",lambda *a,**k:(calls.append(a) or (False,"ReadTimeout",None)))
    assert d.deliver_from_tracker(runtime_root=root)["failed"]==1
    assert d.deliver_from_tracker(runtime_root=root)["deduplicated"]==1
    assert len(calls)==1
