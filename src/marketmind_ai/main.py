import os

from marketmind_ai.agents.supervisor import analyze_market

from marketmind_ai.core.prospectus_router import (
    handle_prospectus_query,
)

from marketmind_ai.core.ingestion_router import (
    handle_ingestion_command,
)

from marketmind_ai.core.user_router import (
    handle_user_command,
)

from marketmind_ai.core.alert_router import (
    handle_alert_command,
)

from marketmind_ai.core.report_router import (
    handle_report_command,
)

from marketmind_ai.repositories.user_repository import (
    get_or_create_user,
)

from marketmind_ai.services.personalized_research_service import (
    build_personalized_query,
    record_research_safely,
)

from marketmind_ai.core.observability import (
    configure_logging,
    start_request,
    end_request,
    track_operation,
)


@track_operation("marketmind_request")
def process_request(query: str, user: dict):

    user_id = user["user_id"]

    if handle_report_command(query, user):
        return

    if handle_alert_command(query, user):
        return

    if handle_user_command(query, user):

        if query.strip().lower() == "help":
            print("alerts help - Financial alert commands")
            print("report help - Structured financial reports")

        return

    if handle_ingestion_command(query):
        return

    try:

        if handle_prospectus_query(query):

            record_research_safely(
                user_id=user_id,
                query=query,
                status="completed",
            )

            return

        personalized_query = build_personalized_query(
            query,
            user_id,
        )

        result = analyze_market(
            personalized_query,
            routing_query=query,
        )

        response = None

        if isinstance(result, dict):
            response = result

        elif isinstance(result, str):
            response = {"answer": result}

        record_research_safely(
            user_id=user_id,
            query=query,
            response=response,
            status=result.get("status", "completed")
            if isinstance(result, dict)
            else "completed",
        )

    except Exception:

        record_research_safely(
            user_id=user_id,
            query=query,
            status="error",
        )

        raise


def main():

    logger = configure_logging()

    username = os.getenv(
        "MARKETMIND_USERNAME",
        "yuvraj",
    )

    user = get_or_create_user(username)

    logger.info("MarketMind AI started")

    print("Welcome to MarketMind AI")
    print(f"Active user: {user['username']}")
    print("Type 'help' for available commands.")
    print("Type 'exit' to quit.")

    while True:

        try:

            query = input("\nMarketMind > ").strip()

            if query.lower() in {"exit", "quit"}:
                break

            if not query:
                continue

            token = start_request()

            try:
                process_request(query, user)

            finally:
                end_request(token)

        except (KeyboardInterrupt, EOFError):

            print("\nExiting MarketMind AI.")
            break

        except Exception as exc:

            print(f"Error: {exc}")

    logger.info("MarketMind AI stopped")


if __name__ == "__main__":
    main()
