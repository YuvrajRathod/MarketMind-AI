
from datetime import date, datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, HttpUrl, model_validator


class IPOData(BaseModel):

    # Basic IPO details
    company_name: str = Field(min_length=1)
    symbol: str | None = None

    category: Literal["MAINBOARD", "SME", "INVIT"]
    exchange: Literal["NSE", "BSE", "BOTH"] | None = None

    issue_type: str | None = None
    issue_size_shares: int | None = Field(default=None, gt=0)
    exchange_status: str | None = None

    # Important dates
    opening_date: date | None = None
    closing_date: date | None = None
    allotment_date: date | None = None
    refund_date: date | None = None
    demat_date: date | None = None
    listing_date: date | None = None

    # Price and investment details
    price_band_min: Decimal | None = Field(default=None, gt=0)
    price_band_max: Decimal | None = Field(default=None, gt=0)
    lot_size: int | None = Field(default=None, gt=0)
    minimum_lots: int | None = Field(default=None, gt=0)

    # Grey Market Premium
    gmp: Decimal | None = None
    gmp_updated_at: datetime | None = None

    # Subscription details
    retail_subscription: Decimal | None = Field(
        default=None, ge=0
    )

    nii_subscription: Decimal | None = Field(
        default=None, ge=0
    )

    qib_subscription: Decimal | None = Field(
        default=None, ge=0
    )

    total_subscription: Decimal | None = Field(
        default=None, ge=0
    )

    consolidated_subscription: Decimal | None = Field(
        default=None, ge=0
    )

    # Source and verification details
    source_urls: list[HttpUrl] = Field(min_length=1)
    retrieved_at: datetime
    verified: bool = False

    # Data validation
    @model_validator(mode="after")
    def validate_ipo(self):

        if self.opening_date and self.closing_date:
            if self.closing_date < self.opening_date:
                raise ValueError("Invalid IPO date range")

        if self.price_band_min and self.price_band_max:
            if self.price_band_max < self.price_band_min:
                raise ValueError("Invalid price band")

        return self

    # IPO lifecycle status
    def get_status(self, today: date) -> str:

        if not self.verified:
            return "UNVERIFIED"

        if not self.opening_date or not self.closing_date:
            return "UNKNOWN"

        if today < self.opening_date:
            return "UPCOMING"

        if today == self.closing_date:
            return "CLOSING_TODAY"

        if self.opening_date <= today < self.closing_date:
            return "OPEN"

        if self.listing_date and today >= self.listing_date:
            return "LISTING_DATE_REACHED"

        return "CLOSED"
