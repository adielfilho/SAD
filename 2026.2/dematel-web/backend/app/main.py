"""Aplicação principal FastAPI para o método DEMATEL (clássico e hierárquico)."""

from __future__ import annotations

import os

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.classic import router as classic_router
from app.api.hierarchical import router as hierarchical_router
from app.api.io import router as io_router
from app.core.exceptions import DematelCoreError

APP_VERSION = "0.1.0"


def _get_allowed_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000")
    origins = [origin.strip() for origin in raw.split(",") if origin.strip()]
    return origins or ["http://localhost:3000"]


def create_app() -> FastAPI:
    app = FastAPI(
        title="DEMATEL Web API",
        description=(
            "API sem estado para análise multicritério DEMATEL clássico "
            "(Si et al., 2018) e hierárquico com super matriz IDR (Du & Li, 2021)."
        ),
        version=APP_VERSION,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=_get_allowed_origins(),
        allow_credentials=False,
        allow_methods=["GET", "POST", "OPTIONS"],
        allow_headers=["Content-Type", "Accept"],
    )

    @app.exception_handler(DematelCoreError)
    async def handle_dematel_core_error(
        _request: Request, exc: DematelCoreError
    ) -> JSONResponse:
        payload: dict[str, str] = {"code": exc.code, "message": exc.message}
        if exc.field is not None:
            payload["field"] = exc.field
        return JSONResponse(status_code=422, content=payload)

    @app.exception_handler(RequestValidationError)
    async def handle_pydantic_validation_error(
        _request: Request, exc: RequestValidationError
    ) -> JSONResponse:
        errors = exc.errors()
        first = errors[0] if errors else {}
        loc = ".".join(str(part) for part in first.get("loc", [])) or None
        msg = first.get("msg", "Dados de entrada inválidos.")
        return JSONResponse(
            status_code=422,
            content={
                "code": "INVALID_REQUEST",
                "message": f"Erro de validação nos dados enviados: {msg}",
                **({"field": loc} if loc else {}),
            },
        )

    @app.get("/health", tags=["Saúde"])
    async def health() -> dict[str, str]:
        return {"status": "ok", "version": APP_VERSION}

    app.include_router(classic_router)
    app.include_router(hierarchical_router)
    app.include_router(io_router)

    return app


app = create_app()
