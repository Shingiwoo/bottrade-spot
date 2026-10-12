from pathlib import Path


def test_candidate_opportunity_path_flags():
    source = (Path(__file__).resolve().parents[2] / 'scripts/spot_v4_strategy_matrix_shadow_v1.py').read_text()
    for flag in ('--pure-bs-ledger', '--fresh-rotation-snapshot', '--fast-strength-snapshot'):
        assert flag in source

def test_sidecar_candidate_passes_exact_paths(monkeypatch, tmp_path):
    import importlib.util
    from pathlib import Path
    from types import SimpleNamespace
    import subprocess
    root = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location("s8_opportunity_probe", root / "scripts/spot_v4_strategy_matrix_shadow_v1.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    code = tmp_path / "immutable"
    script = code / "scripts/spot_v4_unified_opportunity_v1.py"
    script.parent.mkdir(parents=True)
    script.write_text("")
    state = Path("/var/lib/bottrade-spot-s8/bs")
    monkeypatch.setattr(mod, "_S8_UNIFIED_CODE_ROOT", code)
    monkeypatch.setattr(mod, "_s8_unified_selection", {"runtime_root": str(state)}, raising=False)
    calls = []
    def stub(argv, **kwargs):
        calls.append(argv)
        return subprocess.CompletedProcess(argv, 0, "{}", "")
    monkeypatch.setattr(mod, "subprocess", SimpleNamespace(run=stub))
    assert mod._run_unified_opportunity_sidecar(state, upstream_status="PASS")["status"] == "PASS"
    argv = calls[0]
    assert argv[argv.index("--pure-bs-ledger") + 1] == str(state / "research/spot_v4_bs_pure_discovery_refresh_v1/latest.json")
    assert argv[argv.index("--fresh-rotation-snapshot") + 1] == str(state / "research/spot_v4_bs_fresh_rotation_refresh_v1/fresh_rotation_top10_latest.json")
    assert argv[argv.index("--fast-strength-snapshot") + 1] == str(state / "research/spot_v4_fast_strength_ingress_v1/latest.json")
    assert all("/home/" not in item for item in argv)
    calls.clear()
    assert mod._run_unified_opportunity_sidecar(tmp_path, upstream_status="PASS")["status"] == "FAIL_OPEN"
    assert calls == []

def test_legacy_opportunity_preserves_child_cli_defaults(monkeypatch, tmp_path):
    import importlib.util
    from types import SimpleNamespace
    import subprocess
    root = Path(__file__).resolve().parents[2]
    spec = importlib.util.spec_from_file_location("legacy_opp_probe", root / "scripts/spot_v4_strategy_matrix_shadow_v1.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    monkeypatch.setattr(mod, "_S8_UNIFIED_CODE_ROOT", None)
    child = tmp_path / "app/scripts/spot_v4_unified_opportunity_v1.py"
    child.parent.mkdir(parents=True)
    child.write_text("")
    invoked = []
    def fake_call(args, **kwargs):
        invoked.append(args)
        return subprocess.CompletedProcess(args, 0, "{}", "")
    monkeypatch.setattr(mod, "subprocess", SimpleNamespace(run=fake_call))
    result = mod._run_unified_opportunity_sidecar(tmp_path, upstream_status="PASS")
    assert result["status"] == "PASS"
    argv = invoked[0]
    assert argv[1] == str(child)
    assert "--state-root" in argv
    assert "--pure-bs-ledger" not in argv
    assert "--fresh-rotation-snapshot" not in argv
    assert "--fast-strength-snapshot" not in argv
