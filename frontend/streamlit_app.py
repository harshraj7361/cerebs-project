"""Main Streamlit application entrypoint with role-based navigation."""

from typing import Any

import streamlit as st

from frontend.api_client import APIClient, BackendAPIError
from frontend.views.ai_view import render_ai_view
from frontend.views.analytics_view import render_analytics_view
from frontend.views.auth_view import render_auth_view
from frontend.views.coach_view import render_coach_view
from frontend.views.entry_view import render_entry_view
from frontend.views.planner_view import render_planner_view
from frontend.views.profile_view import render_profile_view
from frontend.views.progress_view import render_progress_view
from frontend.views.reports_view import render_reports_view

st.set_page_config(
    page_title="Athlete Performance & AI Training System",
    page_icon="🏅",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _logout() -> None:
    for key in ("token", "user", "selected_athlete_id"):
        st.session_state.pop(key, None)
    st.rerun()


def main() -> None:
    token = st.session_state.get("token")
    user = st.session_state.get("user")

    if not token or not user:
        render_auth_view()
        return

    client = APIClient(token=token)

    try:
        athletes: list[dict[str, Any]] = client.list_athletes()
    except BackendAPIError as exc:
        if exc.status_code == 401:
            _logout()
            return
        st.error(exc.detail)
        return

    with st.sidebar:
        st.title("Apex Performance")
        st.caption(f"Signed in as **{user['full_name']}** (`{user['role']}`)")
        if st.button("Logout", use_container_width=True):
            _logout()

        st.divider()

        active_athlete: dict[str, Any] | None = None
        if user["role"] == "coach":
            if athletes:
                athlete_map = {
                    f"{a['name']} ({a['category'].title()})": a for a in athletes
                }
                labels = list(athlete_map.keys())
                sel_id = st.session_state.get("selected_athlete_id")
                default_idx = 0
                if sel_id:
                    for idx, lbl in enumerate(labels):
                        if athlete_map[lbl]["id"] == sel_id:
                            default_idx = idx
                            break
                chosen_lbl = st.selectbox("Active Athlete", labels, index=default_idx)
                active_athlete = athlete_map[chosen_lbl]
                st.session_state["selected_athlete_id"] = active_athlete["id"]
            else:
                st.warning("No athletes registered yet.")

            nav_options = [
                "Coach Dashboard",
                "Performance Analytics",
                "AI Recommendations",
                "Training & Nutrition Planner",
                "Progress & History",
                "Daily Data Entry",
                "Athlete Profile",
                "PDF Report",
            ]
        else:
            active_athlete = athletes[0] if athletes else None
            if active_athlete is None:
                nav_options = ["Athlete Profile"]
            else:
                nav_options = [
                    "Performance Analytics",
                    "Daily Data Entry",
                    "AI Recommendations",
                    "Training & Nutrition Planner",
                    "Progress & History",
                    "PDF Report",
                    "Athlete Profile",
                ]

        page = st.radio("Navigation", nav_options)

        if active_athlete:
            st.divider()
            st.caption(
                f"**{active_athlete['name']}**\n\n"
                f"Category: `{active_athlete['category'].upper()}`\n\n"
                f"Discipline: {active_athlete['sport_discipline']}\n\n"
                f"BMI: {active_athlete['bmi']} | Weight: {active_athlete['weight_kg']} kg"
            )

    # Route to selected module
    if page == "Coach Dashboard":
        render_coach_view(client, athletes)
    elif page == "Athlete Profile":
        render_profile_view(client, user, active_athlete)
    elif active_athlete is None:
        st.info("Please complete your Athlete Profile first to unlock tracking, analytics, and AI coaching.")
        render_profile_view(client, user, None)
    elif page == "Daily Data Entry":
        render_entry_view(client, active_athlete)
    elif page == "Performance Analytics":
        render_analytics_view(client, active_athlete)
    elif page == "AI Recommendations":
        render_ai_view(client, active_athlete)
    elif page == "Training & Nutrition Planner":
        render_planner_view(client, active_athlete)
    elif page == "Progress & History":
        render_progress_view(client, active_athlete)
    elif page == "PDF Report":
        render_reports_view(client, active_athlete)


if __name__ == "__main__":
    main()
