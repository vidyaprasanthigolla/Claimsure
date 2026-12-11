from __future__ import annotations

import logging
import sys
from contextvars import ContextVar
from logging.handlers import RotatingFileHandler
from pathlib import Path
from typing import Any

from app.core.config import settings

# Context variable holding the correlation/request ID for the active request.
request_id_ctx: ContextVar[str] = ContextVar("request_id", default="-")

SENSITIVE_KEYS = {
    "password",
    "hashed_password",
    "new_password",
    "secret",
    "secret_key",
    "token",
    "access_token",
    "authorization",
    "jwt",
    "file_content",
    "content",
}


class RequestIDFilter(logging.Filter):
    """Inject the current request_id into every log record."""

    def filter(self, record: logging.LogRecord) -> bool:
        record.request_id = request_id_ctx.get("-")
        return True


def sanitize_log_data(data: dict[str, Any]) -> dict[str, Any]:
    """Redact sensitive keys before writing structured fields to logs."""
    sanitized: dict[str, Any] = {}
    for key, value in data.items():
        if key.lower() in SENSITIVE_KEYS:
            sanitized[key] = "***REDACTED***"
        elif isinstance(value, dict):
            sanitized[key] = sanitize_log_data(value)
        else:
            sanitized[key] = value
    return sanitized


def configure_logging(log_dir: Path | None = None, log_level: str | None = None) -> None:
    """Configure centralized application, security, and error loggers."""
    target_dir = log_dir or settings.log_path
    target_dir.mkdir(parents=True, exist_ok=True)
    level_name = (log_level or settings.LOG_LEVEL).upper()
    numeric_level = getattr(logging, level_name, logging.INFO)

    formatter = logging.Formatter(
        fmt="%(asctime)s | %(levelname)-8s | %(name)s | request_id=%(request_id)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    req_filter = RequestIDFilter()

    root_logger = logging.getLogger("claimsure")
    root_logger.setLevel(numeric_level)
    root_logger.propagate = False

    # Avoid adding duplicate handlers when reconfigured in tests or reloads.
    root_logger.handlers.clear()

    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(numeric_level)
    console_handler.setFormatter(formatter)
    console_handler.addFilter(req_filter)

    app_file_handler = RotatingFileHandler(
        target_dir / "claimsure_app.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    app_file_handler.setLevel(numeric_level)
    app_file_handler.setFormatter(formatter)
    app_file_handler.addFilter(req_filter)

    error_file_handler = RotatingFileHandler(
        target_dir / "claimsure_error.log",
        maxBytes=5 * 1024 * 1024,
        backupCount=5,
        encoding="utf-8",
    )
    error_file_handler.setLevel(logging.ERROR)
    error_file_handler.setFormatter(formatter)
    error_file_handler.addFilter(req_filter)

    root_logger.addHandler(console_handler)
    root_logger.addHandler(app_file_handler)
    root_logger.addHandler(error_file_handler)


app_logger = logging.getLogger("claimsure.app")
error_logger = logging.getLogger("claimsure.error")
security_logger = logging.getLogger("claimsure.security")
