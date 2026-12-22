import json

import streamlit as st

from api_client import post, APIError


def render():

    st.title("Prospectus Research")

    st.caption(
        "Document-grounded financial research with citations"
    )

    ask_tab, ingest_tab = st.tabs([
        "Ask Prospectus",
        "Ingest Prospectus",
    ])

    with ask_tab:

        st.info(
            "Ask questions about an indexed RHP, DRHP or UDRHP."
        )

        with st.form("prospectus_question_form"):

            company_name = st.text_input(
                "Company Name",
                value="Carlsberg India Limited",
                max_chars=255,
            )

            document_type = st.selectbox(
                "Document Type",
                ["RHP", "DRHP", "UDRHP"],
            )

            question = st.text_area(
                "Research Question",
                value="What are the objects of the offer?",
                height=100,
                max_chars=2000,
            )

            submitted = st.form_submit_button(
                "Ask Prospectus",
                type="primary",
            )

        if submitted:

            st.session_state.pop("prospectus_answer", None)

            if len(company_name.strip()) < 2 or len(question.strip()) < 5:

                st.warning("Enter a valid company name and question.")

            else:

                try:

                    with st.spinner(
                        "Retrieving evidence and verifying claims..."
                    ):

                        result = post(
                            "/api/v1/prospectus/ask",
                            payload={
                                "company_name": company_name.strip(),
                                "document_type": document_type,
                                "question": question.strip(),
                            },
                            timeout=300,
                        )

                    st.session_state["prospectus_answer"] = result

                except APIError as exc:

                    st.error(str(exc))

        result = st.session_state.get("prospectus_answer")

        if result:

            status = result.get("status", "unknown")

            if status == "success":

                st.success("Prospectus research completed.")

            else:

                st.warning(f"Research status: {status}")

            col1, col2, col3 = st.columns(3)

            col1.metric(
                "Answer Status",
                result.get("answer_status") or "N/A",
            )

            col2.metric(
                "Verified Claims",
                len(result.get("claims") or []),
            )

            coverage = result.get("supported_claim_percentage")

            col3.metric(
                "Supported Claims",
                f"{coverage}%" if coverage is not None else "N/A",
            )

            st.caption(
                f"Verification: {result.get('verification_status', 'N/A')}"
            )

            st.subheader("Evidence-Grounded Answer")

            claims = result.get("claims") or []

            if not claims:

                st.info("No supported claims available.")

            for index, claim in enumerate(claims, start=1):

                with st.container(border=True):

                    if isinstance(claim, dict):

                        st.write(
                            f"{index}. "
                            f"{claim.get('statement') or claim.get('claim') or ''}"
                        )

                        source_ids = claim.get("source_ids") or []

                        if source_ids:

                            st.caption(
                                "Evidence: "
                                + ", ".join(map(str, source_ids))
                            )

                    else:

                        st.write(claim)

            st.subheader("Source Citations")

            citations = result.get("citations") or {}

            if isinstance(citations, dict):

                citation_items = citations.items()

            else:

                citation_items = enumerate(citations, start=1)

            for source_id, citation in citation_items:

                if not isinstance(citation, dict):
                    continue

                page = citation.get("page_number")

                url = citation.get("source_url") or ""

                st.write(
                    f"**{source_id}** — "
                    f"{citation.get('company_name', '')} "
                    f"{citation.get('document_type', '')} | "
                    f"PDF page: {page or 'N/A'}"
                )

                if url.startswith("https://"):

                    target = f"{url}#page={page}" if page else url

                    st.link_button(
                        f"Open Source {source_id}",
                        target,
                    )

            if result.get("missing_information"):

                with st.expander("Missing Information"):

                    st.json(result["missing_information"])

            if result.get("limitations"):

                with st.expander("Research Limitations"):

                    st.json(result["limitations"])

            if result.get("error"):

                st.warning(str(result["error"]))

            st.download_button(
                "Download Prospectus Answer",
                data=json.dumps(result, indent=2, default=str),
                file_name="marketmind_prospectus_answer.json",
                mime="application/json",
            )

            st.caption(
                "Claim verification checks retrieved evidence. "
                "It does not guarantee independent factual accuracy."
            )

    with ingest_tab:

        st.subheader("Automated Document Ingestion")

        st.caption(
            "Discover, download, validate, chunk, embed "
            "and index official prospectus documents."
        )

        with st.form("prospectus_ingestion_form"):

            company = st.text_input(
                "Company Name",
                value="Carlsberg India Limited",
                max_chars=255,
                key="ingest_company",
            )

            doc_type = st.selectbox(
                "Document Type",
                ["RHP", "DRHP", "UDRHP"],
                key="ingest_doc_type",
            )

            submitted = st.form_submit_button(
                "Ingest Document",
                type="primary",
            )

        if submitted:

            st.session_state.pop("prospectus_ingestion", None)

            if len(company.strip()) < 2:

                st.warning("Enter a valid company name.")

            else:

                try:

                    with st.spinner(
                        "Processing prospectus. This may take several minutes..."
                    ):

                        result = post(
                            "/api/v1/prospectus/ingest",
                            payload={
                                "company_name": company.strip(),
                                "document_type": doc_type,
                                "force_refresh": False,
                            },
                            timeout=900,
                        )

                    st.session_state["prospectus_ingestion"] = result

                except APIError as exc:

                    st.error(str(exc))

        result = st.session_state.get("prospectus_ingestion")

        if result:

            status = result.get("status", "unknown")

            if status == "already_indexed":

                st.success("Document is already indexed.")

            elif status == "success":

                st.success("Document ingestion completed.")

            else:

                st.warning(f"Ingestion status: {status}")

            st.json(result)

        st.caption(
            "Automatic ingestion depends on document availability "
            "and strict document validation."
        )
