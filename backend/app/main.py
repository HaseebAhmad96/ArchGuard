import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from app.api.routes.audits import router as audits_router
from app.api.routes.comparisons import router as comparisons_router
from app.api.routes.health import router as health_router
from app.core.config import Settings
from app.core.rate_limits import AuditLimits
from app.providers.base import AuditError
from app.providers.groq import GroqProvider

settings = Settings()
logging.basicConfig(level=settings.log_level)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    key = settings.groq_api_key
    if not settings.live_audits_enabled or not key or not key.get_secret_value().strip():
        yield
        return
    async with httpx.AsyncClient() as client:
        app.state.provider = GroqProvider(client, key, settings.llm_model)
        try:
            yield
        finally:
            app.state.provider = None


app = FastAPI(title="ArchGuard API", version="0.1.0", lifespan=lifespan)
app.state.provider = None
app.state.embedding_model = settings.embedding_model
app.state.database_configured = bool(settings.database_url)
app.state.audit_limits = AuditLimits()
app.include_router(comparisons_router, prefix="/api/v1")
app.include_router(health_router, prefix="/api/v1")
app.include_router(audits_router, prefix="/api/v1")


@app.exception_handler(AuditError)
async def audit_error(request: Request, error: AuditError) -> JSONResponse:
    headers = {"Retry-After": str(error.retry_after)} if error.retry_after else {}
    return JSONResponse({"detail": error.code}, status_code=error.status, headers=headers)


@app.exception_handler(RequestValidationError)
async def validation_error(request: Request, error: RequestValidationError) -> JSONResponse:
    # Exclude input values and context from FastAPI's default validation response.
    details = [{key: issue[key] for key in ("loc", "msg", "type")} for issue in error.errors()]
    return JSONResponse({"detail": details}, status_code=422)
