from typing import Any

from fastapi import FastAPI
from yaviene_platform.http import install_health, install_problem_handlers

from live.application.hub import LiveHub
from live.entrypoints.websocket import stream_router


def create_app(hub: LiveHub, **options: Any) -> FastAPI:
    app = FastAPI(title="Live", version="1.0.0", **options)
    install_problem_handlers(app)
    install_health(app)
    app.include_router(stream_router(hub))
    return app
