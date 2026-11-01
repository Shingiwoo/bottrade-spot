from datetime import datetime, timezone
from spot_v4_web import last_completed_cache as lkg


def test_completed_cache_roundtrip(monkeypatch, tmp_path):
    folder = tmp_path / "private"
    folder.mkdir(mode=0o700)
    folder.chmod(0o700)
    monkeypatch.setenv(lkg.ENV_NAME, str(folder / "latest.json"))
    value = {"ui": {
        "status": "FRESH",
        "source_evaluated_at": datetime.now(timezone.utc).isoformat(),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "presentation_only": True,
    }}
    assert lkg.save_completed_snapshot(tmp_path / "producer", value)
    assert lkg.load_completed_snapshot(tmp_path / "producer") == value
    assert lkg.load_completed_snapshot(tmp_path / "other") is None
    value["ui"]["status"] = "UPDATING"
    assert not lkg.save_completed_snapshot(tmp_path / "producer", value)


def test_recovery_after_restart_is_updating_only(monkeypatch, tmp_path):
    import spot_v4_web.app as web

    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    private.chmod(0o700)
    monkeypatch.setenv(lkg.ENV_NAME, str(private / "latest.json"))
    producer = tmp_path / "producer"
    fresh = {"ui": {
        "status": "FRESH",
        "source_evaluated_at": datetime.now(timezone.utc).isoformat(),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "presentation_only": True,
    }, "marker": "verified"}
    assert lkg.save_completed_snapshot(producer, fresh)
    monkeypatch.setattr(
        web, "_canonical_snapshot_paths",
        lambda research, discovery: (producer, producer / "paper", producer / "fresh"),
    )
    monkeypatch.setattr(web, "_SNAPSHOT_CACHE", {"fingerprint": None, "value": None})
    monkeypatch.setattr(web, "_producer_fingerprint", lambda: ("new-writer-cycle",))
    monkeypatch.setattr(web, "_canonical_cycle_coherence_state",
                        lambda: {"coherent": False, "lagging": ["M21"]})
    monkeypatch.setattr(web.time, "sleep", lambda seconds: None)
    monkeypatch.setattr(web, "_snapshot_with_transient_retry",
                        lambda: (_ for _ in ()).throw(AssertionError("partial-read")))
    result = web._snapshot_cached()
    assert result["marker"] == "verified"
    assert result["ui"]["status"] == "UPDATING"
    assert result["ui"]["decision_authority"] == "NONE"
    assert result["ui"]["execution_effect"] == "NONE"
    assert web._SNAPSHOT_CACHE["value"] is None


def test_recovery_refuses_schema_and_bad_cache(monkeypatch, tmp_path):
    import pytest
    import spot_v4_web.app as web
    folder = tmp_path / "private"
    folder.mkdir(mode=0o700)
    folder.chmod(0o700)
    monkeypatch.setenv(lkg.ENV_NAME, str(folder / "latest.json"))
    producer = tmp_path / "producer"
    valid = {"ui": {
        "status": "FRESH",
        "source_evaluated_at": datetime.now(timezone.utc).isoformat(),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "presentation_only": True,
    }}
    assert lkg.save_completed_snapshot(producer, valid)
    monkeypatch.setattr(web, "_canonical_snapshot_paths",
                        lambda r, d: (producer, producer, producer / "fresh"))
    monkeypatch.setattr(web, "_SNAPSHOT_CACHE", {"fingerprint": None, "value": None})
    monkeypatch.setattr(web, "_producer_fingerprint", lambda: ("same",))
    monkeypatch.setattr(web, "_canonical_cycle_coherence_state",
                        lambda: {"coherent": True, "lagging": []})
    monkeypatch.setattr(web, "_snapshot_with_transient_retry",
                        lambda: (_ for _ in ()).throw(KeyError("invalid-schema")))
    with pytest.raises(KeyError, match="invalid-schema"):
        web._snapshot_cached()
    assert web._disk_completed_during_update("SOURCE_SCHEMA_INVALID:KeyError") is None


def test_recovery_rejects_expired_tampered_and_wrong_root(monkeypatch, tmp_path):
    import json
    from datetime import timedelta
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    private.chmod(0o700)
    path = private / "latest.json"
    monkeypatch.setenv(lkg.ENV_NAME, str(path))
    root = tmp_path / "producer"
    good = {"ui": {
        "status": "FRESH",
        "source_evaluated_at": datetime.now(timezone.utc).isoformat(),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "presentation_only": True,
    }}
    assert lkg.save_completed_snapshot(root, good)
    assert lkg.load_completed_snapshot(tmp_path / "another-root") is None
    env = json.loads(path.read_text())
    env["snapshot"]["ui"]["status"] = "UPDATING"
    path.write_text(json.dumps(env))
    path.chmod(0o600)
    assert lkg.load_completed_snapshot(root) is None
    good["ui"]["source_evaluated_at"] = (
        datetime.now(timezone.utc) - timedelta(seconds=601)
    ).isoformat()
    assert not lkg.save_completed_snapshot(root, good)


