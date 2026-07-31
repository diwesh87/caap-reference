"""FastAPI application entrypoint.

`uvicorn caap.api.main:app` (or `docker compose up`) serves this. Swagger UI
is available at /docs (FastAPI's default), which is the demo's live view of
the OpenAPI contract also published statically in caap-spec/spec/openapi.yaml.
"""

from __future__ import annotations

from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from caap.api.routes import appeals, audit, benchmarks, decisions, metrics
from caap.core.config import get_settings
from caap.core.exceptions import CaapError, ResourceNotFoundError
from caap.database.session import init_db


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncGenerator[None, None]:
    await init_db()
    yield


def create_app() -> FastAPI:
    settings = get_settings()

    app = FastAPI(
        title=settings.api_title,
        description=(
            "Reference implementation of the CAAP Framework's Accountability "
            "sub-properties (Acc.1-Acc.4). Demonstration only — not a production "
            "hiring tool. See README.md for the full disclaimer."
        ),
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(decisions.router)
    app.include_router(audit.router)
    app.include_router(appeals.router)
    app.include_router(metrics.router)
    app.include_router(benchmarks.router)

    @app.exception_handler(ResourceNotFoundError)
    async def _not_found_handler(_: Request, exc: ResourceNotFoundError) -> JSONResponse:
        return JSONResponse(status_code=404, content={"detail": str(exc)})

    @app.exception_handler(CaapError)
    async def _caap_error_handler(_: Request, exc: CaapError) -> JSONResponse:
        return JSONResponse(status_code=400, content={"detail": str(exc)})

    @app.get("/health", tags=["health"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    return app


app = create_app()
