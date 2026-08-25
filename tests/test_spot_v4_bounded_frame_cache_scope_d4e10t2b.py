from __future__ import annotations

import ast
from datetime import datetime, timezone
from pathlib import Path
from types import SimpleNamespace

from screener_v33.spot_v4 import (
    incremental_generation_frame_cache_v1 as CACHE,
)


ROOT = Path(__file__).resolve().parents[1]


class Scope:
    def __init__(
        self,
        allowed=(),
        *,
        full=False,
    ):
        self.allowed = {
            str(symbol).upper()
            for symbol in allowed
        }
        self.full = bool(full)

    def contains(
        self,
        symbol: str,
    ) -> bool:
        return (
            self.full
            or
            str(symbol).upper()
            in self.allowed
        )


class InvalidScope:
    pass


def make_live(calls):
    def canonical(
        client,
        symbol,
        start_at,
        end_at,
    ):
        calls.append(
            str(symbol).upper()
        )

        return (
            {
                "canonical_symbol":
                    str(symbol).upper(),
            },
            [
                "CANONICAL_SENTINEL",
            ],
        )

    return SimpleNamespace(
        REPLAY=SimpleNamespace(
            v6=SimpleNamespace(
                _fetch_frames=canonical,
            )
        )
    )


def enable(
    monkeypatch,
    tmp_path,
):
    monkeypatch.setenv(
        "SPOT_V4_INCREMENTAL_OWNER_FRAME_CACHE_ENABLED",
        "1",
    )

    monkeypatch.setenv(
        "SPOT_V4_INCREMENTAL_OWNER_FRAME_CACHE_VERIFY_PARITY",
        "0",
    )

    monkeypatch.setenv(
        "SPOT_V4_RUNTIME_ROOT",
        str(tmp_path),
    )


def window():
    at = datetime(
        2026,
        8,
        25,
        0,
        0,
        tzinfo=timezone.utc,
    )

    return (
        at,
        at,
    )


def test_nonmember_bypasses_cache_without_cache_side_effects(
    monkeypatch,
    tmp_path,
):
    enable(
        monkeypatch,
        tmp_path,
    )

    calls = []
    live = make_live(calls)

    CACHE.install(
        live,
        selection=Scope(
            {
                "ONGUSDT",
            }
        ),
    )

    start_at, end_at = window()

    frames, errors = (
        live.REPLAY.v6._fetch_frames(
            object(),
            "NOTCANARYUSDT",
            start_at,
            end_at,
        )
    )

    assert calls == [
        "NOTCANARYUSDT",
    ]

    assert frames == {
        "canonical_symbol":
            "NOTCANARYUSDT",
    }

    assert errors == [
        "CANONICAL_SENTINEL",
    ]

    status = CACHE.status_payload()

    assert status["fetch_calls"] == 0
    assert status["cache_hit_count"] == 0
    assert status["cache_miss_count"] == 0
    assert status["cache_write_count"] == 0
    assert status["delta_fetch_call_count"] == 0
    assert status["canonical_fallback_count"] == 0
    assert status["cache_error_count"] == 0

    cache_root = (
        tmp_path
        / CACHE.CACHE_SUBDIR
    )

    assert list(
        cache_root.glob(
            "*.bin"
        )
    ) == []


def test_member_enters_existing_cache_path(
    monkeypatch,
    tmp_path,
):
    enable(
        monkeypatch,
        tmp_path,
    )

    calls = []
    live = make_live(calls)

    CACHE.install(
        live,
        selection=Scope(
            {
                "ONGUSDT",
            }
        ),
    )

    start_at, end_at = window()

    live.REPLAY.v6._fetch_frames(
        object(),
        "ONGUSDT",
        start_at,
        end_at,
    )

    status = CACHE.status_payload()

    assert calls == [
        "ONGUSDT",
    ]

    assert status["fetch_calls"] == 1
    assert status["cache_miss_count"] == 1
    assert status["cache_hit_count"] == 0
    assert status["delta_fetch_call_count"] == 0
    assert status["cache_error_count"] == 0


def test_full_scope_enters_cache_for_arbitrary_symbol(
    monkeypatch,
    tmp_path,
):
    enable(
        monkeypatch,
        tmp_path,
    )

    calls = []
    live = make_live(calls)

    CACHE.install(
        live,
        selection=Scope(
            full=True,
        ),
    )

    start_at, end_at = window()

    live.REPLAY.v6._fetch_frames(
        object(),
        "ARBITRARYUSDT",
        start_at,
        end_at,
    )

    status = CACHE.status_payload()

    assert calls == [
        "ARBITRARYUSDT",
    ]

    assert status["fetch_calls"] == 1
    assert status["cache_miss_count"] == 1
    assert status["cache_error_count"] == 0


def test_invalid_scope_fails_closed_without_patching_fetch(
    monkeypatch,
    tmp_path,
):
    enable(
        monkeypatch,
        tmp_path,
    )

    calls = []
    live = make_live(calls)

    original = (
        live.REPLAY.v6._fetch_frames
    )

    status = CACHE.install(
        live,
        selection=InvalidScope(),
    )

    assert (
        live.REPLAY.v6._fetch_frames
        is original
    )

    assert status["enabled"] is False
    assert status["cache_error_count"] == 1

    assert status["install_error"] == (
        "CACHE_SCOPE_SELECTION_CONTAINS_REQUIRED"
    )


def test_wrapper_passes_exact_runtime_selection_to_cache():
    path = (
        ROOT
        / "scripts"
        / "spot_v4_paper_rearm_rc1_1_canary_v1.py"
    )

    source = path.read_text(
        encoding="utf-8"
    )

    tree = ast.parse(
        source
    )

    matches = []

    for node in ast.walk(tree):

        if not isinstance(
            node,
            ast.Call,
        ):
            continue

        func = node.func

        if not (
            isinstance(
                func,
                ast.Attribute,
            )
            and
            isinstance(
                func.value,
                ast.Name,
            )
            and
            func.value.id
            == "FRAME_CACHE"
            and
            func.attr
            == "install"
        ):
            continue

        matches.append(
            node
        )

    assert len(matches) == 1

    call = matches[0]

    keyword = {
        item.arg:
            item.value
        for item in call.keywords
        if item.arg is not None
    }

    assert "selection" in keyword

    assert isinstance(
        keyword["selection"],
        ast.Name,
    )

    assert (
        keyword[
            "selection"
        ].id
        == "selection"
    )
