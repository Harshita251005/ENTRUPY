import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app, API_KEY

@pytest.fixture
def anyio_backend():
    return 'asyncio'

@pytest.mark.anyio
async def test_unauthorized_access_missing_header():
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as ac:
        response = await ac.get("/api/v1/products")
    assert response.status_code == 403
    assert response.json()["detail"] == "Could not validate credentials"

@pytest.mark.anyio
async def test_unauthorized_access_wrong_key():
    headers = {"X-API-Key": "wrong-key"}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test", headers=headers) as ac:
        response = await ac.get("/api/v1/products")
    assert response.status_code == 403

@pytest.mark.anyio
async def test_get_analytics_structure():
    headers = {"X-API-Key": API_KEY}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test", headers=headers) as ac:
        response = await ac.get("/api/v1/analytics")
    assert response.status_code == 200
    data = response.json()
    assert "total_products" in data
    assert "products_by_source" in data
    assert "average_price_by_brand" in data

@pytest.mark.anyio
async def test_get_products_with_filters():
    headers = {"X-API-Key": API_KEY}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test", headers=headers) as ac:
        # Test filtering by source and price range
        response = await ac.get("/api/v1/products?source=grailed&min_price=100&max_price=5000")
    assert response.status_code == 200
    assert isinstance(response.json(), list)

@pytest.mark.anyio
async def test_get_products_invalid_limit_too_high():
    headers = {"X-API-Key": API_KEY}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test", headers=headers) as ac:
        # FastAPI Query(le=100) should return 422 if limit > 100
        response = await ac.get("/api/v1/products?limit=200")
    assert response.status_code == 422
    assert "limit" in response.text

@pytest.mark.anyio
async def test_get_products_invalid_param_type():
    headers = {"X-API-Key": API_KEY}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test", headers=headers) as ac:
        # min_price must be float/int, providing string "abc" should fail
        response = await ac.get("/api/v1/products?min_price=abc")
    assert response.status_code == 422

@pytest.mark.anyio
async def test_trigger_refresh():
    headers = {"X-API-Key": API_KEY}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test", headers=headers) as ac:
        response = await ac.post("/api/v1/refresh")
    assert response.status_code == 200
    assert response.json()["status"] == "accepted"

@pytest.mark.anyio
async def test_get_product_not_found():
    headers = {"X-API-Key": API_KEY}
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test", headers=headers) as ac:
        response = await ac.get("/api/v1/products/invalid-id-1234")
    assert response.status_code == 404
    assert response.json()["detail"] == "Product not found"
