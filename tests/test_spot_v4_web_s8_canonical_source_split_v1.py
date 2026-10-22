"""S8 canonical Web read model: dual owner source paths, no stale mixed join."""
from pathlib import Path
from datetime import datetime,timezone
import pytest
from spot_v4_web import adapter

LEGACY=Path('/home/coin_screener_v4_0_0_rc1_1/research')
DISCOVERY=Path('/home/market-intelligence-research/fresh_rotation_top10_latest.json')
NOW=datetime(2026,10,22,3,45,tzinfo=timezone.utc)


def test_legacy_default_preserved(monkeypatch):
    monkeypatch.delenv('BS_PRESENTATION_S8_CANONICAL_READ_ONLY',raising=False)
    assert adapter._canonical_snapshot_paths(LEGACY,DISCOVERY)==(
        LEGACY,LEGACY/'spot_v4_signal_dev_paper_v1',DISCOVERY)


def test_s8_current_sources_not_legacy_spliced(monkeypatch):
    monkeypatch.setenv('BS_PRESENTATION_S8_CANONICAL_READ_ONLY','READ_ONLY')
    a,b,c=adapter._canonical_snapshot_paths(LEGACY,DISCOVERY)
    assert a==Path('/var/lib/bottrade-spot-s8/bs/research')
    assert b==Path('/var/lib/bottrade-spot-s8/paper')
    assert c==a/'spot_v4_bs_fresh_rotation_refresh_v1/fresh_rotation_top10_latest.json'
    assert not any(str(path).startswith(str(LEGACY)) for path in (a,b,c))
    assert not b.is_relative_to(a)


def test_unknown_s8_optin_never_falls_back(monkeypatch):
    monkeypatch.setenv('BS_PRESENTATION_S8_CANONICAL_READ_ONLY','LIVE')
    with pytest.raises(adapter.Unavailable,match='S8_CANONICAL_READ_MODE_INVALID'):
        adapter._canonical_snapshot_paths(LEGACY,DISCOVERY)


def test_snapshot_uses_same_s8_owner_context_not_legacy(monkeypatch):
    monkeypatch.setenv('BS_PRESENTATION_S8_CANONICAL_READ_ONLY','READ_ONLY')
    observed=[]
    class Intercepted(Exception):pass
    def record(path):
        observed.append(path)
        if len(observed)==6:raise Intercepted
        return {'model':'FIXTURE'}
    monkeypatch.setattr(adapter,'read',record)
    with pytest.raises(Intercepted):
        adapter.snapshot(LEGACY,DISCOVERY,now=NOW)
    a,b,c=adapter._canonical_snapshot_paths(LEGACY,DISCOVERY)
    assert observed[:5]==[
        a/'spot_v4_unified_opportunity_v1/latest.json',
        a/'spot_v4_canonical_bs_plan_ready_v1/latest.json',
        a/'spot_v4_canonical_bs_plan_ready_v1/ready_feed.json',
        b/'latest_status.json',
        a/'spot_v4_bs_fresh_rotation_refresh_v1/latest_summary.json',
    ]
    assert observed[5]==c
