from __future__ import annotations

import structlog
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

logger = structlog.get_logger(__name__)


class AppException(Exception):
    status_code: int = 500
    error_code: str = "INTERNAL_ERROR"

    def __init__(self, message: str, *, details: dict | None = None) -> None:
        self.message = message
        self.details = details
        super().__init__(message)


class BadRequestError(AppException):
    status_code = 400
    error_code = "BAD_REQUEST"


class NotFoundError(AppException):
    status_code = 404
    error_code = "NOT_FOUND"


class ValidationError(AppException):
    status_code = 422
    error_code = "VALIDATION_ERROR"


class UnauthorizedError(AppException):
    status_code = 401
    error_code = "UNAUTHORIZED"


class ForbiddenError(AppException):
    status_code = 403
    error_code = "FORBIDDEN"


class ConflictError(AppException):
    status_code = 409
    error_code = "CONFLICT"


class ConfigurationError(AppException):
    """Beklenen bir sunucu/ortam yapilandirmasi eksik (orn. seed data
    uygulanmamis). Kullanici hatasi degildir (500), ama genel
    'unhandled_exception' ile ayni torbaya dusmemesi icin ayri bir tur
    ve error_code tasir — loglarda/izlemede ayirt edilebilsin diye."""

    status_code = 500
    error_code = "CONFIGURATION_ERROR"


def _error_response(
    status_code: int, code: str, message: str, details: dict | None = None
) -> JSONResponse:
    return JSONResponse(
        status_code=status_code,
        content={"error": {"code": code, "message": message, "details": details}},
    )


async def app_exception_handler(request: Request, exc: AppException) -> JSONResponse:
    return _error_response(exc.status_code, exc.error_code, exc.message, exc.details)


async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    # Beklenmeyen hatalar loglanir ama kullaniciya asla stack trace gosterilmez (prod guvenligi).
    logger.error("unhandled_exception", path=request.url.path, error=str(exc), exc_info=exc)
    return _error_response(500, "INTERNAL_ERROR", "Beklenmeyen bir hata olustu.")


def register_exception_handlers(app: FastAPI) -> None:
    app.add_exception_handler(AppException, app_exception_handler)
    app.add_exception_handler(Exception, unhandled_exception_handler)
