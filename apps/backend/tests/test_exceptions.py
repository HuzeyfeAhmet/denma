import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src.core.exceptions import (
    ConflictError,
    ForbiddenError,
    NotFoundError,
    UnauthorizedError,
    ValidationError,
    register_exception_handlers,
)


def _make_app() -> FastAPI:
    app = FastAPI()
    register_exception_handlers(app)

    @app.get("/not-found")
    async def _raise_not_found():
        raise NotFoundError("Kayit bulunamadi")

    @app.get("/validation")
    async def _raise_validation():
        raise ValidationError("Gecersiz veri")

    @app.get("/unauthorized")
    async def _raise_unauthorized():
        raise UnauthorizedError("Yetkisiz")

    @app.get("/forbidden")
    async def _raise_forbidden():
        raise ForbiddenError("Erisim engellendi")

    @app.get("/conflict")
    async def _raise_conflict():
        raise ConflictError("Cakisma")

    @app.get("/boom")
    async def _raise_unexpected():
        raise RuntimeError("beklenmeyen hata")

    return app


client = TestClient(_make_app(), raise_server_exceptions=False)


@pytest.mark.parametrize(
    "path,expected_status,expected_code",
    [
        ("/not-found", 404, "NOT_FOUND"),
        ("/validation", 422, "VALIDATION_ERROR"),
        ("/unauthorized", 401, "UNAUTHORIZED"),
        ("/forbidden", 403, "FORBIDDEN"),
        ("/conflict", 409, "CONFLICT"),
    ],
)
def test_app_exceptions_return_consistent_format(path, expected_status, expected_code):
    response = client.get(path)
    assert response.status_code == expected_status
    body = response.json()
    assert body["error"]["code"] == expected_code
    assert "message" in body["error"]


def test_unhandled_exception_does_not_leak_stack_trace():
    response = client.get("/boom")
    assert response.status_code == 500
    body = response.json()
    assert body["error"]["code"] == "INTERNAL_ERROR"
    assert "RuntimeError" not in response.text
    assert "Traceback" not in response.text
