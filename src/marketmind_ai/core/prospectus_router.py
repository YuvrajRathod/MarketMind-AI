import re

from marketmind_ai.tools.prospectus_rag_tools import (
    get_indexed_documents,
    research_prospectus,
)


def normalize_text(text: str) -> str:

    return " ".join(
        re.findall(r"[a-z0-9]+", text.lower())
    )


def is_prospectus_query(query: str) -> bool:

    return bool(
        re.search(
            r"\b(rhp|drhp|udrhp|prospectus|"
            r"objects? of the offer|"
            r"objects? of the issue|"
            r"ipo proceeds|offer proceeds)\b",
            query,
            flags=re.IGNORECASE,
        )
    )


def render_prospectus_answer(result: dict) -> None:

    print("\nProspectus Research Answer")
    print("=" * 50)

    print("Company:", result.get("company_name", "N/A"))
    print("Status:", result.get("status"))
    print(
        "Verification:",
        result.get("verification_status", "N/A"),
    )

    claims = result.get("claims", [])

    if not claims:

        print("\nNo supported claims available.")

        for key in ["message", "error"]:

            if result.get(key):
                print(result[key])

        return

    for index, claim in enumerate(claims, start=1):

        sources = ", ".join(claim["source_ids"])

        print(
            f"\n{index}. {claim['statement']} [{sources}]"
        )

    print("\nSources:")

    for citation in result.get("citations", []):

        print(
            f"[{citation['source_id']}] "
            f"{citation['reference']}"
        )

        print(
            f"{citation['source_url']}"
            f"#page={citation['page_number']}"
        )

    for item in result.get("missing_information", []):
        print("Missing information:", item)

    for item in result.get("limitations", []):
        print("Limitation:", item)

    if result.get("disclaimer"):
        print("\n" + result["disclaimer"])


def handle_prospectus_query(query: str) -> bool:

    if not is_prospectus_query(query):
        return False

    try:

        documents = get_indexed_documents()

        normalized_query = (
            " " + normalize_text(query) + " "
        )

        matches = {}

        for document in documents:

            company_name = document["company_name"]

            alias = re.sub(
                r"\b(limited|ltd|private|pvt)\b",
                "",
                company_name,
                flags=re.IGNORECASE,
            )

            alias = normalize_text(alias)

            if alias and (
                f" {alias} " in normalized_query
            ):

                matches[company_name] = company_name

        if len(matches) != 1:

            print(
                "\nUnable to identify exactly one "
                "indexed company from the question."
            )

            print(
                "Available companies:",
                sorted({
                    d["company_name"]
                    for d in documents
                }),
            )

            return True

        company_name = next(iter(matches))

        document_type = "RHP"

        for candidate in ["UDRHP", "DRHP", "RHP"]:

            if re.search(
                rf"\b{candidate}\b",
                query,
                flags=re.IGNORECASE,
            ):

                document_type = candidate
                break

        print("Selected route: Prospectus RAG")

        result = research_prospectus(
            company_name=company_name,
            question=query,
            document_type=document_type,
        )

        render_prospectus_answer(result)

    except Exception as exc:

        print(f"Prospectus research failed: {exc}")

    return True
