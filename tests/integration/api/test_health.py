from unittest.mock import AsyncMock

from fastapi.testclient import TestClient
from sqlalchemy.exc import OperationalError

# from app.api.v1.health.router import get_db_session
from app.infrastructure.database.session import get_db_session

from app.main import app


async def mock_db_session_available():
    session = AsyncMock()
    yield session


async def mock_session_unavailable():
    session = AsyncMock()
    session.execute.side_effect = OperationalError(
        "SELECT 1",
        {},
        Exception("Database connection failed"),
    )
    yield session


def test_health_check_returns_ok() -> None:
    with TestClient(app) as client:
        response = client.get("/api/v1/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_readiness_check_returns_ok_when_database_is_available() -> None:
    app.dependency_overrides[get_db_session] = mock_db_session_available

    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/health/ready")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_readiness_check_returns_503_when_database_is_unavailable() -> None:
    app.dependency_overrides[get_db_session] = mock_session_unavailable

    try:
        with TestClient(app) as client:
            response = client.get("/api/v1/health/ready")
    finally:
        app.dependency_overrides.clear()

    assert response.status_code == 503
    assert response.json() == {"detail": "Database unavailable"}
