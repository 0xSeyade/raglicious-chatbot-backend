from unittest.mock import AsyncMock, patch

from fastapi.testclient import TestClient

from app.main import app


def test_database_engine_is_dispose_on_shutdown() -> None:
    with patch(
        "sqlalchemy.ext.asyncio.engine.AsyncEngine.dispose",
        new_callable=AsyncMock,
    ) as mock_dispose:
        with TestClient(app) as client:
            mock_dispose.assert_not_awaited()

        mock_dispose.assert_awaited_once()
