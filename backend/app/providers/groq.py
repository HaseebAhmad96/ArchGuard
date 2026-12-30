import httpx
from pydantic import BaseModel, ConfigDict, Field, SecretStr

from app.providers.base import AuditError, Completion, TransientError

MAX_COMPLETION_TOKENS = 2500


class Usage(BaseModel):
    model_config = ConfigDict(strict=True)
    prompt_tokens: int | None = Field(default=None, ge=0)
    completion_tokens: int | None = Field(default=None, ge=0)


class GroqProvider:
    name = "groq"

    def __init__(self, client: httpx.AsyncClient, api_key: SecretStr, model: str):
        self.client = client
        self.api_key = api_key
        self.model = model

    async def generate(
        self, system: str, user: str, schema: dict, *, max_tokens: int = MAX_COMPLETION_TOKENS
    ) -> Completion:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": user},
            ],
            "response_format": {
                "type": "json_schema",
                "json_schema": {"name": "architecture_review", "strict": True, "schema": schema},
            },
            "max_completion_tokens": max_tokens,
            "reasoning_effort": "low",
            "include_reasoning": False,
            "temperature": 0.2,
            "stream": False,
        }
        key = self.api_key.get_secret_value().strip()
        if not key or not key.isascii() or not key.isprintable() or " " in key:
            raise AuditError(503, "provider_access_denied")
        try:
            response = await self.client.post(
                "https://api.groq.com/openai/v1/chat/completions",
                headers={"Authorization": f"Bearer {key}"},
                json=payload,
                timeout=httpx.Timeout(25, connect=4),
            )
        except (httpx.ConnectError, httpx.ConnectTimeout):
            raise TransientError(503, "provider_unavailable") from None
        except httpx.TimeoutException:
            raise AuditError(504, "audit_timeout") from None
        except httpx.RequestError:
            raise AuditError(503, "provider_unavailable") from None

        if response.status_code == 429:
            delay = response.headers.get("retry-after", "")
            seconds = int(delay) if delay.isascii() and delay.isdigit() and len(delay) <= 8 else 60
            raise AuditError(429, "provider_rate_limited", retry_after=max(1, seconds))
        if response.status_code in (500, 502, 503, 504):
            raise TransientError(503, "provider_unavailable")
        if response.status_code in (401, 403):
            raise AuditError(503, "provider_access_denied")
        if response.status_code != 200:
            raise AuditError(502, "provider_request_failed")

        try:
            data = response.json()
            choice = data["choices"][0]
            content = choice["message"]["content"]
            usage = Usage.model_validate(data.get("usage") or {})
            if choice["finish_reason"] != "stop" or not isinstance(content, str):
                raise ValueError
        except (KeyError, IndexError, TypeError, ValueError):
            raise AuditError(502, "invalid_provider_response") from None
        return Completion(content, usage.prompt_tokens, usage.completion_tokens)
