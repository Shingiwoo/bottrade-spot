from __future__ import annotations

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def _read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")

def test_readme_and_release_manifest_match_current_paper_runtime_boundary():
    readme = _read("README.md")
    manifest = _read("RELEASE_MANIFEST.md")
    for text in (readme, manifest):
        assert "/home/coin_screener_v4_0_0_rc1_1" in text
        assert "PAPER_ONLY" in text
        assert "LIVE_TRADING" in text
        assert "BLOCK_LIVE_ORDER" in text
    assert "P2_PROFILE_CANDIDATE" in manifest
    assert "INVALIDATED" in manifest

def test_documentation_policy_matches_g0_governance_model():
    policy = _read("docs/DOCUMENTATION_SYNC_POLICY.md")
    for required in (
        "CANONICAL GOVERNANCE ALIGNED",
        "Documentation Sync",
        "Canonical Governance",
        "CANONICAL_BEHAVIOR_CHANGE: YES",
        "exact reviewed SHA",
        "deployment receipt",
        "runtime parity",
        "rollback target",
    ):
        assert required in policy

def test_readme_links_current_canonical_and_release_docs():
    readme = _read("README.md")
    for required in (
        "docs/canonical/SYSTEM_CONTRACT.md",
        "docs/canonical/SECTOR_REGISTRY.md",
        "docs/canonical/GLOBAL_INVARIANTS.md",
        "docs/canonical/DATA_CONTRACTS.md",
        "docs/canonical/CHANGE_CONTROL.md",
        "docs/ARCHITECTURE.md",
        "RELEASE_MANIFEST.md",
        "CHANGELOG.md",
    ):
        assert required in readme

def test_telegram_contract_documents_current_status_and_safety():
    text = _read("docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md")
    for required in (
        "🔵 MENUNGGU TRIGGER",
        "🟠 MENUNGGU KONFIRMASI",
        "🔥 SIAP ENTRY #<SIGNAL_ID>",
        "Not an entry signal.",
        "PAPER eligible only while Live remains hard-blocked.",
        "must not contain internal diagnostics",
    ):
        assert required in text

def test_pr_template_requires_governance_docs_and_exact_sha():
    text = _read(".github/pull_request_template.md")
    for required in (
        "DOC_IMPACT=MATERIAL",
        "CHANGELOG.md",
        "canonical sector/system contract",
        "SOURCE_GIT_SHA=",
        "no blind `git pull`",
        "runtime parity/receipt",
        "rollback target",
    ):
        assert required in text

def test_architecture_and_change_control_preserve_canonical_authority_boundary():
    architecture = _read("docs/ARCHITECTURE.md")
    change_control = _read("docs/canonical/CHANGE_CONTROL.md")
    cutover = _read("docs/SPOT_V4_RC1_VERSIONED_PAPER_CUTOVER.md")
    assert "Normative sector semantics are defined only" in architecture
    assert "HYPOTHESIS" in change_control
    assert "FORWARD_VALIDATION" in change_control
    assert "EXACT DEPLOYED GIT SHA" in change_control
    assert "DEPLOYMENT RECEIPT" in change_control
    assert "COHORT_RESET" in cutover

def test_storage_doc_identifies_only_rc1_1_as_active_runtime():
    storage = _read("docs/SPOT_STORAGE_LAYOUT_V1.md")
    assert "/home/coin_screener_v4_0_0_rc1_1" in storage
    assert "ACTIVE frozen V4 runtime" in storage
    assert "/home/coin_screener_v4_0_0_rc1" in storage
    assert "previous RC1 runtime / rollback history" in storage
    assert "/mnt/spot/ext/tmp" in storage
    assert "/mnt/spot/backup" in storage
