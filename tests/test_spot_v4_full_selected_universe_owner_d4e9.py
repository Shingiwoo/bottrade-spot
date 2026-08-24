from __future__ import annotations

import importlib.util
import os
from pathlib import Path
import sys

import pytest


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = (
    ROOT
    / "screener_v33"
    / "spot_v4"
    / "incremental_generation_paper_owner_runtime_v1.py"
)


def load_runtime(name: str):
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))

    spec = importlib.util.spec_from_file_location(
        name,
        MODULE_PATH,
    )

    assert spec is not None
    assert spec.loader is not None

    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)

    return module


@pytest.fixture(autouse=True)
def clean_owner_env(monkeypatch):
    monkeypatch.delenv(
        "SPOT_V4_INCREMENTAL_OWNER_CANARY_ENABLED",
        raising=False,
    )
    monkeypatch.delenv(
        "SPOT_V4_INCREMENTAL_OWNER_CANARY_SYMBOLS",
        raising=False,
    )
    monkeypatch.delenv(
        "SPOT_V4_INCREMENTAL_OWNER_FULL_SELECTED_UNIVERSE_ENABLED",
        raising=False,
    )


def test_bounded_three_symbol_canary_remains_compatible(monkeypatch):
    runtime = load_runtime(
        "d4e9_runtime_canary"
    )

    monkeypatch.setenv(
        "SPOT_V4_INCREMENTAL_OWNER_CANARY_ENABLED",
        "1",
    )
    monkeypatch.setenv(
        "SPOT_V4_INCREMENTAL_OWNER_CANARY_SYMBOLS",
        "ONGUSDT,HEMIUSDT,BOMEUSDT",
    )

    enabled, selection = (
        runtime.selection_from_environment()
    )

    assert enabled is True
    assert selection.ownership_mode == "BOUNDED_CANARY"
    assert selection.full_selected_universe is False
    assert selection.max_symbols == 3
    assert selection.enabled_symbols == (
        "ONGUSDT",
        "HEMIUSDT",
        "BOMEUSDT",
    )

    assert selection.contains("ONGUSDT")
    assert selection.contains("HEMIUSDT")
    assert selection.contains("BOMEUSDT")
    assert not selection.contains("BTCUSDT")


def test_full_selected_universe_owns_any_replay_symbol(monkeypatch):
    runtime = load_runtime(
        "d4e9_runtime_full"
    )

    monkeypatch.setenv(
        runtime.FULL_SELECTED_UNIVERSE_ENV,
        "1",
    )

    enabled, selection = (
        runtime.selection_from_environment()
    )

    assert enabled is True
    assert selection.ownership_mode == "FULL_SELECTED_UNIVERSE"
    assert selection.full_selected_universe is True
    assert selection.max_symbols == 60
    assert selection.enabled_symbols == ()

    # Dynamic universe churn must not require a fixed runner allowlist.
    for symbol in (
        "BTCUSDT",
        "ETHUSDT",
        "NEWCOINUSDT",
        "币安人生USDT",
    ):
        assert selection.contains(symbol)


def test_full_selected_universe_rejects_mixed_canary_configuration(monkeypatch):
    runtime = load_runtime(
        "d4e9_runtime_conflict"
    )

    monkeypatch.setenv(
        runtime.FULL_SELECTED_UNIVERSE_ENV,
        "1",
    )
    monkeypatch.setenv(
        "SPOT_V4_INCREMENTAL_OWNER_CANARY_ENABLED",
        "1",
    )
    monkeypatch.setenv(
        "SPOT_V4_INCREMENTAL_OWNER_CANARY_SYMBOLS",
        "ONGUSDT",
    )

    with pytest.raises(
        RuntimeError,
        match="FULL_SELECTED_UNIVERSE_CONFLICTS_WITH_CANARY_CONFIGURATION",
    ):
        runtime.selection_from_environment()


def test_full_selected_universe_rejects_hidden_fixed_allowlist(monkeypatch):
    runtime = load_runtime(
        "d4e9_runtime_hidden_allowlist"
    )

    monkeypatch.setenv(
        runtime.FULL_SELECTED_UNIVERSE_ENV,
        "1",
    )
    monkeypatch.setenv(
        "SPOT_V4_INCREMENTAL_OWNER_CANARY_SYMBOLS",
        "BTCUSDT",
    )

    with pytest.raises(
        RuntimeError,
        match="FULL_SELECTED_UNIVERSE_CONFLICTS_WITH_CANARY_CONFIGURATION",
    ):
        runtime.selection_from_environment()


def test_existing_canary_limit_remains_three(monkeypatch):
    runtime = load_runtime(
        "d4e9_runtime_canary_limit"
    )

    monkeypatch.setenv(
        "SPOT_V4_INCREMENTAL_OWNER_CANARY_ENABLED",
        "1",
    )
    monkeypatch.setenv(
        "SPOT_V4_INCREMENTAL_OWNER_CANARY_SYMBOLS",
        "AUSDT,BUSDT,CUSDT,DUSDT",
    )

    with pytest.raises(
        ValueError,
        match="CANARY_ALLOWLIST_EXCEEDS_LIMIT:4>3",
    ):
        runtime.selection_from_environment()


def test_full_owner_max_symbols_is_bounded_to_existing_sixty():
    runtime = load_runtime(
        "d4e9_runtime_max_scope"
    )

    selection = runtime.RuntimeSelection(
        enabled_symbols=(),
        max_symbols=60,
        full_selected_universe=True,
        ownership_mode="FULL_SELECTED_UNIVERSE",
    )

    runtime.validate_runtime_scope(
        selection,
        60,
    )

    with pytest.raises(
        RuntimeError,
        match="FULL_SELECTED_UNIVERSE_MAX_SYMBOLS_EXCEEDED:61>60",
    ):
        runtime.validate_runtime_scope(
            selection,
            61,
        )


def test_disabled_configuration_remains_disabled():
    runtime = load_runtime(
        "d4e9_runtime_disabled"
    )

    enabled, selection = (
        runtime.selection_from_environment()
    )

    assert enabled is False
    assert selection.ownership_mode == "BOUNDED_CANARY"
    assert selection.full_selected_universe is False
    assert selection.enabled_symbols == ()
    assert selection.max_symbols == 3
