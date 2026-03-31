import pytest
from httpx import AsyncClient
from app.main import app, API_KEY

@pytest.fixture
def anyio_backend():
    return 'asyncio'

@pytest.mark.anyio
async def test_unauthorized_access():
    async with AsyncClient(app=app, base_url="http://test") as ac:
        response = await ac.get("/api/v1/products")
    assert response.status_code == 403

@pytest.mark.anyio
async def test_get_analytics_empty():
    headers = {"X-API-Key": API_KEY}
    async with AsyncClient(app=app, base_url="http://test", headers=headers) as ac:
        response = await ac.get("/api/v1/analytics")
    assert response.status_code == 200
    data = response.json()
    assert "total_products" in data
    # initially 0 because db empty
    assert data["total_products"] == 0

@pytest.mark.anyio
async def test_get_products_empty():
    headers = {"X-API-Key": API_KEY}
    async with AsyncClient(app=app, base_url="http://test", headers=headers) as ac:
        response = await ac.get("/api/v1/products")
    assert response.status_code == 200
    assert response.json() == []

@pytest.mark.anyio
async def test_trigger_refresh():
    headers = {"X-API-Key": API_KEY}
    async with AsyncClient(app=app, base_url="http://test", headers=headers) as ac:
        response = await ac.post("/api/v1/refresh")
    assert response.status_code == 200
    assert response.json()["status"] == "accepted"

@pytest.mark.anyio
async def test_get_product_not_found():
    headers = {"X-API-Key": API_KEY}
    async with AsyncClient(app=app, base_url="http://test", headers=headers) as ac:
        response = await ac.get("/api/v1/products/invalid-id")
    assert response.status_code == 404
