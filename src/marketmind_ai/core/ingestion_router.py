import json

from marketmind_ai.services.prospectus_ingestion_service import (
    ingest_prospectus,
)


SUPPORTED_TYPES = {"RHP", "DRHP", "UDRHP"}


def handle_ingestion_command(query: str) -> bool:

    parts = query.strip().split(maxsplit=1)

    if not parts or parts[0].lower() != "ingest":
        return False

    if len(parts) == 1:
        print("Usage: ingest [RHP|DRHP|UDRHP] <company name>")
        return True

    argument = parts[1].strip()
    tokens = argument.split(maxsplit=1)

    document_type = "RHP"
    company_name = argument

    if tokens[0].upper() in SUPPORTED_TYPES:

        document_type = tokens[0].upper()
        company_name = tokens[1] if len(tokens) > 1 else ""

    if not company_name.strip():

        print("Company name is required.")
        return True

    print("\nStarting prospectus ingestion...")
    print("Company:", company_name)
    print("Document type:", document_type)

    result = ingest_prospectus(
        company_name=company_name,
        document_type=document_type,
    )

    print(json.dumps(
        result,
        indent=2,
        ensure_ascii=False,
    ))

    return True
