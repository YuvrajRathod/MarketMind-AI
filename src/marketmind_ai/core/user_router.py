import json

from marketmind_ai.services.memory_service import (
    save_preference,
    get_all_preferences,
    delete_preference,
)

from marketmind_ai.services.watchlist_service import (
    add_to_watchlist,
    get_watchlist,
    remove_from_watchlist,
)

from marketmind_ai.services.research_history_service import (
    get_research_history,
    delete_research,
)

from marketmind_ai.services.personalization_service import (
    build_personalized_context,
)


def display_result(result):

    print(json.dumps(
        result,
        indent=2,
        ensure_ascii=False,
        default=str,
    ))


def show_help():

    print("""
MarketMind AI Commands
----------------------
profile
watchlist
watchlist add stock <symbol>
watchlist add ipo <company name>
watchlist remove stock <symbol>
watchlist remove ipo <company name>
memory show
memory set <key> <value>
memory delete <key>
history
history <research_type>
history delete <research_id>
context
ingest <company name>
help
exit

Enter any financial research question
to start market analysis.
""")


def handle_user_command(query: str, user: dict) -> bool:

    parts = query.strip().split(maxsplit=3)

    if not parts:
        return False

    command = parts[0].lower()
    user_id = user["user_id"]

    if command == "help":
        show_help()
        return True

    if command == "profile":
        display_result(user)
        return True

    if command == "context":
        display_result(
            build_personalized_context(user_id)
        )
        return True

    if command == "watchlist":

        if len(parts) == 1:
            display_result(get_watchlist(user_id))
            return True

        if len(parts) != 4:
            print("Usage: watchlist add/remove stock/ipo <asset>")
            return True

        action = parts[1].lower()
        asset_type = parts[2].upper()
        symbol = parts[3]

        if action == "add":

            display_result(
                add_to_watchlist(
                    user_id,
                    symbol,
                    asset_type,
                )
            )

        elif action == "remove":

            display_result(
                remove_from_watchlist(
                    user_id,
                    symbol,
                    asset_type,
                )
            )

        else:
            print("Invalid watchlist action")

        return True

    if command == "memory":

        if len(parts) == 2 and parts[1].lower() == "show":

            display_result(
                get_all_preferences(user_id)
            )

        elif len(parts) == 4 and parts[1].lower() == "set":

            raw_value = parts[3]

            try:
                value = json.loads(raw_value)
            except json.JSONDecodeError:
                value = raw_value

            display_result(
                save_preference(
                    user_id,
                    parts[2],
                    value,
                )
            )

        elif len(parts) == 3 and parts[1].lower() == "delete":

            display_result(
                delete_preference(
                    user_id,
                    parts[2],
                )
            )

        else:
            print("Usage: memory show/set/delete")

        return True

    if command == "history":

        if len(parts) == 3 and parts[1].lower() == "delete":

            display_result(
                delete_research(
                    user_id,
                    parts[2],
                )
            )

        elif len(parts) <= 2:

            research_type = (
                parts[1] if len(parts) == 2 else "ALL"
            )

            display_result(
                get_research_history(
                    user_id,
                    research_type=research_type,
                )
            )

        else:
            print("Usage: history [type] or history delete <id>")

        return True

    return False
