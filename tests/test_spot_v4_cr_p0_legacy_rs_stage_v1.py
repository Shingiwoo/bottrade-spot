from __future__ import annotations

from datetime import UTC, datetime, timedelta
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

import pytest

from scripts.ops.spot_v4_cr_p0_legacy_rs_stage_v1 import (
    EXPECTED_SHA, RUNNER, LIVE, patch_live, patch_runner, stage,
)

ORIGINAL = Path("/home/coin_screener_v4_0_0_rc1_1/app")
SOURCE = Path(__file__).resolve().parents[1]


@pytest.fixture
def original_app():
    if not all((ORIGINAL / x).exists() for x in EXPECTED_SHA):
        pytest.skip("Original production root source absent (VPS-scoped release gate)")
    return ORIGINAL


def test_stage_stops_if_any_original_sha_changed(tmp_path, original_app):
    fake = tmp_path / "original"
    for key in EXPECTED_SHA:
        f = fake / key
        f.parent.mkdir(parents=True, exist_ok=True)
        f.write_bytes((original_app / key).read_bytes())
    path = fake / LIVE
    path.write_text(path.read_text() + "\n# changed after review\n")
    with pytest.raises(ValueError, match="ACTIVE_SHA_CHANGED"):
        stage(original_app=fake, git_root=SOURCE, destination=tmp_path / "candidate")
    assert not (tmp_path / "candidate/manifest.json").exists()


def test_stage_is_read_only_and_changes_only_two_files(tmp_path, original_app):
    before = {key: hashlib.sha256((original_app / key).read_bytes()).hexdigest()
              for key in EXPECTED_SHA}
    target = tmp_path / "stage"
    manifest = stage(original_app=original_app, git_root=SOURCE, destination=target)
    assert manifest["authority"] == "NONE"
    assert manifest["production_mutated"] is False
    assert manifest["root_code_trust"]["deploy_allowed"] is False
    assert manifest["root_code_trust"]["status"] == "HOLD_UNTRUSTED_ROOT_SOURCE"
    assert "/home/coin_screener_v4_0_0_rc1_1/app" in manifest["root_code_trust"]["nonroot_writable_code_parents"]
    assert set(manifest["candidate_sha256"]) == {LIVE, RUNNER}
    for key, digest in before.items():
        assert hashlib.sha256((original_app / key).read_bytes()).hexdigest() == digest
        assert (target / "baseline" / key).read_bytes() == (original_app / key).read_bytes()
        assert hashlib.sha256((target / "candidate" / key).read_bytes()).hexdigest() == manifest["candidate_sha256"][key]
    original_components = sorted((original_app / "screener_v33/spot_v4").glob("capital_rotation_*.py"))
    for p in original_components:
        if p.name != Path(LIVE).name:
            assert (target / "candidate/screener_v33/spot_v4" / p.name).read_bytes() == p.read_bytes()
    with pytest.raises(ValueError, match="DESTINATION_MUST_BE_EMPTY"):
        stage(original_app=original_app, git_root=SOURCE, destination=target)


def test_source_missing_metadata_fails_closed(tmp_path, original_app):
    target = tmp_path / "stage"
    stage(original_app=original_app, git_root=SOURCE, destination=target)
    script = r'''
import json
from datetime import UTC,datetime,timedelta
from screener_v33.spot_v4.capital_rotation_live_context_v1 import build_live_context
now=datetime(2026,10,21,6,0,tzinfo=UTC)
iso=lambda d:d.isoformat().replace("+00:00","Z")
def row(symbol,offset=0,verified=True):
 t=now+timedelta(seconds=offset)
 return dict(symbol=symbol,observed_at=iso(t),market_data_as_of=iso(t),causal_boundary_verified=verified,source_cutoffs={
 "coin_closed_bar_cutoff_at":iso(t-timedelta(seconds=1)),
 "btc_closed_bar_cutoff_at":iso(t-timedelta(seconds=1))
 },relative_strength={"coin_vs_btc_1h_pct_points":2.5})
mc=dict(model="SPOT_V4_UNIFIED_MARKET_CONTEXT_V1",schema_version="1.7.0",contexts=[
 row("VALIDUSDT",-50),row("FUTUREUSDT",50),row("STALEUSDT",-901),row("NOCAUSALUSDT",-50,False),
])
micro={"rows":[]};sonar={"rows":[]}
major={"rows":[{"symbol":s} for s in ("VALIDUSDT","FUTUREUSDT","STALEUSDT","NOCAUSALUSDT")]}
r=build_live_context(unified_sonar=sonar,micro_sonar=micro,major_mover=major,unified_market_context=mc,evaluated_at=now)
out=r["rows"]
assert out["VALIDUSDT"]["rs_source_status"]=="AVAILABLE"
assert out["VALIDUSDT"]["live_rs_score"] is not None
assert out["FUTUREUSDT"]["rs_source_status"]=="FUTURE_REJECTED"
assert out["STALEUSDT"]["rs_source_status"]=="STALE_REJECTED"
assert out["NOCAUSALUSDT"]["rs_source_status"]=="CAUSAL_BOUNDARY_UNVERIFIED"
assert all(out[s]["live_rs_score"] is None for s in ["FUTUREUSDT","STALEUSDT","NOCAUSALUSDT"])
assert r["decision_authority"]=="NONE" and r["execution_effect"]=="NONE"
assert r["schema_version"]=="1.1.0"
print(json.dumps(r["rs_source_counts"],sort_keys=True))
'''
    p = subprocess.run(
        [sys.executable, "-c", script], text=True, capture_output=True,
        cwd=target / "candidate", env={**os.environ,"PYTHONPATH":str(target/"candidate")},
        check=True,
    )
    counts = json.loads(p.stdout)
    assert counts["AVAILABLE"] == 1
    assert counts["FUTURE_REJECTED"] == 1
    assert counts["STALE_REJECTED"] == 1
    assert counts["CAUSAL_BOUNDARY_UNVERIFIED"] == 1