def test_s8_missing_coherence_evidence_fails_closed(monkeypatch):
    import pytest
    import spot_v4_web.app as web
    monkeypatch.setenv("BS_PRESENTATION_S8_CANONICAL_READ_ONLY", "READ_ONLY")
    monkeypatch.delenv(lkg.ENV_NAME, raising=False)
    monkeypatch.setattr(web, "_SNAPSHOT_CACHE", {"fingerprint": None, "value": None})
    monkeypatch.setattr(web, "_producer_fingerprint", lambda: ("new",))
    monkeypatch.setattr(web, "_canonical_cycle_coherence_state", lambda: None)
    monkeypatch.setattr(web, "_snapshot_with_transient_retry",
                        lambda: (_ for _ in ()).throw(AssertionError("not-reached")))
    with pytest.raises(web.Unavailable, match="CANONICAL_CYCLE_EVIDENCE_UNAVAILABLE"):
        web._snapshot_cached()


def test_verified_fresh_snapshot_written_then_recovered(monkeypatch, tmp_path):
    import spot_v4_web.app as web

    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    private.chmod(0o700)
    monkeypatch.setenv(lkg.ENV_NAME, str(private / "latest.json"))
    root = tmp_path / "canonical"
    monkeypatch.setattr(web, "_canonical_snapshot_paths",
                        lambda research, discovery: (root, root / "paper", root / "fresh"))
    monkeypatch.setattr(web, "_producer_fingerprint", lambda: ("stable",))
    monkeypatch.setattr(web, "_SNAPSHOT_CACHE", {"fingerprint": None, "value": None})
    monkeypatch.setattr(web, "_canonical_cycle_coherence_state",
                        lambda: {"coherent": True, "lagging": []})
    original = {"ui": {
        "status": "FRESH",
        "source_evaluated_at": datetime.now(timezone.utc).isoformat(),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "presentation_only": True,
    }, "marker": "committed"}
    monkeypatch.setattr(web, "_snapshot_with_transient_retry", lambda: original)
    assert web._snapshot_cached() == original
    assert lkg.load_completed_snapshot(root) == original
    monkeypatch.setattr(web, "_SNAPSHOT_CACHE", {"fingerprint": None, "value": None})
    monkeypatch.setattr(web, "_producer_fingerprint", lambda: ("partial",))
    monkeypatch.setattr(web, "_canonical_cycle_coherence_state",
                        lambda: {"coherent": False, "lagging": ["M21"]})
    monkeypatch.setattr(web.time, "sleep", lambda _: None)
    value = web._snapshot_cached()
    assert value["marker"] == "committed"
    assert value["ui"]["status"] == "UPDATING"


def test_private_cache_rejects_nonprivate_folder_and_symlink(monkeypatch, tmp_path):
    directory = tmp_path / "private"
    directory.mkdir(mode=0o700)
    directory.chmod(0o700)
    path = directory / "latest.json"
    monkeypatch.setenv(lkg.ENV_NAME, str(path))
    root = tmp_path / "canonical"
    good = {"ui": {
        "status": "FRESH",
        "source_evaluated_at": datetime.now(timezone.utc).isoformat(),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "presentation_only": True,
    }}
    assert lkg.save_completed_snapshot(root, good)
    directory.chmod(0o755)
    assert lkg.load_completed_snapshot(root) is None
    directory.chmod(0o700)
    path.unlink()
    path.symlink_to(tmp_path / "absent")
    assert lkg.load_completed_snapshot(root) is None


def test_live_root_and_movers_http_during_cold_cycle(monkeypatch, tmp_path):
    from fastapi.testclient import TestClient
    import spot_v4_web.app as web

    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    private.chmod(0o700)
    path = private / "snapshot.json"
    monkeypatch.setenv(lkg.ENV_NAME, str(path))
    producer = tmp_path / "producer"
    value = {"ui": {
        "status": "FRESH",
        "source_evaluated_at": datetime.now(timezone.utc).isoformat(),
        "decision_authority": "NONE",
        "execution_effect": "NONE",
        "presentation_only": True,
    }, "market_movers": {"rows": []}}
    assert lkg.save_completed_snapshot(producer, value)
    monkeypatch.setattr(web, "_canonical_snapshot_paths",
                        lambda r,d: (producer,producer / "paper",producer / "discovery"))
    monkeypatch.setattr(web, "_SNAPSHOT_CACHE", {"fingerprint": None, "value": None})
    monkeypatch.setattr(web, "_producer_fingerprint", lambda: ("partial",))
    monkeypatch.setattr(web, "_canonical_cycle_coherence_state",
                        lambda: {"coherent": False, "lagging": ["M21"]})
    monkeypatch.setattr(web.time, "sleep", lambda _: None)
    monkeypatch.setattr(web.MARKET_MOVER_STREAM, "ensure_started", lambda payload: None)
    monkeypatch.setattr(web.MARKET_MOVER_STREAM, "fresh_btc_usdt_price", lambda: None)
    monkeypatch.setattr(web.MARKET_MOVER_STREAM, "snapshot",
                        lambda top_n=20: {"freshness": {"ready": False, "stale": True}, "rows": []})
    client = TestClient(web.app)
    root = client.get("/api/v3/live-root")
    movers = client.get("/api/v2/market-movers/live?top_n=10")
    assert root.status_code == 200
    assert root.json()["ui"]["status"] == "UPDATING"
    assert movers.status_code == 200
    assert movers.json()["ui"]["decision_authority"] == "NONE"
    path.unlink()
    assert client.get("/api/v3/live-root").status_code == 503
    assert client.get("/api/v2/market-movers/live?top_n=10").status_code == 503

