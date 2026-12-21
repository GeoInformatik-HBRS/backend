import math
import logging

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from src.api.health import router as health_router
from src.api.reports import router as reports_router
from src.api.territory import router as territory_router
from src.bootstrap.settings import ApplicationSettings


def create_app(settings: ApplicationSettings | None = None) -> FastAPI:
    settings = settings or ApplicationSettings()
    logging.basicConfig(level=settings.log_level)
    app = FastAPI()
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_exception_handler(RequestValidationError, _validation_error_handler)
    app.include_router(health_router)
    app.include_router(reports_router)
    app.include_router(territory_router)
    return app


def _validation_error_handler(
    request: Request, exc: RequestValidationError
) -> JSONResponse:
    """FastAPI's default 422 response, but safe for NaN/Infinity input values.

    The JSON parser accepts NaN and Infinity; echoing them back in the error
    details would otherwise fail serialization and turn the 422 into a 500.
    """
    return JSONResponse(
        status_code=422,
        content={"detail": _finite(jsonable_encoder(exc.errors()))},
    )


def _finite(value):
    if isinstance(value, float) and not math.isfinite(value):
        return str(value)
    if isinstance(value, dict):
        return {key: _finite(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_finite(item) for item in value]
    return value