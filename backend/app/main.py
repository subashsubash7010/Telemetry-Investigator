"""FastAPI application entry point."""
from __future__ import annotations

import logging
import time
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .config import settings
from .database import init_db
from .routes import analyses, datasets, health, reports
from .routes import settings as settings_routes
from .utils.errors import register_exception_handlers
from .utils.logging_config import configure_logging

configure_logging()
logger = logging.getLogger("telemetry.api")


@asynccontextmanager
async def lifespan(_: FastAPI):
    settings.ensure_dirs()
    init_db()
    logger.info("Database ready at %s", settings.DATABASE_URL.split("///")[-1] if "sqlite" in settings.DATABASE_URL else "configured URL")
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description=(
        "REST API for spacecraft telemetry anomaly detection (Isolation Forest), multivariate analysis and "
        "root-cause CANDIDATE ranking. Rankings are statistical associations, not proven physical causes."
    ),
    lifespan=lifespan,
)
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
    expose_headers=["Content-Disposition"],
)
register_exception_handlers(app)


@app.exception_handler(RequestValidationError)
async def _validation_handler(_: Request, exc: RequestValidationError) -> JSONResponse:
    return JSONResponse(
        status_code=422,
        content={"error": "validation_error", "message": "The request contains invalid values.",
                 "details": jsonable_encoder(exc.errors(), custom_encoder={Exception: str})},
    )


@app.middleware("http")
async def _log_requests(request: Request, call_next):
    t0 = time.perf_counter()
    response = await call_next(request)
    logger.info("%s %s -> %s (%.0f ms)", request.method, request.url.path, response.status_code, (time.perf_counter() - t0) * 1000)
    return response


for r in (health.router, datasets.router, analyses.router, reports.router, settings_routes.router):
    app.include_router(r, prefix="/api")


@app.get("/", include_in_schema=False)
def root() -> dict:
    return {"name": settings.APP_NAME, "version": settings.APP_VERSION, "docs": "/docs", "health": "/api/health"}
