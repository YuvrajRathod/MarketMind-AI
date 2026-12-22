import json

from marketmind_ai.services.alert_service import (
    create_alert,
    get_alerts,
    deactivate_alert,
    SUPPORTED_ALERT_TYPES,
)

from marketmind_ai.services.alert_monitoring_service import (
    monitor_alerts,
)


def display_result(result):

    print(json.dumps(
        result,
        indent=2,
        ensure_ascii=False,
        default=str,
    ))


def handle_alert_command(query: str, user: dict) -> bool:

    parts = query.strip().split(maxsplit=2)

    if not parts or parts[0].lower() != "alerts":
        return False

    user_id = user["user_id"]

    if len(parts) == 1:

        display_result(get_alerts(user_id))
        return True

    action = parts[1].lower()

    if action == "active" and len(parts) == 2:

        display_result(get_alerts(user_id, True))

    elif action == "check" and len(parts) == 2:

        display_result(monitor_alerts(user_id))

    elif action == "add" and len(parts) == 3:

        arguments = parts[2].split(maxsplit=1)

        if len(arguments) != 2:
            print("Usage: alerts add <type> <asset> <threshold>")
            return True

        alert_type, remaining = arguments

        asset_and_threshold = remaining.rsplit(maxsplit=1)

        if len(asset_and_threshold) != 2:
            print("Usage: alerts add <type> <asset> <threshold>")
            return True

        symbol, threshold = asset_and_threshold

        display_result(
            create_alert(
                user_id=user_id,
                alert_type=alert_type,
                symbol=symbol,
                threshold=float(threshold),
            )
        )

    elif action == "remove" and len(parts) == 3:

        display_result(
            deactivate_alert(
                user_id,
                parts[2].strip(),
            )
        )

    else:

        print("""
Alert Commands
--------------
alerts
alerts active
alerts check
alerts add <type> <asset> <threshold>
alerts remove <alert_id>
""")

        print("Supported alert types:")

        for alert_type in sorted(SUPPORTED_ALERT_TYPES):
            print("-", alert_type)

    return True
