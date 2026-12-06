"""Login and role-based registration view."""

import streamlit as st

from frontend.api_client import APIClient, BackendAPIError


def render_auth_view() -> None:
    """Render login and registration tabs for athletes and coaches."""
    st.title("Athlete Performance & AI Training System")
    st.caption(
        "Personalized analytics, nutrition, recovery, and Cerebras AI coaching for Mental (Chess) & Physical Athletes."
    )

    tab_login, tab_register = st.tabs(["Sign In", "Create Account"])

    with tab_login:
        with st.form("login_form"):
            email = st.text_input("Email", placeholder="athlete@example.com")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Login", type="primary", use_container_width=True)

        if submitted:
            if not email.strip() or not password:
                st.error("Please enter both email and password.")
            else:
                try:
                    with st.spinner("Authenticating..."):
                        data = APIClient().login(email.strip(), password)
                    st.session_state["token"] = data["access_token"]
                    st.session_state["user"] = data["user"]
                    st.session_state.pop("selected_athlete_id", None)
                    st.success(f"Welcome back, {data['user']['full_name']}!")
                    st.rerun()
                except BackendAPIError as exc:
                    st.error(exc.detail)

        with st.expander("Sample Demo Accounts (Pre-seeded)", expanded=True):
            st.markdown(
                """
                | Role | Email | Password | Category |
                |---|---|---|---|
                | **Coach** | `coach@apexathletics.com` | `coach123` | All Athletes |
                | **Chess Athlete** | `aarav.chess@apexathletics.com` | `athlete123` | Classical & Rapid Chess |
                | **Chess Athlete (Flags)** | `sofia.chess@apexathletics.com` | `athlete123` | Rapid & Blitz Chess |
                | **Physical Athlete** | `marcus.track@apexathletics.com` | `athlete123` | Track & Field (1500m / 5K) |
                | **Physical Athlete (Overload)** | `priya.tennis@apexathletics.com` | `athlete123` | Competitive Tennis |
                """
            )

    with tab_register:
        with st.form("register_form"):
            full_name = st.text_input("Full Name", placeholder="Jordan Rivera")
            reg_email = st.text_input("Email Address", placeholder="jordan@example.com")
            reg_password = st.text_input("Password (min 6 chars)", type="password")
            role = st.selectbox("Account Role", options=["athlete", "coach"])
            reg_submitted = st.form_submit_button("Register Account", type="primary", use_container_width=True)

        if reg_submitted:
            if len(full_name.strip()) < 2 or not reg_email.strip() or len(reg_password) < 6:
                st.error("Please provide a valid name, email, and password (at least 6 characters).")
            else:
                try:
                    with st.spinner("Creating account..."):
                        data = APIClient().register(
                            reg_email.strip(), full_name.strip(), reg_password, role
                        )
                    st.session_state["token"] = data["access_token"]
                    st.session_state["user"] = data["user"]
                    st.session_state.pop("selected_athlete_id", None)
                    st.success("Account created! Complete your profile to get started.")
                    st.rerun()
                except BackendAPIError as exc:
                    st.error(exc.detail)
