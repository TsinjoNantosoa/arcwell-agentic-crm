import time
import uuid
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

import httpx
import structlog
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse, Response
from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
from redis.asyncio import Redis
from sqlalchemy import text

from app.api.v1.router import api_router
from app.core.config import get_settings
from app.core.exceptions import AppError
from app.db.session import engine
from app.observability import HTTP_DURATION, HTTP_ERRORS, HTTP_REQUESTS

settings = get_settings()
structlog.configure(processors=[structlog.contextvars.merge_contextvars, structlog.processors.add_log_level, structlog.processors.TimeStamper(fmt="iso"), structlog.processors.JSONRenderer()])
logger = structlog.get_logger()


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    logger.info("application_started", environment=settings.app_env, ai_provider=settings.ai_provider, crm_provider=settings.crm_provider)
    yield
    await engine.dispose()


app = FastAPI(title=settings.app_name, version="1.0.0", description="Controlled AI integration layer for Arcwell CRM", lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.trusted_host_list)
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origin_list, allow_credentials=True, allow_methods=["GET", "POST", "PATCH", "DELETE", "OPTIONS"], allow_headers=["Authorization", "Content-Type", "X-Request-ID", "X-Correlation-ID", "X-Arcwell-Signature", "X-Organization-ID"], expose_headers=["X-Request-ID", "X-Correlation-ID"])


@app.middleware("http")
async def request_context(request: Request, call_next):  # type: ignore[no-untyped-def]
    request_id = request.headers.get("X-Request-ID") or f"req_{uuid.uuid4().hex}"
    correlation_id = request.headers.get("X-Correlation-ID") or f"corr_{uuid.uuid4().hex}"
    request.state.request_id = request_id
    request.state.correlation_id = correlation_id
    structlog.contextvars.clear_contextvars()
    structlog.contextvars.bind_contextvars(request_id=request_id, correlation_id=correlation_id)
    started = time.perf_counter()
    response = await call_next(request)
    duration = time.perf_counter() - started
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Correlation-ID"] = correlation_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "no-referrer"
    HTTP_REQUESTS.labels(request.method, request.url.path, response.status_code).inc()
    if response.status_code >= 400:
        HTTP_ERRORS.labels(request.method, request.url.path, response.status_code).inc()
    HTTP_DURATION.labels(request.method, request.url.path).observe(duration)
    logger.info("http_request", method=request.method, path=request.url.path, status=response.status_code, duration_ms=round(duration * 1000, 2))
    return response


def error_payload(request: Request, code: str, message: str, field_errors: object = None) -> dict[str, object]:
    return {
        "error": {"code": code, "message": message, "fieldErrors": field_errors},
        "requestId": getattr(request.state, "request_id", "unknown"),
        "correlationId": getattr(request.state, "correlation_id", "unknown"),
    }


@app.exception_handler(AppError)
async def app_error_handler(request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(error_payload(request, exc.code, exc.message, exc.field_errors), status_code=exc.status_code, headers={"X-Request-ID": request.state.request_id})


@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError) -> JSONResponse:
    fields = {".".join(str(value) for value in error["loc"]): error["msg"] for error in exc.errors()}
    return JSONResponse(error_payload(request, "VALIDATION_ERROR", "Request validation failed", fields), status_code=422, headers={"X-Request-ID": request.state.request_id})


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.exception("unhandled_error", error_type=type(exc).__name__)
    return JSONResponse(error_payload(request, "INTERNAL_ERROR", "An unexpected error occurred"), status_code=500, headers={"X-Request-ID": request.state.request_id})


@app.get("/health/live", tags=["Health"])
async def live() -> dict[str, str]:
    return {"status": "live"}


@app.get("/health/ready", tags=["Health"])
async def ready() -> dict[str, object]:
    checks: dict[str, str] = {}
    try:
        async with engine.connect() as connection:
            await connection.execute(text("SELECT 1"))
        checks["postgresql"] = "healthy"
    except Exception:
        checks["postgresql"] = "unavailable"
    try:
        redis = Redis.from_url(settings.redis_url)
        await redis.ping()
        await redis.aclose()
        checks["redis"] = "healthy"
    except Exception:
        checks["redis"] = "unavailable"
    try:
        async with httpx.AsyncClient(timeout=1.5) as client:
            response = await client.get(f"{settings.qdrant_url}/readyz")
        checks["qdrant"] = "healthy" if response.is_success else "degraded"
    except Exception:
        checks["qdrant"] = "unavailable"
    required = ["postgresql", "redis"] + (["qdrant"] if settings.vector_store_provider == "qdrant" else [])
    ready_status = all(checks.get(name) == "healthy" for name in required)
    providers = {
        "crm": "SIMULATED" if settings.crm_provider == "mock" else ("CONNECTED" if settings.crm_provider == "local" else "DEGRADED"),
        "ai": "SIMULATED" if settings.ai_provider == "mock" else ("DEGRADED" if settings.openai_api_key else "NOT_CONFIGURED"),
        "telephony": "SIMULATED" if settings.telephony_provider == "mock" else "DEGRADED",
        "email": "SIMULATED" if settings.email_provider == "mock" else ("DEGRADED" if settings.sendgrid_api_key else "NOT_CONFIGURED"),
        "transcription": "SIMULATED" if settings.transcription_provider == "mock" else ("DEGRADED" if settings.openai_api_key else "NOT_CONFIGURED"),
    }
    return JSONResponse({"status": "ready" if ready_status else "not_ready", "checks": checks, "providers": providers}, status_code=200 if ready_status else 503)


@app.get("/metrics", include_in_schema=False)
async def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


app.include_router(api_router, prefix=settings.api_prefix)
