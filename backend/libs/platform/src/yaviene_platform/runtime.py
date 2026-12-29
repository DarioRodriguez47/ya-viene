"""Runs a service on the fastest event loop its platform has."""

import asyncio
from collections.abc import Callable, Coroutine
from importlib import import_module
from importlib.util import find_spec


def run(main: Coroutine[object, object, None]) -> None:
    asyncio.run(main, loop_factory=_loop_factory())


def _loop_factory() -> Callable[[], asyncio.AbstractEventLoop] | None:
    # uvloop does not exist for Windows, where the services only run in development.
    if find_spec("uvloop") is None:
        return None
    factory: Callable[[], asyncio.AbstractEventLoop] = import_module("uvloop").new_event_loop
    return factory
