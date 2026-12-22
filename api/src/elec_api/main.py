"""Application factory.

Routers are imported directly: if one of them is broken the application does
not start, instead of starting with a module silently missing.
"""

from elec_engine import __version__ as engine_version
from elec_engine.core import (
    DisputedNormativeDataError,
    ElecEngineError,
    InvalidInputError,
    MissingNormativeDataError,
)
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from elec_api.messages import translate
from elec_api.routes import calculations, guided, health, project, standards
from elec_api.settings import get_settings


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="Open electrical design platform API",
        version=engine_version,
        description="IEC core with pluggable national standards. Every result is traced.",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_methods=["GET", "POST"],
        allow_headers=["*"],
    )
    app.include_router(health.router)
    app.include_router(standards.router)
    app.include_router(calculations.router)
    app.include_router(project.router)
    app.include_router(guided.router)

    @app.exception_handler(ElecEngineError)
    async def engine_error(_: Request, error: ElecEngineError) -> JSONResponse:
        status = 422 if isinstance(error, InvalidInputError) else 409
        if isinstance(error, MissingNormativeDataError):
            status = 503
        if isinstance(error, DisputedNormativeDataError):
            status = 409
        return JSONResponse(
            status_code=status,
            content={
                "error": type(error).__name__,
                "detail": str(error),
                "translations": translate(str(error)),
            },
        )

    return app


app = create_app()
