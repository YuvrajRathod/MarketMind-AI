import logging
import re

from marketmind_ai.services.memory_service import (
    get_all_preferences,
)

from marketmind_ai.services.research_history_service import (
    save_research,
)

from marketmind_ai.core.observability import (
    track_operation,
)


logger = logging.getLogger("marketmind_ai.personalization")


def classify_research(query: str) -> str:

    patterns = {
        "PROSPECTUS": (
            r"\b(rhp|drhp|udrhp|prospectus|"
            r"objects of (?:the )?offer|ipo proceeds)\b"
        ),
        "IPO": r"\b(ipo|ipos|gmp|allotment|mainboard|sme)\b",
        "NEWS": r"\b(news|sentiment|announcement)\b",
        "STOCK": r"\b(stock|stocks|share price|valuation)\b",
    }

    for research_type, pattern in patterns.items():

        if re.search(pattern, query, re.IGNORECASE):
            return research_type

    return "GENERAL"


@track_operation("personalized_query")
def build_personalized_query(
    query: str,
    user_id: str,
) -> str:

    preferences = get_all_preferences(user_id)

    context = []

    risk = preferences.get("risk_tolerance")

    if isinstance(risk, str):

        risk = risk.strip().lower()

        if risk in {"low", "moderate", "high"}:
            context.append(f"Risk tolerance: {risk}")

    language = preferences.get("language")

    if isinstance(language, str):

        language = language.strip().lower()

        if language in {"english", "hindi", "hinglish"}:
            context.append(f"Response language: {language}")

    if not context:
        return query

    return (
        query
        + "\n\nUser preferences for presentation only:\n"
        + "\n".join(context)
        + "\nPreserve the original research scope. "
        + "Do not change verified facts, deterministic "
        + "risk scores, or financial safeguards."
    )


def record_research_safely(
    user_id: str,
    query: str,
    response: dict | None = None,
    status: str = "completed",
):

    try:

        return save_research(
            user_id=user_id,
            query=query,
            response=response,
            research_type=classify_research(query),
            status=status,
        )

    except Exception as exc:

        logger.warning(
            "Research history persistence failed",
            extra={
                "error_type": type(exc).__name__,
            },
        )

        return None
