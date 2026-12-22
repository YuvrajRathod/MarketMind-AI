import os

from typing import Literal, Any
from uuid import UUID

from fastapi import APIRouter, Depends, Query, HTTPException
from pydantic import BaseModel, Field

from marketmind_ai.repositories.user_repository import (
    get_or_create_user,
)

from marketmind_ai.services.memory_service import (
    get_all_preferences,
    save_preference,
    delete_preference,
)

from marketmind_ai.services.watchlist_service import (
    add_to_watchlist,
    get_watchlist,
    remove_from_watchlist,
)

from marketmind_ai.services.research_history_service import (
    get_research_history,
    delete_research,
)

from marketmind_ai.services.personalization_service import (
    build_personalized_context,
)

from marketmind_ai.services.alert_service import (
    create_alert,
    get_alerts,
    deactivate_alert,
)

from marketmind_ai.services.alert_monitoring_service import (
    monitor_alerts,
)

from marketmind_ai.services.daily_report_service import (
    generate_daily_report,
)


router = APIRouter(
    prefix="/api/v1",
    tags=["User & Personalization"],
)


def get_current_user():

    username = os.getenv(
        "MARKETMIND_USERNAME",
        "yuvraj",
    )

    return get_or_create_user(username)


class WatchlistRequest(BaseModel):

    symbol: str = Field(min_length=1, max_length=200)

    asset_type: Literal["STOCK", "IPO"] = "STOCK"

    company_name: str | None = Field(
        default=None,
        max_length=255,
    )

    notes: str | None = Field(
        default=None,
        max_length=1000,
    )


class PreferenceRequest(BaseModel):

    value: Any


class AlertRequest(BaseModel):

    alert_type: Literal[
        "STOCK_PRICE_ABOVE",
        "STOCK_PRICE_BELOW",
        "IPO_GMP_ABOVE",
        "IPO_CLOSING_SOON",
        "IPO_SUBSCRIPTION_ABOVE",
    ]

    symbol: str = Field(min_length=1, max_length=200)

    threshold: float = Field(allow_inf_nan=False)


@router.get("/profile")
def profile(user: dict = Depends(get_current_user)):

    return user


@router.get("/context")
def user_context(user: dict = Depends(get_current_user)):

    return build_personalized_context(user["user_id"])


@router.get("/preferences")
def preferences(user: dict = Depends(get_current_user)):

    return {
        "status": "success",
        "preferences": get_all_preferences(user["user_id"]),
    }


@router.put("/preferences/{key}")
def update_preference(
    key: str,
    request: PreferenceRequest,
    user: dict = Depends(get_current_user),
):

    try:

        return save_preference(
            user["user_id"],
            key,
            request.value,
        )

    except ValueError as exc:

        raise HTTPException(400, detail=str(exc))


@router.delete("/preferences/{key}")
def remove_preference(
    key: str,
    user: dict = Depends(get_current_user),
):

    return delete_preference(user["user_id"], key)


@router.get("/watchlist")
def list_watchlist(
    asset_type: Literal["ALL", "STOCK", "IPO"] = "ALL",
    user: dict = Depends(get_current_user),
):

    return get_watchlist(
        user["user_id"],
        asset_type,
    )


@router.post("/watchlist")
def add_watchlist(
    request: WatchlistRequest,
    user: dict = Depends(get_current_user),
):

    try:

        return add_to_watchlist(
            user_id=user["user_id"],
            **request.model_dump(),
        )

    except ValueError as exc:

        raise HTTPException(400, detail=str(exc))


@router.delete("/watchlist")
def delete_watchlist(
    symbol: str = Query(..., min_length=1, max_length=200),
    asset_type: Literal["STOCK", "IPO"] = "STOCK",
    user: dict = Depends(get_current_user),
):

    return remove_from_watchlist(
        user["user_id"],
        symbol,
        asset_type,
    )


@router.get("/history")
def history(
    research_type: str = Query("ALL", max_length=50),
    limit: int = Query(10, ge=1, le=100),
    offset: int = Query(0, ge=0),
    user: dict = Depends(get_current_user),
):

    return get_research_history(
        user_id=user["user_id"],
        research_type=research_type,
        limit=limit,
        offset=offset,
    )


@router.delete("/history/{research_id}")
def remove_history(
    research_id: UUID,
    user: dict = Depends(get_current_user),
):

    return delete_research(
        user["user_id"],
        str(research_id),
    )


@router.get("/alerts")
def list_alerts(
    active_only: bool = False,
    user: dict = Depends(get_current_user),
):

    return get_alerts(
        user["user_id"],
        active_only,
    )


@router.post("/alerts")
def add_alert(
    request: AlertRequest,
    user: dict = Depends(get_current_user),
):

    try:

        return create_alert(
            user_id=user["user_id"],
            **request.model_dump(),
        )

    except ValueError as exc:

        raise HTTPException(400, detail=str(exc))


@router.delete("/alerts/{alert_id}")
def remove_alert(
    alert_id: UUID,
    user: dict = Depends(get_current_user),
):

    return deactivate_alert(
        user["user_id"],
        str(alert_id),
    )


@router.post("/alerts/check")
def check_alerts(user: dict = Depends(get_current_user)):

    return monitor_alerts(user["user_id"])


@router.post("/reports/daily")
def daily_report(user: dict = Depends(get_current_user)):

    return generate_daily_report(user["user_id"])
