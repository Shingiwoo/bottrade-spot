from __future__ import annotations

import importlib.util
from pathlib import Path
import sys


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "scripts" / "check_documentation_sync_v1.py"


def _load():
    spec = importlib.util.spec_from_file_location("spot_documentation_sync_checker_v1", SCRIPT)
    assert spec and spec.loader
    module = importlib.util.module_from_spec(spec)
    # Match normal Python import semantics. Python 3.14 dataclasses may resolve
    # postponed annotations through sys.modules while the class decorator runs;
    # exec_module() alone does not register a manually-created module there.
    sys.modules[spec.name] = module
    try:
        spec.loader.exec_module(module)
    except Exception:
        sys.modules.pop(spec.name, None)
        raise
    return module


def test_docs_only_change_does_not_require_material_docs():
    mod = _load()
    decision = mod.required_docs(["README.md", "docs/ARCHITECTURE.md"])
    assert decision.material is False
    assert decision.required_docs == ()


def test_generic_runtime_code_change_requires_changelog():
    mod = _load()
    decision = mod.required_docs(["screener_v33/client.py"])
    assert decision.material is True
    assert decision.required_docs == ("CHANGELOG.md",)


def test_v4_strategy_change_requires_changelog_and_canonical_governance_handles_authority():
    mod = _load()
    decision = mod.required_docs(["screener_v33/spot_v4/generation_rearm_v2.py"])
    assert decision.material is True
    assert decision.required_docs == ("CHANGELOG.md",)
    assert "MATERIAL_REPOSITORY_CHANGE" in decision.reasons


def test_telegram_change_requires_canonical_telegram_sector_doc():
    mod = _load()
    decision = mod.required_docs(["screener_v33/spot_v4/telegram_presentation.py"])
    assert set(decision.required_docs) == {
        "CHANGELOG.md",
        "docs/canonical/sectors/TELEGRAM.md",
    }
    assert "TELEGRAM_OR_PRESENTATION_CHANGE" in decision.reasons


def test_cutover_script_requires_release_manifest():
    mod = _load()
    decision = mod.required_docs(["scripts/manage_spot_v4_rc2_cutover.sh"])
    assert set(decision.required_docs) == {
        "CHANGELOG.md",
        "RELEASE_MANIFEST.md",
    }
    assert "RUNTIME_OR_DEPLOYMENT_CHANGE" in decision.reasons


def test_storage_script_requires_changelog_under_v2_sync_policy():
    mod = _load()
    decision = mod.required_docs(["scripts/check_spot_home_hygiene_v1.sh"])
    assert decision.required_docs == ("CHANGELOG.md",)

def test_pull_request_workflow_runs_fail_closed_checker():
    workflow = (ROOT / ".github" / "workflows" / "documentation-sync.yml").read_text(encoding="utf-8")
    assert "pull_request:" in workflow
    assert "fetch-depth: 0" in workflow
    assert "scripts/check_documentation_sync_v1.py" in workflow
    assert "github.event.pull_request.base.sha" in workflow
    assert "github.event.pull_request.head.sha" in workflow
