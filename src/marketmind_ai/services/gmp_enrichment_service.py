
import re

from concurrent.futures import ThreadPoolExecutor
from urllib.parse import urlparse

from marketmind_ai.schemas.ipo import IPOData

from marketmind_ai.tools.gmp_detail_tools import (
    fetch_ipo_gmp_details,
)

from marketmind_ai.services.gmp_detail_normalizer import (
    normalize_gmp_details,
)

from marketmind_ai.services.fundamental_normalizer import (
    normalize_fundamentals,
)

from marketmind_ai.services.financial_calculator import (
    calculate_ipo_metrics,
)

from marketmind_ai.services.ipo_merger import (
    normalize_company_name,
)


GMP_BASE_URL = "https://gmptoday.in/ipo"

MAX_WORKERS = 3
MAX_GMP_AGE_DAYS = 1


def generate_gmp_url(company_name: str) -> str:

    name = company_name.lower().strip()

    name = re.sub(
        r"\b(limited|ltd|private|pvt)\b",
        "",
        name,
    )

    slug = re.sub(
        r"[^a-z0-9]+",
        "-",
        name,
    ).strip("-")

    return f"{GMP_BASE_URL}/{slug}/"


def enrich_single_ipo(
    ipo: IPOData,
    include_fundamentals: bool = False,
) -> dict:

    url = generate_gmp_url(ipo.company_name)

    result = {
        "company_name": ipo.company_name,
        "status": "unavailable",
        "source": url,
        "gmp_data": None,
        "fundamental_data": None,
        "fundamental_status": (
            "unavailable"
            if include_fundamentals
            else "not_requested"
        ),
        "financial_metrics": calculate_ipo_metrics(ipo),
    }

    try:

        raw = fetch_ipo_gmp_details(url)

        if raw["status"] != "success":

            result["error"] = (
                raw.get("error")
                or "Provider data unavailable"
            )

            return result

        domain = urlparse(
            raw.get("source", "")
        ).hostname

        if domain not in {
            "gmptoday.in",
            "www.gmptoday.in",
        }:

            result["error"] = "Unexpected provider domain"

            return result

        title = raw.get("title") or ""

        title_company = re.split(
            r"\bIPO\b",
            title,
            maxsplit=1,
            flags=re.IGNORECASE,
        )[0]

        if (
            normalize_company_name(ipo.company_name)
            != normalize_company_name(title_company)
        ):

            result["error"] = "Company identity mismatch"

            return result

        result["source"] = raw["source"]

        # Fundamental analysis using the same response
        if include_fundamentals:

            try:

                fundamentals = normalize_fundamentals(raw)

                result["fundamental_data"] = fundamentals

                result["fundamental_status"] = (
                    fundamentals["status"]
                )

            except Exception as exc:

                result["fundamental_status"] = "error"

                result["fundamental_error"] = str(exc)

        # GMP normalization
        gmp_data = normalize_gmp_details(raw)

        result["gmp_data"] = gmp_data

        if gmp_data.get("latest_gmp") is None:

            result["error"] = "Latest GMP unavailable"

            return result

        age = gmp_data.get("gmp_age_days")

        if age is None or age > MAX_GMP_AGE_DAYS:

            result["status"] = "stale"

            result["error"] = "GMP quote is outdated"

            return result

        updated_ipo = IPOData.model_validate({

            **ipo.model_dump(),

            "gmp": gmp_data["latest_gmp"],

        })

        result["status"] = gmp_data["status"]

        result["financial_metrics"] = (
            calculate_ipo_metrics(updated_ipo)
        )

        return result

    except Exception as exc:

        result["status"] = "error"

        result["error"] = str(exc)

        return result


def enrich_ipos_with_gmp(
    ipos: list[IPOData],
    include_fundamentals: bool = False,
) -> dict:

    if not ipos:

        return {
            "status": "unavailable",
            "total": 0,
            "successful": 0,
            "unavailable": 0,
            "fundamental_successful": 0,
            "results": [],
        }

    with ThreadPoolExecutor(
        max_workers=min(MAX_WORKERS, len(ipos))
    ) as executor:

        futures = [
            executor.submit(
                enrich_single_ipo,
                ipo,
                include_fundamentals,
            )
            for ipo in ipos
        ]

        results = [
            future.result()
            for future in futures
        ]

    successful = sum(

        item["status"] in {"success", "partial"}

        for item in results

    )

    fundamental_successful = sum(

        item["fundamental_status"] in {
            "success",
            "partial",
        }

        for item in results

    )

    return {

        "status": (
            "success" if successful == len(ipos)
            else "partial" if successful
            else "unavailable"
        ),

        "total": len(ipos),

        "successful": successful,

        "unavailable": len(ipos) - successful,

        "fundamental_successful": fundamental_successful,

        "results": results,

    }
