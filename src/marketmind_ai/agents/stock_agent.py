
from agno.agent import Agent

from marketmind_ai.core.config import get_model
from marketmind_ai.tools.stock_tools import get_stock_details


def create_stock_agent() -> Agent:
    return Agent(
        name="Stock Market Agent",
        role="Research and analyze stock market data",
        model=get_model(),
        tools=[get_stock_details],
        instructions=[
            "Specialize in Indian stock market analysis.",
            "Use tools to retrieve financial data.",
            "Use .NS for NSE and .BO for BSE stock symbols.",
            "Present financial data in tables.",
            "Always include data sources.",
            "Never invent missing financial values.",
            "Do not claim delayed prices are real-time.",
            "Clearly explain investment risks.",
        ],
        markdown=True,
    )
