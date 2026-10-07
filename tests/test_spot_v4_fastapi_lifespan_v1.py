from __future__ import annotations

import asyncio
from pathlib import Path

import spot_v4_web.app as app_module

ROOT = Path(__file__).resolve().parents[1]


def test_fastapi_lifecycle_uses_lifespan_not_deprecated_on_event() -> None:
    source = (ROOT / "spot_v4_web" / "app.py").read_text(encoding="utf-8")

    assert "from contextlib import asynccontextmanager" in source
    assert "lifespan=_app_lifespan" in source
    assert '@app.on_event("startup")' not in source
    assert '@app.on_event("shutdown")' not in source
    assert app_module.app.router.lifespan_context is app_module._app_lifespan


def test_lifespan_starts_and_stops_focused_observer_exactly_once(monkeypatch) -> None:
    calls: list[str] = []

    monkeypatch.setattr(
        app_module,
        "_start_focused_position_observer",
        lambda: calls.append("start"),
    )
    monkeypatch.setattr(
        app_module,
        "_stop_focused_position_observer",
        lambda: calls.append("stop"),
    )

    async def exercise() -> None:
        assert calls == []
        async with app_module._app_lifespan(app_module.app):
            assert calls == ["start"]
        assert calls == ["start", "stop"]

    asyncio.run(exercise())


def test_lifespan_cleanup_runs_when_context_body_raises(monkeypatch) -> None:
    calls: list[str] = []

    monkeypatch.setattr(
        app_module,
        "_start_focused_position_observer",
        lambda: calls.append("start"),
    )
    monkeypatch.setattr(
        app_module,
        "_stop_focused_position_observer",
        lambda: calls.append("stop"),
    )

    async def exercise() -> None:
        try:
            async with app_module._app_lifespan(app_module.app):
                assert calls == ["start"]
                raise RuntimeError("synthetic-test-exit")
        except RuntimeError as exc:
            assert str(exc) == "synthetic-test-exit"

    asyncio.run(exercise())
    assert calls == ["start", "stop"]


def test_observer_start_is_idempotent_and_shutdown_joins(monkeypatch) -> None:
    starts: list[str] = []
    joins: list[float | None] = []

    class FakeThread:
        def __init__(self, *, target, name, daemon):
            self.target = target
            self.name = name
            self.daemon = daemon
            self._alive = False

        def start(self):
            starts.append(self.name)
            self._alive = True

        def is_alive(self):
            return self._alive

        def join(self, timeout=None):
            joins.append(timeout)
            self._alive = False

    monkeypatch.setattr(app_module.threading, "Thread", FakeThread)
    monkeypatch.setattr(app_module, "_FOCUSED_OBSERVER_THREAD", None)
    app_module._FOCUSED_OBSERVER_STOP.set()

    app_module._start_focused_position_observer()
    first_thread = app_module._FOCUSED_OBSERVER_THREAD

    assert first_thread is not None
    assert first_thread.is_alive() is True
    assert app_module._FOCUSED_OBSERVER_STOP.is_set() is False
    assert starts == ["spot-v4-focused-position-observer"]

    app_module._start_focused_position_observer()
    assert app_module._FOCUSED_OBSERVER_THREAD is first_thread
    assert starts == ["spot-v4-focused-position-observer"]

    app_module._stop_focused_position_observer()
    assert app_module._FOCUSED_OBSERVER_STOP.is_set() is True
    assert joins == [3.0]
    assert first_thread.is_alive() is False
