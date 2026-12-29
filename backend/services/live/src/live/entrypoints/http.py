from typing import Any

from fastapi import APIRouter, FastAPI
from yaviene_platform.http import install_health, install_problem_handlers

from live.entrypoints.operations import install_operation_errors


def create_app(*routers: APIRouter, **options: Any) -> FastAPI:
    app = FastAPI(title="Live", version="1.0.0", **options)
    install_problem_handlers(app)
    install_operation_errors(app)
    install_health(app)
    for router in routers:
        app.include_router(router)
    return app
