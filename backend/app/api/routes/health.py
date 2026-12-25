from typing import Literal

from fastapi import APIRouter
from pydantic import BaseModel

router = APIRouter(tags=["System"])


class HealthResponse(BaseModel):
    status: Literal["ok"] = "ok"
    service: Literal["archguard"] = "archguard"


@router.get("/health", response_model=HealthResponse)
def health() -> HealthResponse:
    """Report that the API process can respond to requests."""
    return HealthResponse()