def test_root_app_destination_cannot_be_staged(tmp_path, original_app):
    with pytest.raises(ValueError, match="PRODUCTION_DESTINATION_FORBIDDEN"):
        stage(original_app=original_app, git_root=SOURCE, destination=original_app / "scripts/cr-staging")


def test_pinned_canonical_rs_functions_still_equal_source(tmp_path, original_app):
    content = (SOURCE/LIVE).read_text()
    old = (original_app/LIVE).read_text()
    patched = patch_live(old, content)
    runner = patch_runner((original_app/RUNNER).read_text())
    assert "def _rs_source_row(" in patched
    assert "def _index_rs_sources(" in patched
    assert "unified_market_context=market_context" in runner
    assert "decision_authority" in patched and "execution_effect" in patched

def test_gate_detects_direct_writable_source_even_when_parents_readonly(tmp_path):
    import os
    from scripts.ops.spot_v4_cr_p0_legacy_rs_stage_v1 import deployment_root_trust_gate

    root = tmp_path / "app"
    scripts = root / "scripts"
    pkg = root / "screener_v33"
    subpkg = pkg / "spot_v4"
    subpkg.mkdir(parents=True)
    scripts.mkdir()
    source = subpkg / "capital_rotation_live_context_v1.py"
    source.write_text("VALUE = 1\n", encoding="utf-8")
    try:
        for path in (scripts, subpkg, pkg, root):
            path.chmod(0o555)
        report = deployment_root_trust_gate(root)
        assert report["deploy_allowed"] is False
        assert report["direct_writable_source_count"] == 1
        assert str(source) in report["direct_writable_source_examples"]
        assert report["nonroot_writable_code_parents"] == []
    finally:
        for path in (root, pkg, subpkg, scripts):
            path.chmod(0o755)


def test_gate_detects_mutable_python_cache(tmp_path):
    from scripts.ops.spot_v4_cr_p0_legacy_rs_stage_v1 import deployment_root_trust_gate

    root = tmp_path / "app"
    scripts = root / "scripts"
    cache = scripts / "__pycache__"
    pkg = root / "screener_v33"
    pkg.mkdir(parents=True)
    cache.mkdir(parents=True)
    (cache / "danger.cpython-313.pyc").write_bytes(b"not verified code")
    report = deployment_root_trust_gate(root)
    assert report["deploy_allowed"] is False
    assert report["python_or_bytecode_file_count"] == 1
    assert report["direct_writable_source_count"] == 1
    assert str(cache) in report["writable_source_directory_examples"]


def test_gate_fails_closed_for_symlink_in_original_package(tmp_path):
    from scripts.ops.spot_v4_cr_p0_legacy_rs_stage_v1 import deployment_root_trust_gate
    root = tmp_path / "app"
    pkg = root / "screener_v33"
    pkg.mkdir(parents=True)
    (root / "scripts").mkdir()
    (pkg / "link.py").symlink_to(tmp_path / "outside.py")
    report = deployment_root_trust_gate(root)
    assert report["deploy_allowed"] is False
    assert report["status"] == "HOLD_SOURCE_SYMLINK_REVIEW"
