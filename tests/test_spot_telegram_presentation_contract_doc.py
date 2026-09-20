from __future__ import annotations

from pathlib import Path


def test_documented_telegram_contract_matches_runtime_constants():
    root = Path(__file__).resolve().parents[1]
    text = (root / "docs" / "SPOT_TELEGRAM_PRESENTATION_CONTRACT.md").read_text(encoding="utf-8")
    for required in (
        "INDONESIAN_SIMPLE_V5_MONITORING_CONTEXT_WITH_STRICT_FIREWALL_V5_R1",
        "SPOT_V4_TELEGRAM_MONITORING_CONTEXT_V5_3",
        "HM_TELEGRAM_INDONESIAN_SIMPLE_V4",
        "HM_TELEGRAM_STRICT_SIMPLE_V5_R1",
        "🚀 PEMANTAUAN AWAL",
        "🔥 SIAP ENTRY",
        "⚙️ SISTEM",
        "presentation / observability only",
        "deployment evidence",
    ):
        assert required in text


def test_documented_contract_explicitly_forbids_rc1_debug_presentation():
    root = Path(__file__).resolve().parents[1]
    text = (root / "docs" / "SPOT_TELEGRAM_PRESENTATION_CONTRACT.md").read_text(encoding="utf-8")
    for forbidden_user_token in (
        "V4 RC1 PEMANTAUAN",
        "V4 RC1 ARMED",
        "Generation:",
        "paper signal owner aktif",
    ):
        assert forbidden_user_token in text
    assert "must not contain internal diagnostics" in text
