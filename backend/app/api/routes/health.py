from typing import Literal

from fastapi import APIRouter, Request
from pydantic import BaseModel

from app.retrieval.models import MODELS, RANKER, ROOT
from app.schemas.audit import Mode

router = APIRouter(tags=["System"])


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: Literal["archguard"] = "archguard"


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Report that the API process can respond to requests."""
    return HealthResponse()


class Capabilities(BaseModel):
    live: bool
    modes: list[Mode]
    comparison: bool
    shadow_verification: bool
    description_limit: int = 6000
    embedding_tokens: int


def installed(revision: str) -> bool:
    return all((ROOT / revision / name).is_file() for name in ("model.onnx", "tokenizer.json"))


@router.get("/capabilities")
def capabilities(request: Request) -> Capabilities:
    """Report configuration hints without probing the database or calling a provider."""
    state = request.app.state
    live = state.provider is not None
    modes: list[Mode] = ["single_llm"] if live else []
    if live and state.database_configured and installed(MODELS[state.embedding_model][1]):
        modes.extend(["single_llm_rag", "multi_agent_rag"])
        if installed(RANKER[1]):
            modes.extend(["single_llm_advanced", "multi_agent_advanced"])
    return Capabilities(
        live=live,
        modes=modes,
        comparison=installed(MODELS["minilm"][1]),
        shadow_verification="single_llm_advanced" in modes,
        embedding_tokens=512 if state.embedding_model == "bge" else 256,
    )
