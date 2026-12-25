import asyncio

from httpx import ASGITransport, AsyncClient, Response

from app.main import app


async def get(path: str) -> Response:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
        return await client.get(path)


def test_health() -> None:
    response = asyncio.run(get("/api/v1/health"))

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "archguard"}


def test_openapi_contains_health_route() -> None:
    response = asyncio.run(get("/openapi.json"))

    assert response.status_code == 200
    assert "/api/v1/health" in response.json()["paths"]


def test_swagger_documentation() -> None:
    response = asyncio.run(get("/docs"))

    assert response.status_code == 200
    assert "Swagger UI" in response.text
