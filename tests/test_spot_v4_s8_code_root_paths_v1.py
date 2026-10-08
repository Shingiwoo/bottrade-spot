"""S8R-4J pure candidate path contract regression tests."""
import importlib.util
from pathlib import Path
import sys
import pytest

P = Path(__file__).resolve().parents[1] / "scripts/spot_v4_s8_code_root_paths_v1.py"
spec = importlib.util.spec_from_file_location("s8r4j", P)
mod = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = mod
spec.loader.exec_module(mod)
SHA = "0e964f822a0e43780b243b5b06d51778a0139f5d"

def scenario(tmp_path):
    base = tmp_path / "releases"
    state = tmp_path / "data"
    return mod.plan(SHA, base / SHA / "app", state, base)

def test_sha_release_is_canonical_and_not_authorized(tmp_path):
    p = scenario(tmp_path)
    assert not p["ready"]
    assert mod.lookup(p, "code", "scripts/entry.py") == p["code"]/"scripts/entry.py"
    assert mod.lookup(p, "state", "research/events.json") == p["state"]/"research/events.json"

@pytest.mark.parametrize("invalid_sha", ["main", "0e964f82", "A"*40, ""])
def test_short_or_unpinned_hash_rejected(tmp_path, invalid_sha):
    with pytest.raises(mod.PathContractError):
        mod.plan(invalid_sha, tmp_path/"releases"/SHA/"app", tmp_path/"data", tmp_path/"releases")

def test_mismatched_path_rejected(tmp_path):
    with pytest.raises(mod.PathContractError):
        mod.plan(SHA, tmp_path/"releases"/"wrong"/"app", tmp_path/"data", tmp_path/"releases")

def test_code_and_data_cannot_overlap(tmp_path):
    parent=tmp_path/"data"
    with pytest.raises(mod.PathContractError):
        mod.plan(SHA, parent/"releases"/SHA/"app", parent, parent/"releases")

def test_code_namespace_and_extension_enforced(tmp_path):
    p=scenario(tmp_path)
    for rel in ("research/data.py", "scripts/data.json"):
        with pytest.raises(mod.PathContractError):
            mod.lookup(p, "code", rel)

def test_state_cannot_be_code_namespace(tmp_path):
    p=scenario(tmp_path)
    with pytest.raises(mod.PathContractError):
        mod.lookup(p, "state", "scripts/entry.py")

def test_existing_code_symlink_rejected(tmp_path):
    p=scenario(tmp_path)
    p["code"].mkdir(parents=True)
    (p["code"]/"scripts").symlink_to(p["state"], target_is_directory=True)
    with pytest.raises(mod.PathContractError):
        mod.lookup(p, "code", "scripts/entry.py")


def test_mutable_root_symlink_alias_into_code_is_rejected(tmp_path):
    base = tmp_path / "releases"
    release = base / SHA / "app"
    release.mkdir(parents=True)
    state_alias = tmp_path / "mutable_alias"
    state_alias.symlink_to(release, target_is_directory=True)
    with pytest.raises(mod.PathContractError):
        mod.plan(SHA, release, state_alias, base)


def test_mutable_state_lookup_symlink_escape_is_rejected(tmp_path):
    p = scenario(tmp_path)
    p["state"].mkdir(parents=True)
    alias = p["state"] / "research"
    alias.symlink_to(p["code"], target_is_directory=True)
    with pytest.raises(mod.PathContractError):
        mod.lookup(p, "state", "research/latest.json")
