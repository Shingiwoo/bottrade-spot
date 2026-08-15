from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def _read(path: str) -> str:
    return (ROOT / path).read_text(encoding="utf-8")


def test_current_readme_and_release_manifest_match_active_rc1_1_baseline():
    readme = _read("README.md")
    manifest = _read("RELEASE_MANIFEST.md")
    for text in (readme, manifest):
        assert "4.0.0-rc1.1-paper" in text
        assert "4.0.0-rc1-paper" in text
        assert "2026-08-13T08:08:14Z" in text
        assert "2026-08-13T09:53:46Z" in text
        assert "851e6ed825f59e2dd470e81956a220a84fe9269d" in text
        assert "LIVE_TRADING=false" in text or "Live order access" in text
    assert "Coin Screener v3.3.35 Hardened" not in readme.splitlines()[0]


def test_documentation_policy_makes_material_doc_sync_definition_of_done():
    policy = _read("docs/DOCUMENTATION_SYNC_POLICY.md")
    for required in (
        "IMPLEMENTATION",
        "REGRESSION / CONTRACT TESTS",
        "DOCUMENTATION UPDATE",
        "EXACT SOURCE SHA",
        "DOC_IMPACT=MATERIAL",
        "CHANGELOG.md",
        "README.md",
        "RELEASE_MANIFEST.md",
        "A code/config/runtime change is not complete because tests pass",
        "not deploy-ready",
    ):
        assert required in policy
    assert "DOC_IMPACT=NONE` is not valid for a code/config/script/runtime change" in policy


def test_readme_links_current_operational_docs():
    readme = _read("README.md")
    for required in (
        "docs/ARCHITECTURE.md",
        "docs/DOCUMENTATION_SYNC_POLICY.md",
        "docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md",
        "docs/SPOT_STORAGE_LAYOUT_V1.md",
        "RELEASE_MANIFEST.md",
        "CHANGELOG.md",
    ):
        assert required in readme


def test_telegram_contract_documents_user_status_meanings():
    text = _read("docs/SPOT_TELEGRAM_PRESENTATION_CONTRACT.md")
    for required in (
        "📌 ARTI STATUS SIGNAL",
        "🔵 MENUNGGU TRIGGER",
        "🟠 MENUNGGU KONFIRMASI",
        "🔥 SIAP ENTRY #<SIGNAL_ID>",
        "Belum disarankan entry",
        "Belum entry sampai status berubah menjadi SIAP ENTRY",
        "bukan izin live order",
    ):
        assert required in text


def test_pr_template_requires_documentation_and_exact_sha():
    text = _read(".github/pull_request_template.md")
    for required in (
        "DOC_IMPACT=MATERIAL",
        "CHANGELOG.md",
        "README.md",
        "RELEASE_MANIFEST.md",
        "SOURCE_GIT_SHA=",
        "no blind `git pull`",
        "not deploy-ready",
    ):
        assert required in text


def test_architecture_and_cutover_docs_preserve_strategy_cohort_continuity():
    architecture = _read("docs/ARCHITECTURE.md")
    cutover = _read("docs/SPOT_V4_RC1_VERSIONED_PAPER_CUTOVER.md")
    upgrade = _read("docs/SPOT_V4_0_0_UPGRADE_PLAN.md")
    for text in (architecture, cutover, upgrade):
        assert "2026-08-13T08:08:14Z" in text
        assert "2026-08-13T09:53:46Z" in text
        assert "4.0.0-rc1.1-paper" in text
        assert "4.0.0-rc1-paper" in text
    assert "COHORT_RESET          = NO" in cutover or "COHORT_RESET=NO" in cutover
    assert "FINAL_LIVE_PROMOTION=HOLD" in upgrade.replace(" ", "")


def test_storage_doc_identifies_only_rc1_1_as_active_runtime():
    storage = _read("docs/SPOT_STORAGE_LAYOUT_V1.md")
    assert "/home/coin_screener_v4_0_0_rc1_1" in storage
    assert "ACTIVE frozen V4 runtime" in storage
    assert "/home/coin_screener_v4_0_0_rc1" in storage
    assert "previous RC1 runtime / rollback history" in storage
    assert "/mnt/spot/ext/tmp" in storage
    assert "/mnt/spot/backup" in storage
