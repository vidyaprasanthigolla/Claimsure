from __future__ import annotations

from collections import defaultdict, deque
from contextlib import asynccontextmanager
import time
from uuid import uuid4

from fastapi import FastAPI, Request, Response, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.v1.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import app_logger, configure_logging, request_id_ctx


class InMemoryRateLimiter:
    """Simple sliding-window per-IP rate limiter for API protection."""

    def __init__(self, requests_per_minute: int) -> None:
        self.limit = requests_per_minute
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def allow(self, client_key: str) -> bool:
        if self.limit <= 0:
            return True
        now = time.monotonic()
        window_start = now - 60.0
        bucket = self._hits[client_key]
        while bucket and bucket[0] < window_start:
            bucket.popleft()
        if len(bucket) >= self.limit:
            return False
        bucket.append(now)
        return True


rate_limiter = InMemoryRateLimiter(settings.RATE_LIMIT_PER_MINUTE)


@asynccontextmanager
async def lifespan(_: FastAPI):
    configure_logging()
    settings.upload_path.mkdir(parents=True, exist_ok=True)
    app_logger.info(
        "Starting %s v%s in %s mode",
        settings.APP_NAME,
        settings.APP_VERSION,
        settings.ENVIRONMENT,
    )
    yield
    app_logger.info("Shutting down %s", settings.APP_NAME)


def create_application() -> FastAPI:
    app = FastAPI(
        title=f"{settings.APP_NAME} – Insurance Claims Processing & Management API",
        version=settings.APP_VERSION,
        description=(
            "Portfolio-grade REST API simulating an insurance claims processing workflow "
            "with role-based access control, configurable eligibility checks, document "
            "management, reviewer assignment, audit logging, and Pandas reporting."
        ),
        docs_url="/docs",
        redoc_url="/redoc",
        openapi_url="/openapi.json",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.BACKEND_CORS_ORIGINS,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def request_context_and_rate_limit_middleware(
        request: Request, call_next
    ) -> Response:
        req_id = request.headers.get("X-Request-ID") or uuid4().hex[:12]
        token = request_id_ctx.set(req_id)
        start = time.perf_counter()

        client_ip = request.client.host if request.client else "unknown"
        if not rate_limiter.allow(client_ip):
            duration_ms = (time.perf_counter() - start) * 1000
            app_logger.warning(
                "Rate limit exceeded ip=%s path=%s duration_ms=%.2f",
                client_ip,
                request.url.path,
                duration_ms,
            )
            request_id_ctx.reset(token)
            return JSONResponse(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                content={
                    "success": False,
                    "error": {
                        "code": "RATE_LIMIT_EXCEEDED",
                        "message": "Too many requests. Please try again shortly.",
                        "details": None,
                        "request_id": req_id,
                    },
                },
                headers={"X-Request-ID": req_id},
            )

        try:
            response = await call_next(request)
            duration_ms = (time.perf_counter() - start) * 1000
            response.headers["X-Request-ID"] = req_id
            response.headers["X-Process-Time-Ms"] = f"{duration_ms:.2f}"
            app_logger.info(
                "HTTP %s %s status=%s duration_ms=%.2f",
                request.method,
                request.url.path,
                response.status_code,
                duration_ms,
            )
            return response
        finally:
            request_id_ctx.reset(token)

    register_exception_handlers(app)

    @app.get("/health", tags=["Health"], summary="Application health check")
    def health_check() -> dict[str, str]:
        return {
            "status": "healthy",
            "service": settings.APP_NAME,
            "version": settings.APP_VERSION,
            "environment": settings.ENVIRONMENT,
        }

    @app.get(
        f"{settings.API_V1_PREFIX}/health",
        tags=["Health"],
        summary="Versioned API health check",
    )
    def api_v1_health_check() -> dict[str, str]:
        return {
            "status": "healthy",
            "api_version": "v1",
            "service": settings.APP_NAME,
        }

    app.include_router(api_router, prefix=settings.API_V1_PREFIX)
    return app


app = create_application()
