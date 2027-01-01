from pydantic import BaseModel, ConfigDict


class Citation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    chunk_id: str
    document_id: str
    title: str
    heading: str
    url: str
    license: str
    version: str
    sha256: str


class Passage(Citation):
    content: str
