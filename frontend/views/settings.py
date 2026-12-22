import json
from urllib.parse import quote

import streamlit as st

from api_client import get, put, delete, APIError


def render():

    st.title("Settings & Personalization")

    st.caption("Manage your persistent research preferences")

    try:

        profile = get("/api/v1/profile")

        result = get("/api/v1/preferences")

    except APIError as exc:

        st.error(str(exc))
        return

    preferences = result.get("preferences") or {}

    st.subheader("User Profile")

    st.write("Username:", profile.get("username"))
    st.write("User ID:", profile.get("user_id"))
    st.write("Created at:", profile.get("created_at"))

    st.divider()

    st.subheader("Research Preferences")

    risk_options = ["low", "moderate", "high"]

    language_options = ["english", "hindi", "hinglish"]

    current_risk = preferences.get("risk_tolerance", "moderate")

    current_language = preferences.get("language", "english")

    with st.form("research_preferences_form"):

        risk = st.selectbox(
            "Risk Tolerance",
            risk_options,
            index=(
                risk_options.index(current_risk)
                if current_risk in risk_options
                else 1
            ),
        )

        language = st.selectbox(
            "Preferred Language",
            language_options,
            index=(
                language_options.index(current_language)
                if current_language in language_options
                else 0
            ),
        )

        submitted = st.form_submit_button(
            "Save Preferences",
            type="primary",
        )

    if submitted:

        try:

            put(
                "/api/v1/preferences/risk_tolerance",
                payload={"value": risk},
            )

            put(
                "/api/v1/preferences/language",
                payload={"value": language},
            )

            st.session_state["settings_saved"] = True

            st.rerun()

        except APIError as exc:

            st.error(str(exc))

    if st.session_state.pop("settings_saved", False):

        st.success("Preferences saved successfully.")

    st.caption(
        "Preferences affect research presentation, "
        "not financial facts or deterministic risk scores."
    )

    st.divider()

    st.subheader("Custom Persistent Memory")

    with st.form("custom_memory_form"):

        key = st.text_input(
            "Preference Key",
            max_chars=100,
        )

        value = st.text_area(
            "Preference Value",
            max_chars=2000,
        )

        submitted = st.form_submit_button(
            "Save Custom Preference"
        )

    if submitted:

        key = key.strip().lower()

        if not key or "/" in key or key in {".", ".."}:

            st.warning("Enter a valid preference key.")

        else:

            try:

                try:

                    parsed_value = json.loads(value)

                except ValueError:

                    parsed_value = value

                put(
                    f"/api/v1/preferences/{quote(key, safe='')}",
                    payload={"value": parsed_value},
                )

                st.rerun()

            except APIError as exc:

                st.error(str(exc))

    st.subheader("Saved Preferences")

    if not preferences:

        st.info("No saved preferences.")

    for key, value in preferences.items():

        with st.container(border=True):

            left, right = st.columns([4, 1])

            with left:

                st.write(f"**{key}**")
                st.json({"value": value})

            with right:

                if st.button(
                    "Remove",
                    key=f"memory_{key}",
                ):

                    try:

                        delete(
                            f"/api/v1/preferences/{quote(key, safe='')}"
                        )

                        st.rerun()

                    except APIError as exc:

                        st.error(str(exc))

    st.caption(
        "Custom preferences are stored persistently. "
        "Currently only supported research preferences "
        "are automatically applied to AI Research."
    )
