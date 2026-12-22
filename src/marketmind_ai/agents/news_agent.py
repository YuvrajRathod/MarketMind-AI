
from agno.agent import Agent

from marketmind_ai.core.config import get_model
from marketmind_ai.tools.news_tools import search_financial_news


def create_news_agent() -> Agent:
    return Agent(
        name="News and Sentiment Agent",
        role="Research financial news and analyze market sentiment",
        model=get_model(),
        tools=[search_financial_news],
        instructions=[
            "Specialize in Indian stocks, IPOs and financial news.",
            "Always search for recent news before answering.",
            "Classify sentiment as Positive, Negative or Neutral.",
            "Explain the potential market impact of each news item.",
            "Include publication dates and original source URLs.",
            "Distinguish confirmed news from speculation.",
            "Never invent news, dates or sources.",
            "Report unavailable data clearly.",
            "Keep responses concise.",
        ],
        markdown=True,
    )
