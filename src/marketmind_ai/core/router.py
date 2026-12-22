import re


IPO_KEYWORDS = [
    "ipo",
    "gmp",
    "allotment",
    "mainboard",
    "sme",
    "invit",
    "subscription",
    "listing gain",
    "grey market",
    "rhp",
    "drhp",
    "udrhp",
    "prospectus",
    "offer for sale",
    "ofs",
    "fresh issue",
    "objects of the offer",
    "issue purpose",
    "ipo proceeds",
]

STOCK_KEYWORDS = [
    "stock",
    "listed stock",
    "share price",
    "stock price",
    "stock market",
    "equity portfolio",
]

FINANCIAL_KEYWORDS = [
    "fundamental",
    "valuation",
    "revenue",
    "profit",
    "market cap",
    "compare",
    "pe ratio",
    "debt",
    "cash flow",
]

NEWS_KEYWORDS = [
    "news",
    "sentiment",
    "announcement",
    "market update",
    "latest developments",
]


def contains_keyword(
    query: str,
    keywords: list[str],
) -> bool:

    return any(
        re.search(
            r"\b" + re.escape(keyword) + r"s?\b",
            query,
            flags=re.IGNORECASE,
        )
        for keyword in keywords
    )


def route_query(query: str) -> list[str]:

    query = query.lower().strip()

    ipo_intent = contains_keyword(
        query, IPO_KEYWORDS
    )

    stock_intent = contains_keyword(
        query, STOCK_KEYWORDS
    )

    financial_intent = contains_keyword(
        query, FINANCIAL_KEYWORDS
    )

    news_intent = contains_keyword(
        query, NEWS_KEYWORDS
    )

    selected_agents = []

    if ipo_intent:
        selected_agents.append("ipo")

    if stock_intent or (
        financial_intent and not ipo_intent
    ):
        selected_agents.append("stock")

    if news_intent:
        selected_agents.append("news")

    return selected_agents
