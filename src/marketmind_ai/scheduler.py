import os
import json
import logging

from zoneinfo import ZoneInfo

from apscheduler.schedulers.blocking import BlockingScheduler

from marketmind_ai.repositories.user_repository import (
    get_or_create_user,
)

from marketmind_ai.services.alert_monitoring_service import (
    monitor_alerts,
)

from marketmind_ai.services.daily_report_service import (
    generate_daily_report,
)

from marketmind_ai.core.observability import (
    configure_logging,
    start_request,
    end_request,
)


IST = ZoneInfo("Asia/Kolkata")

logger = logging.getLogger("marketmind_ai.scheduler")


def execute_job(operation, user_id):

    token = start_request()

    try:

        result = operation(user_id)

        print(json.dumps(
            result,
            indent=2,
            default=str,
        ))

        return result

    except Exception as exc:

        logger.error(
            "Scheduled job failed",
            extra={
                "operation": operation.__name__,
                "error_type": type(exc).__name__,
                "status": "error",
            },
        )

        raise

    finally:

        end_request(token)


def create_scheduler(user_id: str):

    scheduler = BlockingScheduler(
        timezone=IST,
        job_defaults={
            "coalesce": True,
            "max_instances": 1,
            "misfire_grace_time": 300,
        },
    )

    scheduler.add_job(
        execute_job,
        trigger="cron",
        hour=9,
        minute=0,
        args=[generate_daily_report, user_id],
        id="daily_financial_report",
        replace_existing=True,
    )

    scheduler.add_job(
        execute_job,
        trigger="interval",
        minutes=15,
        args=[monitor_alerts, user_id],
        id="financial_alert_monitoring",
        replace_existing=True,
    )

    return scheduler


def main():

    configure_logging()

    username = os.getenv(
        "MARKETMIND_USERNAME",
        "yuvraj",
    )

    user = get_or_create_user(username)

    scheduler = create_scheduler(user["user_id"])

    print("MarketMind AI Scheduler")
    print(f"Active user: {user['username']}")
    print("Daily IPO report: 09:00 AM IST")
    print("Alert monitoring: Every 15 minutes")
    print("Press Ctrl+C to stop.")

    try:

        scheduler.start()

    except (KeyboardInterrupt, SystemExit):

        print("\nScheduler stopped.")


if __name__ == "__main__":
    main()
