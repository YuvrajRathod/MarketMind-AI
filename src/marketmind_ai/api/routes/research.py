from typing import Literal

from fastapi import APIRouter, Query, HTTPException
from pydantic import BaseModel, Field

from marketmind_ai.services.ipo_research_service import (
    get_structured_ipo_data,
)

from marketmind_ai.services.ipo_report_renderer import (
    render_ipo_report,
)

from marketmind_ai.services.financial_guardrails import (
    validate_ipo_record,
)

from marketmind_ai.services.ipo_risk_engine import (
    assess_ipo_risk,
)

from marketmind_ai.tools.stock_tools import get_stock_details
from marketmind_ai.tools.news_tools import search_financial_news

from marketmind_ai.tools.prospectus_rag_tools import (
    research_prospectus,
)


router = APIRouter(
    prefix="/api/v1",
    tags=["Financial Research"],
)


class ProspectusQuestion(BaseModel):

    company_name: str = Field(
        min_length=2,
        max_length=255,
    )

    question: str = Field(
        min_length=5,
        max_length=2000,
    )

    document_type: Literal[
        "RHP", "DRHP", "UDRHP"
    ] = "RHP"


@router.get("/ipos")
def get_ipos(
    lifecycle: Literal[
        "all", "open", "upcoming", "recently_closed"
    ] = "open",

    category: Literal[
        "all", "mainboard", "sme", "invit"
    ] = "all",

    company_name: str = Query("", max_length=255),

    include_gmp: bool = True,
    include_fundamentals: bool = False,
    include_risk: bool = False,
    include_report: bool = False,
):

    dataset = get_structured_ipo_data(
        lifecycle=lifecycle,
        category=category,
        company_name=company_name,
        include_gmp=include_gmp or include_risk,
        include_fundamentals=(
            include_fundamentals or include_risk
        ),
    )

    invalid_records = 0

    for categories in dataset.get("ipos", {}).values():

        for records in categories.values():

            for record in records:

                validation = validate_ipo_record(record)

                record["data_validation"] = validation

                if validation["status"] == "invalid":

                    invalid_records += 1
                    record["risk_assessment"] = None

                elif include_risk:

                    record["risk_assessment"] = (
                        assess_ipo_risk(record)
                    )

    dataset["invalid_records"] = invalid_records

    if invalid_records and dataset.get("status") == "success":
        dataset["status"] = "partial"

    if include_report:
        dataset["report"] = render_ipo_report(dataset)

    return dataset


@router.get("/stocks/{symbol}")
def get_stock(symbol: str):

    symbol = symbol.strip().upper()

    if (
        not symbol
        or len(symbol) > 30
        or not symbol.endswith((".NS", ".BO"))
    ):

        raise HTTPException(
            status_code=400,
            detail="Use an Indian stock symbol such as TCS.NS",
        )

    result = get_stock_details(symbol)

    if result.get("error"):

        raise HTTPException(
            status_code=502,
            detail="Stock provider data unavailable",
        )

    return {
        "status": "success",
        "data": result,
        "disclaimer": "Market data may be delayed or cached.",
    }


@router.get("/news")
def get_news(
    query: str = Query(
        ...,
        min_length=2,
        max_length=300,
    ),

    max_results: int = Query(
        5,
        ge=1,
        le=10,
    ),
):

    result = search_financial_news(
        query=query,
        max_results=max_results,
    )

    if result.get("error"):

        raise HTTPException(
            status_code=502,
            detail="News provider unavailable",
        )

    return result


@router.post("/prospectus/ask")
def ask_prospectus(request: ProspectusQuestion):

    return research_prospectus(
        company_name=request.company_name,
        question=request.question,
        document_type=request.document_type,
    )
