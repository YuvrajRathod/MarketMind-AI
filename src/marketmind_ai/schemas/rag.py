from typing import Literal

from pydantic import BaseModel, Field


class RAGClaim(BaseModel):

    statement: str = Field(min_length=1)

    source_ids: list[str] = Field(min_length=1)


class RAGAnswer(BaseModel):

    answer_status: Literal[
        "ANSWERED",
        "PARTIALLY_ANSWERED",
        "INSUFFICIENT_EVIDENCE",
    ]

    claims: list[RAGClaim] = Field(
        default_factory=list
    )

    missing_information: list[str] = Field(
        default_factory=list
    )

    limitations: list[str] = Field(
        default_factory=list
    )
