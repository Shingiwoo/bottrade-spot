"""T7: Natural one-shot must accept canonical producer mode/timestamp contracts."""
from datetime import datetime,timedelta,timezone
from pathlib import Path
import json
import os
import pytest

from test_spot_v4_stage_v2_natural_once_operator_20261013 import load


def _fixture(tmp_path,monkeypatch):
    m=load()
    m.STATE=tmp_path/"bs"
    owner=os.geteuid()
    (m.STATE/"research").mkdir(parents=True,mode=0o700)
    for p in (m.STATE,m.STATE/"research"):p.chmod(0o700)
    raw=m._read_bs_owned_blob
    # Test-only fixtures are owned by the QA user; production default stays 979.
    monkeypatch.setattr(m,"_read_bs_owned_blob",lambda path,allow_missing=False:
                        raw(path,allow_missing=allow_missing,owner_uid=owner))
    monkeypatch.setattr(m,"_trusted_dir",lambda *a:None)
    return m


def _write_source(m,sector,model,now,mode=0o644):
    root=m.STATE/"research"/sector
    root.mkdir(mode=0o700)
    root.chmod(0o700)
    stamp="observed_at" if sector=="spot_v4_unified_market_context_v1" else "evaluated_at"
    record={"model":model,stamp:now.isoformat()}
    p=root/"latest.json"
    p.write_text(json.dumps(record))
    p.chmod(mode)
    return p


def _populate(m,now,market_mode=0o644):
    for sector,model in m.SOURCE_MODELS.items():
        _write_source(m,sector,model,now,
                      mode=market_mode if sector=="spot_v4_unified_market_context_v1" else 0o644)


def test_all_four_canonical_0644_packets_are_fresh_and_accepted(tmp_path,monkeypatch):
    m=_fixture(tmp_path,monkeypatch)
    now=datetime.now(timezone.utc)
    _populate(m,now)
    assert m._source_ready(now) is None


def test_snapshot_0600_is_also_allowed_by_owner_policy(tmp_path,monkeypatch):
    m=_fixture(tmp_path,monkeypatch)
    now=datetime.now(timezone.utc)
    _populate(m,now,market_mode=0o600)
    assert m._source_ready(now) is None


def test_market_context_must_use_actual_top_level_observed_at(tmp_path,monkeypatch):
    m=_fixture(tmp_path,monkeypatch)
    now=datetime.now(timezone.utc)
    _populate(m,now)
    path=m.STATE/"research"/"spot_v4_unified_market_context_v1"/"latest.json"
    data=json.loads(path.read_text())
    assert "observed_at" in data and "evaluated_at" not in data
    assert m._source_ready(now) is None
    path.write_text(json.dumps({"model":data["model"],"evaluated_at":now.isoformat()}))
    path.chmod(0o644)
    with pytest.raises(ValueError):
        m._source_ready(now)


@pytest.mark.parametrize("mode", [0o666,0o664,0o640,0o777])
def test_noncanonical_or_group_writable_snapshot_mode_blocked(tmp_path,monkeypatch,mode):
    m=_fixture(tmp_path,monkeypatch)
    now=datetime.now(timezone.utc)
    _populate(m,now)
    p=m.STATE/"research"/"spot_v4_unified_market_context_v1"/"latest.json"
    p.chmod(mode)
    with pytest.raises(RuntimeError,match="BS_SOURCE_FILE_UNTRUSTED"):
        m._source_ready(now)


def test_private_v2_ledger_still_requires_exact_0600(tmp_path,monkeypatch):
    m=_fixture(tmp_path,monkeypatch)
    now=datetime.now(timezone.utc)
    _populate(m,now)
    p=m.STATE/"research"/"spot_v4_unified_opportunity_v1"/"stage_episode_continuity_v2.jsonl"
    p.write_text("")
    p.chmod(0o644)
    with pytest.raises(RuntimeError,match="BS_SOURCE_FILE_UNTRUSTED"):
        m._v2_rows(p)
    p.chmod(0o600)
    assert m._v2_rows(p)==[]


@pytest.mark.parametrize("skew_seconds", [-901, 1])
def test_market_context_stale_or_future_is_rejected(tmp_path,monkeypatch,skew_seconds):
    m=_fixture(tmp_path,monkeypatch)
    now=datetime.now(timezone.utc)
    _populate(m,now)
    p=m.STATE/"research"/"spot_v4_unified_market_context_v1"/"latest.json"
    d=json.loads(p.read_text())
    d["observed_at"]=(now+timedelta(seconds=skew_seconds)).isoformat()
    p.write_text(json.dumps(d));p.chmod(0o644)
    with pytest.raises(RuntimeError,match="SOURCE_STALE_OR_FUTURE"):
        m._source_ready(now)


def test_published_producer_contracts_match_gate_sources():
    # Guard against upstream producers changing effective chmod or timestamp
    # fields while one-shot consumer expectations remain unmodified.
    root=Path(__file__).resolve().parents[1]
    for f in (
        "scripts/spot_v4_unified_opportunity_v1.py",
        "scripts/spot_v4_unified_market_context_v1.py",
        "scripts/spot_v4_unified_invalidation_research_v1.py",
        "scripts/spot_v4_unified_generation_requalification_v1.py",
    ):
        assert "path.chmod(0o644)" in (root/f).read_text()
    market=(root/"screener_v33/spot_v4/unified_market_context_v1.py").read_text()
    assert '"observed_at": _iso(observed)' in market
    natural=(root/"scripts/ops/spot_v4_s8_p1_stage_v2_natural_once_20261013.py").read_text()
    assert '"observed_at" if folder==' in natural
    assert "(0o600,0o644)" in natural
