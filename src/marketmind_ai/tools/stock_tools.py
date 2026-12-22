from marketmind_ai.core.observability import track_operation
from marketmind_ai.core.resilience import resilient_provider
from marketmind_ai.core.cache_decorator import cached_provider

import yfinance as yf


@track_operation("stock_provider")
@cached_provider("stock", ttl_seconds=300)
@resilient_provider("yahoo", min_interval=1, max_attempts=2)
def get_stock_details(symbol: str) -> dict:
    """Fetch stock price, valuation and fundamental data.

    Args:
        symbol: Yahoo Finance ticker, e.g. TCS.NS,
                INFY.NS or RELIANCE.NS.
    """
    try:
        ticker = yf.Ticker(symbol.upper().strip())
        info = ticker.info

        if not info.get("regularMarketPrice") and not info.get("currentPrice"):
            return {"error": f"Stock price unavailable for {symbol}"}

        return {
            "symbol": symbol,
            "company": info.get("longName"),
            "currency": info.get("currency"),
            "current_price": info.get("currentPrice") or info.get("regularMarketPrice"),
            "previous_close": info.get("previousClose"),
            "market_cap": info.get("marketCap"),
            "pe_ratio": info.get("trailingPE"),
            "forward_pe": info.get("forwardPE"),
            "revenue": info.get("totalRevenue"),
            "profit_margin": info.get("profitMargins"),
            "roe": info.get("returnOnEquity"),
            "total_debt": info.get("totalDebt"),
            "52_week_high": info.get("fiftyTwoWeekHigh"),
            "52_week_low": info.get("fiftyTwoWeekLow"),
            "sector": info.get("sector"),
            "source": f"https://finance.yahoo.com/quote/{symbol}/",
            "market_timestamp": info.get("regularMarketTime"),
        }

    except Exception as exc:
        return {"error": str(exc), "symbol": symbol}
