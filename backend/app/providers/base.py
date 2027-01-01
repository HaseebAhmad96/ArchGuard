from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class Completion:
    content: str
    input_tokens: int | None = None
    output_tokens: int | None = None


class AuditError(Exception):
    """Only fixed, public error codes may cross the API boundary."""

    def __init__(self, status: int, code: str, *, retry_after: int | None = None):
        super().__init__(code)
        self.status = status
        self.code = code
        self.retry_after = retry_after


class TransientError(AuditError):
    """An upstream connection or service failure eligible for one retry."""


class LLMProvider(Protocol):
    name: str
    model: str

    async def generate(
        self, system: str, user: str, schema: dict, *, max_tokens: int = 2500
    ) -> Completion: ...