def test_real_adapter_ui_without_presentation_tag_still_persists(monkeypatch, tmp_path):
    import spot_v4_web.app as web
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    private.chmod(0o700)
    monkeypatch.setenv(lkg.ENV_NAME, str(private / "latest.json"))
    canonical = tmp_path / "canonical"
    monkeypatch.setattr(web, "_canonical_snapshot_paths",
                        lambda r,d: (canonical,canonical / "paper",canonical / "discovery"))
    monkeypatch.setattr(web, "_SNAPSHOT_CACHE", {"fingerprint": None, "value": None})
    monkeypatch.setattr(web, "_producer_fingerprint", lambda: ("committed",))
    monkeypatch.setattr(web, "_canonical_cycle_coherence_state",
                        lambda: {"coherent": True, "lagging": []})
    fresh = {"ui": {
        "status": "FRESH",
        "source_evaluated_at": datetime.now(timezone.utc).isoformat(),
        "decision_authority": "NONE", "execution_effect": "NONE",
    }}
    monkeypatch.setattr(web, "_snapshot_with_transient_retry", lambda: fresh)
    assert web._snapshot_cached() is fresh
    assert "presentation_only" not in fresh["ui"]
    disk = lkg.load_completed_snapshot(canonical)
    assert disk is not None
    assert disk["ui"]["presentation_only"] is True


def test_cache_hit_retries_failed_disk_persist_at_bounded_interval(monkeypatch, tmp_path):
    import spot_v4_web.app as web
    private = tmp_path / "private"
    private.mkdir(mode=0o700)
    private.chmod(0o700)
    monkeypatch.setenv(lkg.ENV_NAME, str(private / "latest.json"))
    root = tmp_path / "canonical"
    monkeypatch.setattr(web, "_canonical_snapshot_paths",
                        lambda research,discovery: (root,root/'paper',root/'fresh'))
    monkeypatch.setattr(web, "_SNAPSHOT_DISK_PERSIST_STATE",
                        {"saved_token":None,"attempt_token":None,"next_retry_at":0.0})
    now=[100.0]
    monkeypatch.setattr(web.time, "monotonic", lambda:now[0])
    packet={"ui":{
        "status":"FRESH",
        "source_evaluated_at":datetime.now(timezone.utc).isoformat(),
        "decision_authority":"NONE",
        "execution_effect":"NONE",
    }}
    monkeypatch.setattr(web,"_SNAPSHOT_CACHE",{"fingerprint":("committed",),"value":packet})
    monkeypatch.setattr(web,"_producer_fingerprint",lambda:("committed",))
    calls=[]
    def unreliable(root, value):
        calls.append(value)
        return len(calls)>=2
    monkeypatch.setattr(web, "save_completed_snapshot", unreliable)
    assert web._snapshot_cached() is packet
    assert len(calls)==1
    now[0]=103.0
    assert web._snapshot_cached() is packet
    assert len(calls)==1  # no write amplification during cooldown
    now[0]=106.0
    assert web._snapshot_cached() is packet
    assert len(calls)==2
    assert calls[-1]["ui"]["presentation_only"] is True
    assert "presentation_only" not in packet["ui"]
    now[0]=112.0
    assert web._snapshot_cached() is packet
    assert len(calls)==2  # successful save is idempotent for fingerprint


def test_cached_updating_snapshot_never_persisted(monkeypatch, tmp_path):
    import spot_v4_web.app as web
    monkeypatch.setenv(lkg.ENV_NAME,str(tmp_path/'private'/'latest.json'))
    value={"ui":{"status":"UPDATING"}}
    monkeypatch.setattr(web,"_SNAPSHOT_CACHE",{"fingerprint":("x",),"value":value})
    monkeypatch.setattr(web,"_producer_fingerprint",lambda:("x",))
    monkeypatch.setattr(web,"save_completed_snapshot",
                        lambda *_: (_ for _ in ()).throw(AssertionError("must not persist")))
    assert web._snapshot_cached() is value
