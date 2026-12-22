from typing import Literal

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field, field_validator

from marketmind_ai.api.routes.user import get_current_user

from marketmind_ai.agents.supervisor import analyze_market

from marketmind_ai.services.personalized_research_service import (
    build_personalized_query,
    record_research_safely,
)

from marketmind_ai.services.prospectus_ingestion_service import (
    ingest_prospectus,
)


router = APIRouter(
    prefix="/api/v1",
    tags=["Agentic Research"],
)


class ResearchRequest(BaseModel):

    query: str = Field(
        min_length=3,
        max_length=3000,
    )

    personalize: bool = True

    @field_validator("query", mode="before")
    @classmethod
    def normalize_query(cls, value):

        return value.strip() if isinstance(value, str) else value


class ProspectusIngestionRequest(BaseModel):

    company_name: str = Field(
        min_length=2,
        max_length=255,
    )

    document_type: Literal[
        "RHP", "DRHP", "UDRHP"
    ] = "RHP"

    force_refresh: bool = False

    @field_validator("company_name", mode="before")
    @classmethod
    def normalize_company(cls, value):

        return value.strip() if isinstance(value, str) else value


@router.post("/research")
def research(
    request: ResearchRequest,
    user: dict = Depends(get_current_user),
):

    user_id = user["user_id"]

    try:

        query = request.query

        if request.personalize:

            query = build_personalized_query(
                request.query,
                user_id,
            )

        result = analyze_market(
            query=query,
            display=False,
            routing_query=request.query,
        )

        result["query"] = request.query
        result["personalized"] = request.personalize

        record_research_safely(
            user_id=user_id,
            query=request.query,
            response=result,
            status=result["status"],
        )

        return result

    except Exception:

        record_research_safely(
            user_id=user_id,
            query=request.query,
            status="error",
        )

        raise


@router.post("/prospectus/ingest")
def ingest(
    request: ProspectusIngestionRequest,
    user: dict = Depends(get_current_user),
):

    return ingest_prospectus(
        company_name=request.company_name,
        document_type=request.document_type,
        force_refresh=request.force_refresh,
    )
