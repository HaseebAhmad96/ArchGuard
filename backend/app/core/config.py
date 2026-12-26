from pathlib import Path
from typing import Literal

from pydantic import SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    live_audits_enabled: bool = False
    llm_provider: Literal["groq"] = "groq"
    llm_model: Literal["openai/gpt-oss-120b"] = "openai/gpt-oss-120b"
    groq_api_key: SecretStr | None = None
    database_url: SecretStr | None = None
    embedding_model: Literal["bge", "minilm"] = "minilm"

    model_config = SettingsConfigDict(
        env_file=(PROJECT_ROOT / ".cache/db.env", PROJECT_ROOT / ".env"),
        env_file_encoding="utf-8",
        env_ignore_empty=True,
        hide_input_in_errors=True,
        extra="ignore",
    )
