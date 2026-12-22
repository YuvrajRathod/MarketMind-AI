from typing import Literal

from pydantic import BaseModel, Field


class EvidenceQuote(BaseModel):

    source_id: str

    quote: str = Field(min_length=1)


class ClaimVerification(BaseModel):

    claim_id: str

    verdict: Literal[
        "SUPPORTED",
        "PARTIALLY_SUPPORTED",
        "CONTRADICTED",
        "INSUFFICIENT_EVIDENCE",
    ]

    reason: str = Field(min_length=1)

    evidence_quotes: list[EvidenceQuote] = Field(
        default_factory=list
    )


class VerificationResponse(BaseModel):

    assessments: list[ClaimVerification]
