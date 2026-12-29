from typing import Any

from fastapi import FastAPI
from yaviene_platform.http import SERVICE_TELEMETRY, install_health, install_problem_handlers

from arrivals.application.get_accuracy import GetAccuracy
from arrivals.entrypoints.bodies import AccuracyBody


def create_app(get_accuracy: GetAccuracy, **options: Any) -> FastAPI:
    app = FastAPI(title="Arrivals", version="1.0.0", telemetry=SERVICE_TELEMETRY, **options)
    install_problem_handlers(app)
    install_health(app)

    @app.get("/v1/accuracy")
    async def accuracy() -> AccuracyBody:
        return AccuracyBody.of(await get_accuracy())

    return app
