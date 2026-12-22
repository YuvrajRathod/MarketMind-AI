import json

import streamlit as st

from api_client import post, APIError


def render():

    st.title("AI Research Assistant")

    st.caption(
        "Personalized multi-agent financial research"
    )

    with st.expander("Example research queries"):

        st.markdown("""
- Analyze currently open Mainboard IPOs.
- Compare TCS and Infosys stock fundamentals.
- Analyze IPO listing potential and risks.
- Summarize latest stock market news.
- Analyze IPOs and financial news together.
""")

    with st.form("ai_research_form"):

        query = st.text_area(
            "Research query",
            placeholder="Ask about IPOs, stocks or financial news...",
            height=120,
            max_chars=3000,
        )

        personalize = st.checkbox(
            "Use my saved preferences",
            value=True,
        )

        submitted = st.form_submit_button(
            "Analyze Market",
            type="primary",
        )

    if submitted:

        if len(query.strip()) < 3:

            st.warning("Please enter a valid research query.")

        else:

            st.session_state.pop("ai_research_result", None)

            try:

                with st.spinner("Research agents are working..."):

                    result = post(
                        "/api/v1/research",
                        payload={
                            "query": query.strip(),
                            "personalize": personalize,
                        },
                        timeout=300,
                    )

                st.session_state["ai_research_result"] = result

            except APIError as exc:

                st.error(str(exc))

    result = st.session_state.get("ai_research_result")

    if not result:
        return

    status = result.get("status", "unknown")

    if status == "completed":
        st.success("Research execution completed.")
    elif status == "partial":
        st.warning("Research completed with partial results.")
    else:
        st.warning(f"Research status: {status}")

    agents = result.get("selected_agents", [])

    col1, col2, col3 = st.columns(3)

    col1.metric("Agents Selected", len(agents))

    col2.metric(
        "Execution Time",
        f"{result.get('execution_time_seconds', 0)}s",
    )

    col3.metric(
        "Supervisor Synthesis",
        "Yes" if result.get("synthesis_applied") else "No",
    )

    st.caption(
        "Selected agents: " + ", ".join(agents)
    )

    st.divider()

    st.subheader("Research Report")

    st.markdown(result.get("answer") or "No answer available.")

    for name, item in result.get("agent_results", {}).items():

        with st.expander(f"{name.upper()} Agent Research"):

            st.caption(f"Status: {item.get('status')}")

            st.markdown(
                item.get("content") or "No content available."
            )

    if result.get("errors"):

        with st.expander("Execution errors"):

            st.json(result["errors"])

    st.download_button(
        "Download Research Report",
        data=result.get("answer", ""),
        file_name="marketmind_research.md",
        mime="text/markdown",
    )

    st.download_button(
        "Download Structured JSON",
        data=json.dumps(result, indent=2, default=str),
        file_name="marketmind_research.json",
        mime="application/json",
    )

    st.caption(result.get("disclaimer", ""))
