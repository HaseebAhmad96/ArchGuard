import asyncio
from types import SimpleNamespace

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


def test_capabilities_offline(monkeypatch) -> None:
    monkeypatch.setattr("app.api.routes.health.installed", lambda revision: False)
    monkeypatch.setattr(app, "state", SimpleNamespace(provider=None, embedding_model="minilm"))
    assert asyncio.run(get("/api/v1/capabilities")).json() == {
        "live": False,
        "modes": [],
        "comparison": False,
        "shadow_verification": False,
        "description_limit": 6000,
        "embedding_tokens": 256,
    }


def test_configured_modes(monkeypatch) -> None:
    from app.retrieval.models import RANKER

    state = SimpleNamespace(provider=object(), embedding_model="bge", database_configured=False)
    monkeypatch.setattr(app, "state", state)

    monkeypatch.setattr("app.api.routes.health.installed", lambda rev: rev != RANKER[1])
    path = "/api/v1/capabilities"
    assert asyncio.run(get(path)).json()["modes"] == ["single_llm"]
    monkeypatch.setattr(app.state, "database_configured", True)
    data = asyncio.run(get(path)).json()
    assert len(data["modes"]) == 3 and data["comparison"] and data["embedding_tokens"] == 512
    assert not data["shadow_verification"]
    monkeypatch.setattr("app.api.routes.health.installed", lambda rev: True)
    data = asyncio.run(get(path)).json()
    assert len(data["modes"]) == 5 and data["shadow_verification"]
