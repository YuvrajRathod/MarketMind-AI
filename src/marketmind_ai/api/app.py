from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from sqlalchemy import text

from marketmind_ai.database.connection import engine

from marketmind_ai.api.routes.research import (
    router as research_router,
)

from marketmind_ai.api.routes.user import (
    router as user_router,
)

from marketmind_ai.api.routes.agentic import (
    router as agentic_router,
)

from marketmind_ai.core.observability import (
    configure_logging,
    start_request,
    end_request,
    REQUEST_ID,
)


@asynccontextmanager
async def lifespan(app: FastAPI):

    logger = configure_logging()

    logger.info("MarketMind API started")

    try:
        yield
    finally:
        logger.info("MarketMind API stopped")


app = FastAPI(
    title="MarketMind AI",
    description=(
        "Multi-Agent Financial Intelligence "
        "and IPO Research Platform"
    ),
    version="1.0.0",
    lifespan=lifespan,
)


@app.middleware("http")
async def request_tracking(request, call_next):

    token = start_request()

    try:

        response = await call_next(request)

        response.headers["X-Request-ID"] = REQUEST_ID.get()

        return response

    finally:

        end_request(token)


@app.get("/", tags=["System"])
def root():

    return {
        "application": "MarketMind AI",
        "version": "1.0.0",
        "status": "running",
        "documentation": "/docs",
    }


@app.get("/health", tags=["System"])
def health_check():

    return {
        "status": "healthy",
        "service": "marketmind-api",
    }


@app.get("/ready", tags=["System"])
def readiness_check():

    try:

        with engine.connect() as connection:

            connection.execute(text("SELECT 1"))

        return {
            "status": "ready",
            "database": "connected",
        }

    except Exception:

        raise HTTPException(
            status_code=503,
            detail="Database unavailable",
        )


app.include_router(research_router)
app.include_router(user_router)
app.include_router(agentic_router)
