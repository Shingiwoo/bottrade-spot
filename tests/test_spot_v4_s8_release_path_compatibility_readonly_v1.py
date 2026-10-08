"""S8R-4I read-only release-path fail-closed regression tests."""
from __future__ import annotations

import contextlib
import importlib.util
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
from unittest.mock import patch

SRC = Path(__file__).resolve().parents[1] / "scripts/spot_v4_s8_release_path_compatibility_readonly_v1.py"
spec = importlib.util.spec_from_file_location("s8_release_path", SRC)
aud = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = aud
spec.loader.exec_module(aud)

def _tree(p: Path, *, mutable_import: bool = True) -> None:
    (p / "scripts").mkdir(parents=True)
    (p / "screener_v33").mkdir(parents=True)
    (p / aud.ENTRYPOINTS[0]).write_text(
        "from pathlib import Path\n"
        "import subprocess\n"
        "SOURCE = Path('/home/coin_screener_v4_0_0_rc1_1/app')\n"
        "def runner():\n"
        "  subprocess.run(['python3', 'script.py'])\n"
    )
    (p / aud.ENTRYPOINTS[1]).write_text(
        "import sys\n"
        + ("sys.path.insert(0, '/home/coin_screener_v4_0_0_rc1_1/app')\n"
           if mutable_import else "print('no absolute path')\n")
    )
    (p / "screener_v33" / "client.py").write_text("PUBLIC_ONLY = True\n")

def test_literal_classifier_does_not_treat_state_reference_as_safe_deploy():
    assert aud.classify_literal(aud.LEGACY_APP + "/scripts/x.py") == "LEGACY_MUTABLE_APP_CODE_LOOKUP"
    assert aud.classify_literal(aud.LEGACY_ROOT + "/.venv/bin/python") == "LEGACY_RUNTIME_PYTHON_LOOKUP"
    assert aud.classify_literal(aud.LEGACY_ROOT + "/research/latest.json") == "LEGACY_RUNTIME_REFERENCE_REVIEW"
    assert aud.classify_literal("/mnt/bottrade-data/market.json") == "EXTERNAL_MARKET_DATA_REFERENCE_REVIEW"
    assert aud.classify_literal("/mnt/spot/ext/tmp") == "WRITABLE_STAGING_REFERENCE_REVIEW"

def test_mutable_legacy_source_and_import_path_both_block():
    with tempfile.TemporaryDirectory(prefix="s8r4i_") as td:
        p=Path(td);_tree(p);r=aud.scan(p)
    assert r["counts"]["LEGACY_MUTABLE_APP_CODE_LOOKUP"] == 2
    assert r["counts"]["PYTHON_IMPORT_PATH_MUTATION_REVIEW"] == 1
    assert r["counts"]["DYNAMIC_EXECUTION_OR_IMPORT_REVIEW"] == 1
    assert "PROVEN_OR_POTENTIAL_MUTABLE_CODE_FALLBACK" in r["blockers"]
    assert r["deployment_acceptance"] == "NOT_AUTHORIZED"

def test_missing_entrypoints_always_block():
    with tempfile.TemporaryDirectory(prefix="s8r4i_") as td:
        r=aud.scan(Path(td))
    assert len(r["missing_paths"]) >= 2
    assert "SOURCE_TREE_SCOPE_INCOMPLETE" in r["blockers"]
    assert not r["release_ready"]

def test_incomplete_scan_is_explicit():
    with tempfile.TemporaryDirectory(prefix="s8r4i_") as td:
        p=Path(td);_tree(p);r=aud.scan(p,max_files=1)
    assert r["scan_truncated"]
    assert "SOURCE_TREE_SCOPE_INCOMPLETE" in r["blockers"]

def test_parse_failure_does_not_claim_clean():
    with tempfile.TemporaryDirectory(prefix="s8r4i_") as td:
        p=Path(td);_tree(p)
        (p/"scripts"/"invalid.py").write_text("for (\n")
        r=aud.scan(p)
    assert "scripts/invalid.py" in r["unreadable_or_parse_error"]
    assert "SOURCE_TREE_SCOPE_INCOMPLETE" in r["blockers"]

def test_no_legacy_paths_still_not_cutover_authority():
    with tempfile.TemporaryDirectory(prefix="s8r4i_") as td:
        p=Path(td);_tree(p,mutable_import=False)
        (p/aud.ENTRYPOINTS[0]).write_text("print('local only')\n")
        r=aud.scan(p)
    assert r["counts"].get("LEGACY_MUTABLE_APP_CODE_LOOKUP",0)==0
    assert r["deployment_acceptance"] == "NOT_AUTHORIZED"
    assert not r["release_ready"]

def test_scan_does_not_modify_files_or_execute_subprocess():
    with tempfile.TemporaryDirectory(prefix="s8r4i_") as td:
        p=Path(td);_tree(p)
        before = {str(f.relative_to(p)):(f.stat().st_mtime_ns, f.read_bytes()) for f in p.rglob("*.py")}
        with patch.object(aud,"_classify_ast", wraps=aud._classify_ast):
            r=aud.scan(p)
        after = {str(f.relative_to(p)):(f.stat().st_mtime_ns, f.read_bytes()) for f in p.rglob("*.py")}
    assert before==after
    assert r["runtime_mutation"] is False and r["network_or_exchange_calls"] is False

def test_cli_exit_four_even_when_no_findings():
    with tempfile.TemporaryDirectory(prefix="s8r4i_") as td:
        p=Path(td);_tree(p,mutable_import=False)
        with patch.object(sys,"argv",["audit","--source-root",str(p)]), \
             contextlib.redirect_stdout(StringIO()) as out:
            rc=aud.main()
        report=json.loads(out.getvalue())
    assert rc==4
    assert report["deployment_acceptance"]=="NOT_AUTHORIZED"


def test_hotpath_examples_are_not_hidden_by_alphabetical_source_inventory():
    with tempfile.TemporaryDirectory(prefix="s8r4i_hotpath_") as td:
        p=Path(td);_tree(p)
        for j in range(45):
            (p/"scripts"/f"aaa_early_{j:03d}.py").write_text(
                "import sys\nsys.path.insert(0, '/tmp/test')\n"
            )
        r=aud.scan(p)
    assert r["hotpath_findings"]
    assert any(x["kind"]=="LEGACY_MUTABLE_APP_CODE_LOOKUP" for x in r["hotpath_findings"])
    assert r["hotpath_evidence_is_not_execution_proof"] is True
    assert aud.ENTRYPOINTS[1] in r["selected_hotpath_candidates"]
