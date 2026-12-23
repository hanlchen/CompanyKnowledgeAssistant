"""The shape every answer must have."""

from pydantic import BaseModel, ConfigDict


class Claim(BaseModel):
    model_config = ConfigDict(extra="forbid")

    text: str
    chunk_ids: list[str]
    conflict: bool


class Answer(BaseModel):
    model_config = ConfigDict(extra="forbid")

    answerable: bool
    claims: list[Claim]
