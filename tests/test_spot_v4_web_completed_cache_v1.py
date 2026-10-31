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
