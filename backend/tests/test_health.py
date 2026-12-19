import pytest
from httpx import ASGITransport, AsyncClient

from app.core.database import close_mongo_connection, connect_to_mongo
from app.main import app


@pytest.mark.asyncio
async def test_health_endpoint():
    await connect_to_mongo()
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            response = await client.get("/api/health")
        assert response.status_code == 200
        data = response.json()
        assert data["status"] == "healthy"
        assert data["database"] == "connected"
        assert data["app"] == "ApplyMate"
    finally:
        await close_mongo_connection()
