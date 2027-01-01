import asyncio
import json

import httpx
import pytest
from pydantic import SecretStr

from app.providers.base import AuditError, TransientError
from app.providers.groq import GroqProvider
from app.services.audit_service import REVIEW_SCHEMA

MODEL = "openai/gpt-oss-120b"


async def generate(handler):
    async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
        provider = GroqProvider(client, SecretStr("test-secret"), MODEL)
        return await provider.generate("instructions", "private data", REVIEW_SCHEMA)


def test_request_and_usage(caplog):
    def handler(request):
        assert str(request.url) == "https://api.groq.com/openai/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer test-secret"
        payload = json.loads(request.content)
        assert payload["model"] == MODEL
        assert payload["max_completion_tokens"] == 2500
        assert payload["response_format"]["json_schema"]["strict"] is True
        assert "tools" not in payload
        return httpx.Response(
            200,
            json={
                "choices": [{"finish_reason": "stop", "message": {"content": "{}"}}],
                "usage": {"prompt_tokens": 23, "completion_tokens": 45},
            },
        )

    with caplog.at_level("DEBUG"):
        result = asyncio.run(generate(handler))
    assert (result.input_tokens, result.output_tokens) == (23, 45)
    assert "test-secret" not in caplog.text
    assert "private data" not in caplog.text


@pytest.mark.parametrize(
    "upstream, expected", [(401, 503), (403, 503), (429, 429), (503, 503), (400, 502), (500, 503)]
)
def test_errors_are_sanitized(upstream, expected):
    def handler(request):
        return httpx.Response(upstream, headers={"Retry-After": "17"}, text="private data")

    with pytest.raises(AuditError) as failure:
        asyncio.run(generate(handler))
    assert failure.value.status == expected
    assert isinstance(failure.value, TransientError) == (upstream >= 500)
    assert "private data" not in str(failure.value)
    if upstream == 429:
        assert failure.value.retry_after == 17


@pytest.mark.parametrize(
    "body",
    [{}, {"choices": []}, {"choices": [{"finish_reason": "length", "message": {"content": "{}"}}]}],
)
def test_malformed_or_truncated_envelope(body):
    with pytest.raises(AuditError) as failure:
        asyncio.run(generate(lambda request: httpx.Response(200, json=body)))
    assert failure.value.status == 502


def test_read_timeout():
    def handler(request):
        raise httpx.ReadTimeout("private data")

    with pytest.raises(AuditError) as failure:
        asyncio.run(generate(handler))
    assert failure.value.status == 504


@pytest.mark.parametrize("key", [" ", "invalid key", "invalid\nkey", "invalid…"])
def test_malformed_credentials_stay_local(key):
    async def request():
        transport = httpx.MockTransport(lambda _: pytest.fail("Unexpected outbound request"))
        async with httpx.AsyncClient(transport=transport) as client:
            provider = GroqProvider(client, SecretStr(key), MODEL)
            await provider.generate("instructions", "private data", REVIEW_SCHEMA)

    with pytest.raises(AuditError) as failure:
        asyncio.run(request())
    assert failure.value.code == "provider_access_denied"
